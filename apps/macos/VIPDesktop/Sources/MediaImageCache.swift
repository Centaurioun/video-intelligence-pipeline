@preconcurrency import CoreGraphics
@preconcurrency import ImageIO
import CryptoKit
import Foundation

struct MediaImageRequestIdentity: Hashable, @unchecked Sendable {
    let hit: HitKey
    let sampleID: String
    let generation: UInt64
}

struct MediaImageDescriptor: Sendable {
    let sampleID: String
    let isReady: Bool
    let byteLength: Int64?
    let width: Int64?
    let height: Int64?
    let mime: String?
    let artifactSHA256: String?

    init(sample: MediaSample) {
        sampleID = sample.sampleID
        isReady = sample.mediaState == .ready
        byteLength = sample.byteLength
        width = sample.width
        height = sample.height
        mime = sample.mime
        artifactSHA256 = sample.artifactSHA256
    }
}

private struct CachedCGImage: @unchecked Sendable { let image: CGImage }

@MainActor
final class MediaImageCache {
    static let defaultCostLimit = 64 * 1024 * 1024
    static let maximumConcurrentDecodes = 2

    private struct Entry { let image: CachedCGImage; let cost: Int; var access: UInt64 }
    private struct PendingDecode { let id: UUID; let task: Task<CachedCGImage?, Never> }
    private let costLimit: Int
    private let semaphore = DispatchSemaphore(value: maximumConcurrentDecodes)
    private let decodeImage: @Sendable (Data, String, Int64, Int64) -> CGImage?
    private var entries: [MediaImageRequestIdentity: Entry] = [:]
    private var pending: [MediaImageRequestIdentity: PendingDecode] = [:]
    private var totalCost = 0
    private var accessClock: UInt64 = 0
    private(set) var selectedIdentity: MediaImageRequestIdentity?

    init(costLimit: Int = defaultCostLimit, decodeImage: @escaping @Sendable (Data, String, Int64, Int64) -> CGImage? = MediaImageCache.decode) {
        self.costLimit = max(0, costLimit)
        self.decodeImage = decodeImage
    }

    func select(_ identity: MediaImageRequestIdentity?) {
        selectedIdentity = identity
        for pendingIdentity in pending.keys.filter({ $0 != identity }) {
            pending.removeValue(forKey: pendingIdentity)?.task.cancel()
        }
    }

    func image(for identity: MediaImageRequestIdentity, descriptor: MediaImageDescriptor, data: Data) async -> CGImage? {
        guard selectedIdentity == identity, descriptor.isReady,
              descriptor.sampleID == identity.sampleID,
              let expectedBytes = descriptor.byteLength, expectedBytes == data.count,
              let width = descriptor.width, let height = descriptor.height,
              width > 0, height > 0, width <= MediaPresentationLimits.maximumPixels / height,
              let mime = descriptor.mime, ["image/png", "image/jpeg"].contains(mime),
              data.count > 0, data.count <= MediaPresentationLimits.maximumBytes,
              let expectedDigest = descriptor.artifactSHA256,
              Self.sha256(data) == expectedDigest,
              Self.encodedDimensionsMatch(data: data, mime: mime, expectedWidth: width, expectedHeight: height) else { return nil }
        if var cached = entries[identity] {
            accessClock &+= 1; cached.access = accessClock; entries[identity] = cached
            return cached.image.image
        }
        let pendingID: UUID
        let task: Task<CachedCGImage?, Never>
        if let existing = pending[identity] { pendingID = existing.id; task = existing.task }
        else {
            let semaphore = self.semaphore
            let decodeImage = self.decodeImage
            task = Task.detached(priority: .utility) {
                Self.decodeLimited(data: data, mime: mime, width: width, height: height, semaphore: semaphore, decodeImage: decodeImage)
            }
            pendingID = UUID()
            pending[identity] = PendingDecode(id: pendingID, task: task)
        }
        let decoded = await task.value
        if pending[identity]?.id == pendingID { pending[identity] = nil }
        guard selectedIdentity == identity, let decoded else { return nil }
        if var cached = entries[identity] {
            accessClock &+= 1; cached.access = accessClock; entries[identity] = cached
            return cached.image.image
        }
        let (cost, overflow) = decoded.image.bytesPerRow.multipliedReportingOverflow(by: decoded.image.height)
        guard !overflow else { return nil }
        guard cost > 0, cost <= costLimit else { return decoded.image }
        accessClock &+= 1
        entries[identity] = Entry(image: decoded, cost: cost, access: accessClock)
        totalCost += cost
        evictToLimit()
        return decoded.image
    }

    var cachedCount: Int { entries.count }
    var cachedCost: Int { totalCost }
    var inFlightCount: Int { pending.count }

    private nonisolated static func decodeLimited(data: Data, mime: String, width: Int64, height: Int64, semaphore: DispatchSemaphore, decodeImage: @Sendable (Data, String, Int64, Int64) -> CGImage?) -> CachedCGImage? {
        semaphore.wait(); defer { semaphore.signal() }
        guard !Task.isCancelled else { return nil }
        return decodeImage(data, mime, width, height).map(CachedCGImage.init(image:))
    }

    private nonisolated static func encodedDimensionsMatch(data: Data, mime: String, expectedWidth: Int64, expectedHeight: Int64) -> Bool {
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
              let width = (properties[kCGImagePropertyPixelWidth] as? NSNumber)?.int64Value,
              let height = (properties[kCGImagePropertyPixelHeight] as? NSNumber)?.int64Value,
              let type = CGImageSourceGetType(source) as String? else { return false }
        return width == expectedWidth && height == expectedHeight && width > 0 && height > 0
            && width <= MediaPresentationLimits.maximumPixels / height
            && (mime == "image/png" ? type == "public.png" : mime == "image/jpeg" && type == "public.jpeg")
    }

    private nonisolated static func sha256(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private func evictToLimit() {
        while totalCost > costLimit, let oldest = entries.min(by: { $0.value.access < $1.value.access }) {
            totalCost -= oldest.value.cost
            entries[oldest.key] = nil
        }
    }

    private nonisolated static func decode(_ data: Data, _ mime: String, _ expectedWidth: Int64, _ expectedHeight: Int64) -> CGImage? {
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let properties = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString: Any],
              let rawWidth = properties[kCGImagePropertyPixelWidth] as? NSNumber,
              let rawHeight = properties[kCGImagePropertyPixelHeight] as? NSNumber else { return nil }
        let width = rawWidth.int64Value, height = rawHeight.int64Value
        guard width == expectedWidth, height == expectedHeight, width > 0, height > 0,
              width <= MediaPresentationLimits.maximumPixels / height,
              let type = CGImageSourceGetType(source) as String?,
              (mime == "image/png" ? type == "public.png" : type == "public.jpeg") else { return nil }
        return CGImageSourceCreateImageAtIndex(source, 0, [kCGImageSourceShouldCache: false] as CFDictionary)
    }
}
