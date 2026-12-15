import CoreGraphics
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

final class MediaImageCacheTests: XCTestCase {
    private func payload(width: Int = 1, mismatchedDigest: Bool = false) throws -> (HitKey, MediaSample, Data) {
        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let data = try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/ui04_media_manifest_ready.json"))
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let scope = try XCTUnwrap(object["scope"] as? [String: Any])
        let keyObject = try XCTUnwrap(scope["hit"] as? [String: Any])
        let key = try JSONDecoder().decode(HitKey.self, from: JSONSerialization.data(withJSONObject: keyObject))
        let bitmap = image()
        let mutablePNG = NSMutableData()
        let destination = CGImageDestinationCreateWithData(mutablePNG, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(destination, bitmap, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        let png = mutablePNG as Data
        var sampleObject = try XCTUnwrap(object["sample"] as? [String: Any])
        sampleObject["byte_length"] = png.count
        sampleObject["width"] = width
        sampleObject["height"] = 1
        sampleObject["artifact_sha256"] = mismatchedDigest ? String(repeating: "0", count: 64) : SHA256.hash(data: png).map { String(format: "%02x", $0) }.joined()
        let sample = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: sampleObject))
        return (key, sample, png)
    }

    private func image() -> CGImage {
        CGImage(width: 1, height: 1, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue), provider: CGDataProvider(data: Data(repeating: 0, count: 4) as CFData)!, decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    }

    func testRejectsIdentityDigestAndOversizedPayloadBeforeDecoder() async throws {
        let (key, sample, png) = try payload(mismatchedDigest: true)
        let descriptor = MediaImageDescriptor(sample: sample)
        XCTAssertTrue(descriptor.isReady)
        XCTAssertEqual(descriptor.sampleID, sample.sampleID)
        XCTAssertEqual(descriptor.byteLength, Int64(png.count))
        let calls = CallCounter()
        let cache = await MainActor.run { MediaImageCache(decodeImage: { _, _, _, _ in calls.increment(); return nil }) }
        let request = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 1)
        let other = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 2)
        await cache.select(other)
        let mismatched = await cache.image(for: request, descriptor: descriptor, data: png)
        XCTAssertNil(mismatched)
        await cache.select(request)
        let oversized = await cache.image(for: request, descriptor: descriptor, data: Data(repeating: 0, count: Int(MediaPresentationLimits.maximumBytes + 1)))
        XCTAssertNil(oversized)
        let digestMismatch = await cache.image(for: request, descriptor: descriptor, data: png)
        XCTAssertNil(digestMismatch)
        XCTAssertEqual(calls.value, 0)
    }

    func testEncodedDimensionMismatchIsRejectedBeforeImageDecode() async throws {
        let (key, sample, png) = try payload(width: 2)
        let descriptor = MediaImageDescriptor(sample: sample)
        let calls = CallCounter()
        let cache = await MainActor.run { MediaImageCache(decodeImage: { _, _, _, _ in calls.increment(); return nil }) }
        let request = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 1)
        await cache.select(request)
        let result = await cache.image(for: request, descriptor: descriptor, data: png)
        XCTAssertNil(result)
        XCTAssertEqual(calls.value, 0)
    }

    func testConcurrentIdenticalLoadsCoalesceAndCostLimitEvictsOldest() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        XCTAssertTrue(descriptor.isReady)
        XCTAssertEqual(descriptor.sampleID, sample.sampleID)
        XCTAssertEqual(descriptor.byteLength, Int64(png.count))
        let calls = CallCounter()
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(costLimit: 4, decodeImage: { _, _, _, _ in
                calls.increment(); Thread.sleep(forTimeInterval: 0.05); return decoded
            })
        }
        let first = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 1)
        await cache.select(first)
        let selected = await cache.selectedIdentity
        XCTAssertEqual(selected, first)
        async let a = cache.image(for: first, descriptor: descriptor, data: png)
        async let b = cache.image(for: first, descriptor: descriptor, data: png)
        let (left, right) = await (a, b)
        XCTAssertNotNil(left); XCTAssertNotNil(right)
        XCTAssertEqual(calls.value, 1)
        let firstCount = await cache.cachedCount
        XCTAssertEqual(firstCount, 1)
        let second = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 2)
        await cache.select(second)
        _ = await cache.image(for: second, descriptor: descriptor, data: png)
        XCTAssertEqual(calls.value, 2)
        let secondCount = await cache.cachedCount
        let cost = await cache.cachedCost
        XCTAssertEqual(secondCount, 1)
        XCTAssertLessThanOrEqual(cost, 4)
    }

    func testLateDecodedImageIsDroppedAfterSelectionChanges() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in Thread.sleep(forTimeInterval: 0.05); return decoded })
        }
        let request = MediaImageRequestIdentity(hit: key, sampleID: sample.sampleID, generation: 1)
        await cache.select(request)
        let pending = Task { await cache.image(for: request, descriptor: descriptor, data: png) }
        await Task.yield()
        await cache.select(nil)
        let result = await pending.value
        let count = await cache.cachedCount
        XCTAssertNil(result)
        XCTAssertEqual(count, 0)
    }
}

private final class CallCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0
    func increment() { lock.lock(); count += 1; lock.unlock() }
    var value: Int { lock.lock(); defer { lock.unlock() }; return count }
}
