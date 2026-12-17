@preconcurrency import CoreGraphics
@preconcurrency import ImageIO
import CryptoKit
import Foundation

enum MediaImageScopeIdentity: Hashable, @unchecked Sendable {
    case source(SourceKey)
    case window(HitKey)
}

struct MediaImageRequestIdentity: Hashable, @unchecked Sendable {
    let scope: MediaImageScopeIdentity
    let sampleID: String
    let derivativeID: String
    let profile: String
    let generation: UInt64

    init(hit: HitKey, sample: MediaSample, generation: UInt64) {
        self.scope = .window(hit)
        self.sampleID = sample.sampleID
        self.derivativeID = sample.derivativeID ?? ""
        self.profile = sample.profile
        self.generation = generation
    }

    init(source: SourceKey, sample: MediaSample, generation: UInt64) {
        self.scope = .source(source)
        self.sampleID = sample.sampleID
        self.derivativeID = sample.derivativeID ?? ""
        self.profile = sample.profile
        self.generation = generation
    }
}

struct MediaImageDescriptor: Sendable {
    let sampleID: String
    let isReady: Bool
    let byteLength: Int64?
    let width: Int64?
    let height: Int64?
    let mime: String?
    let artifactSHA256: String?
    let derivativeID: String?
    let profile: String

    init(sample: MediaSample) {
        sampleID = sample.sampleID
        isReady = sample.mediaState == .ready
        byteLength = sample.byteLength
        width = sample.width
        height = sample.height
        mime = sample.mime
        artifactSHA256 = sample.artifactSHA256
        derivativeID = sample.derivativeID
        profile = sample.profile
    }
}

private struct CachedCGImage: @unchecked Sendable { let image: CGImage }

private actor MediaDecodePermitPool {
    private let limit = 2
    private struct Waiter {
        let id: UUID
        let continuation: CheckedContinuation<Void, Error>
    }
    private var active = 0
    private var activeIDs: Set<UUID> = []
    private var waiters: [Waiter] = []
    private var waitingIDs: Set<UUID> = []
    private var cancelled: Set<UUID> = []

    func acquire(_ id: UUID) async throws {
        try Task.checkCancellation()
        if active < limit {
            active += 1
            activeIDs.insert(id)
            return
        }
        waitingIDs.insert(id)
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
                if cancelled.remove(id) != nil || Task.isCancelled {
                    waitingIDs.remove(id)
                    continuation.resume(throwing: CancellationError())
                } else {
                    waiters.append(Waiter(id: id, continuation: continuation))
                }
            }
        } onCancel: {
            Task { await self.cancel(id) }
        }
    }

    func release(_ id: UUID) {
        activeIDs.remove(id)
        while !waiters.isEmpty {
            let waiter = waiters.removeFirst()
            waitingIDs.remove(waiter.id)
            if cancelled.remove(waiter.id) == nil {
                activeIDs.insert(waiter.id)
                waiter.continuation.resume()
                return
            }
            waiter.continuation.resume(throwing: CancellationError())
        }
        active -= 1
    }

    private func cancel(_ id: UUID) {
        if activeIDs.contains(id) { return }
        if let index = waiters.firstIndex(where: { $0.id == id }) {
            waitingIDs.remove(id)
            waiters.remove(at: index).continuation.resume(throwing: CancellationError())
        } else if waitingIDs.contains(id) {
            cancelled.insert(id)
        }
    }
}

@MainActor
final class MediaImageCache {
    static let defaultCostLimit = 64 * 1024 * 1024
    static let maximumConcurrentDecodes = 2

    private struct Entry { let image: CachedCGImage; let cost: Int; var access: UInt64 }
    private struct PendingDecode { let id: UUID; let bytes: Int; let task: Task<CachedCGImage?, Never> }
    static let maximumPendingDecodeCount = 4
    static let maximumPendingEncodedBytes = Int(MediaPresentationLimits.maximumBytes) * maximumPendingDecodeCount
    private let costLimit: Int
    private let permitPool = MediaDecodePermitPool()
    private let decodeImage: @Sendable (Data, String, Int64, Int64) -> CGImage?
    private var entries: [MediaImageRequestIdentity: Entry] = [:]
    private var pending: [MediaImageRequestIdentity: PendingDecode] = [:]
    private var retainedTasks: [UUID: PendingDecode] = [:]
    private var retainedEncodedBytes = 0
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
            cancelPending(pendingIdentity)
        }
    }

    func image(for identity: MediaImageRequestIdentity, descriptor: MediaImageDescriptor, data: Data) async -> CGImage? {
        guard selectedIdentity == identity, descriptor.isReady,
              descriptor.sampleID == identity.sampleID,
              descriptor.derivativeID == identity.derivativeID,
              descriptor.profile == identity.profile,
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
            guard retainedTasks.count < Self.maximumPendingDecodeCount,
                  retainedEncodedBytes <= Self.maximumPendingEncodedBytes - data.count else { return nil }
            let pool = self.permitPool
            let decodeImage = self.decodeImage
            let id = UUID()
            task = Task.detached(priority: .utility) {
                var acquired = false
                do {
                    try await pool.acquire(id)
                    acquired = true
                    try Task.checkCancellation()
                    let decoded = decodeImage(data, mime, width, height).map(CachedCGImage.init(image:))
                    await pool.release(id)
                    return decoded
                } catch {
                    if acquired { await pool.release(id) }
                    return nil
                }
            }
            pendingID = id
            let decode = PendingDecode(id: pendingID, bytes: data.count, task: task)
            pending[identity] = decode
            retainedTasks[pendingID] = decode
            retainedEncodedBytes += data.count
        }
        let decoded = await task.value
        completePending(identity, id: pendingID)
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
    var inFlightCount: Int { retainedTasks.count }
    var pendingEncodedBytes: Int { retainedEncodedBytes }

    func cachedImage(for identity: MediaImageRequestIdentity) -> CGImage? {
        guard var entry = entries[identity] else { return nil }
        accessClock &+= 1
        entry.access = accessClock
        entries[identity] = entry
        return entry.image.image
    }

    private func completePending(_ identity: MediaImageRequestIdentity, id: UUID) {
        if pending[identity]?.id == id { pending.removeValue(forKey: identity) }
        guard let completed = retainedTasks.removeValue(forKey: id) else { return }
        retainedEncodedBytes -= completed.bytes
    }

    private func cancelPending(_ identity: MediaImageRequestIdentity) {
        guard let removed = pending.removeValue(forKey: identity) else { return }
        removed.task.cancel()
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
