import CoreGraphics
import CryptoKit
import Foundation
import XCTest
@testable import VIPDesktop

final class MediaImageCacheTests: XCTestCase {
    func testCachedPresentationLookupUsesBoundedCacheAndDefaultBudgetIs64MiB() async throws {
        let (key, sample, png) = try payload()
        let cache = await MainActor.run { MediaImageCache() }
        let identity = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
        await cache.select(identity)
        let decoded = await cache.image(for: identity, descriptor: MediaImageDescriptor(sample: sample), data: png)
        let lookedUp = await cache.cachedImage(for: identity)
        let count = await cache.cachedCount
        let cost = await cache.cachedCost
        XCTAssertNotNil(decoded)
        XCTAssertTrue(decoded === lookedUp)
        XCTAssertEqual(count, 1, "Presentation lookup must not create a second retained image entry")
        XCTAssertLessThanOrEqual(cost, 64 * 1024 * 1024)
        let defaultLimit = await MainActor.run { MediaImageCache.defaultCostLimit }
        XCTAssertEqual(defaultLimit, 64 * 1024 * 1024)
    }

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

    private func sourceKey(from hit: HitKey, occurrenceID: String? = nil) -> SourceKey {
        let value: [String: Any] = [
            "catalog_sha256": hit.snapshotSHA256,
            "occurrence_id": occurrenceID ?? hit.occurrenceID,
            "source_revision_id": hit.sourceRevisionID,
            "source_sha256": hit.sourceSHA256,
            "stream_index": hit.streamIndex,
        ]
        return try! JSONDecoder().decode(SourceKey.self, from: JSONSerialization.data(withJSONObject: value))
    }

    func testTypedSourceAndWindowIdentitiesRemainDistinctAndComplete() async throws {
        let (hit, sample, _) = try payload()
        let source = sourceKey(from: hit)
        let sameBytesWindow = MediaImageRequestIdentity(hit: hit, sample: sample, generation: 7)
        let sameBytesSource = MediaImageRequestIdentity(source: source, sample: sample, generation: 7)
        XCTAssertNotEqual(sameBytesSource, sameBytesWindow)

        let secondOccurrence = MediaImageRequestIdentity(
            source: sourceKey(from: hit, occurrenceID: "another-occurrence"), sample: sample, generation: 7)
        XCTAssertNotEqual(sameBytesSource, secondOccurrence)

        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let fixture = try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/ui04_media_manifest_ready.json"))
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture) as? [String: Any])
        var scope = try XCTUnwrap(object["scope"] as? [String: Any])
        var hitObject = try XCTUnwrap(scope["hit"] as? [String: Any])
        hitObject["query_id"] = "different-query"
        scope["hit"] = hitObject
        object["scope"] = scope
        let secondHit = try JSONDecoder().decode(HitKey.self, from: JSONSerialization.data(withJSONObject: hitObject))
        XCTAssertNotEqual(sameBytesWindow, MediaImageRequestIdentity(hit: secondHit, sample: sample, generation: 7))
    }

    func testLateWindowDecodeCannotBecomeSelectedAfterSourceSwitch() async throws {
        let (hit, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let decoded = image()
        let gate = DecodeGate()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in gate.enterAndWait(); return decoded })
        }
        let window = MediaImageRequestIdentity(hit: hit, sample: sample, generation: 1)
        let source = MediaImageRequestIdentity(source: sourceKey(from: hit), sample: sample, generation: 1)
        await cache.select(window)
        let pending = Task { await cache.image(for: window, descriptor: descriptor, data: png) }
        await gate.waitForEntries(1)
        await cache.select(source)
        gate.open(1)
        let result = await pending.value
        let selected = await cache.selectedIdentity
        let count = await cache.cachedCount
        XCTAssertNil(result)
        XCTAssertEqual(selected, source)
        XCTAssertEqual(count, 0)
    }

    func testRejectsIdentityDigestAndOversizedPayloadBeforeDecoder() async throws {
        let (key, sample, png) = try payload(mismatchedDigest: true)
        let descriptor = MediaImageDescriptor(sample: sample)
        XCTAssertTrue(descriptor.isReady)
        XCTAssertEqual(descriptor.sampleID, sample.sampleID)
        XCTAssertEqual(descriptor.byteLength, Int64(png.count))
        let calls = CallCounter()
        let cache = await MainActor.run { MediaImageCache(decodeImage: { _, _, _, _ in calls.increment(); return nil }) }
        let request = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
        let other = MediaImageRequestIdentity(hit: key, sample: sample, generation: 2)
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
        let request = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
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
        let first = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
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
        let second = MediaImageRequestIdentity(hit: key, sample: sample, generation: 2)
        await cache.select(second)
        _ = await cache.image(for: second, descriptor: descriptor, data: png)
        XCTAssertEqual(calls.value, 2)
        let secondCount = await cache.cachedCount
        let cost = await cache.cachedCost
        XCTAssertEqual(secondCount, 1)
        XCTAssertLessThanOrEqual(cost, 4)
    }

    func testDerivativeAndProfileProduceDistinctCacheEntriesWithoutSubstitution() async throws {
        let (key, card, png) = try payload()
        let root = (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
        let fixture = try Data(contentsOf: root.appendingPathComponent("tests/contracts/bridge_wire/ui04_media_manifest_ready.json"))
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture) as? [String: Any])
        var selectedObject = try XCTUnwrap(object["sample"] as? [String: Any])
        selectedObject["sample_id"] = "s-selected"
        selectedObject["derivative_id"] = "deriv-selected"
        selectedObject["profile"] = "SELECTED"
        selectedObject["byte_length"] = png.count
        selectedObject["width"] = 1
        selectedObject["height"] = 1
        selectedObject["artifact_sha256"] = SHA256.hash(data: png).map { String(format: "%02x", $0) }.joined()
        object["sample"] = selectedObject
        let selected = try JSONDecoder().decode(MediaSample.self, from: JSONSerialization.data(withJSONObject: selectedObject))
        let cardIdentity = MediaImageRequestIdentity(hit: key, sample: card, generation: 1)
        let selectedIdentity = MediaImageRequestIdentity(hit: key, sample: selected, generation: 1)
        XCTAssertNotEqual(cardIdentity, selectedIdentity)
        let cache = await MainActor.run { MediaImageCache() }
        await cache.select(cardIdentity)
        let substituted = await cache.image(for: cardIdentity, descriptor: MediaImageDescriptor(sample: selected), data: png)
        XCTAssertNil(substituted)
        let cardImage = await cache.image(for: cardIdentity, descriptor: MediaImageDescriptor(sample: card), data: png)
        XCTAssertNotNil(cardImage)
        await cache.select(selectedIdentity)
        let selectedImage = await cache.image(for: selectedIdentity, descriptor: MediaImageDescriptor(sample: selected), data: png)
        XCTAssertNotNil(selectedImage)
        let count = await cache.cachedCount
        XCTAssertEqual(count, 2)
    }

    func testLateDecodedImageIsDroppedAfterSelectionChanges() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in Thread.sleep(forTimeInterval: 0.05); return decoded })
        }
        let request = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
        await cache.select(request)
        let pending = Task { await cache.image(for: request, descriptor: descriptor, data: png) }
        await Task.yield()
        await cache.select(nil)
        let result = await pending.value
        let count = await cache.cachedCount
        XCTAssertNil(result)
        XCTAssertEqual(count, 0)
    }

    func testCancelledQueuedDecodesReleaseBoundedRequestsAndEncodedBytes() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let gate = DecodeGate()
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in gate.enterAndWait(); return decoded })
        }
        let ids = (1...4).map { MediaImageRequestIdentity(hit: key, sample: sample, generation: UInt64($0)) }
        await cache.select(ids[0])
        let first = Task { await cache.image(for: ids[0], descriptor: descriptor, data: png) }
        await gate.waitForEntries(1)
        await cache.select(ids[1])
        let second = Task { await cache.image(for: ids[1], descriptor: descriptor, data: png) }
        await gate.waitForEntries(2)
        await cache.select(ids[2])
        let queued = Task { await cache.image(for: ids[2], descriptor: descriptor, data: png) }
        await waitForPendingCount(3, cache: cache)
        let count = await cache.inFlightCount
        let bytes = await cache.pendingEncodedBytes
        XCTAssertEqual(count, 3)
        XCTAssertEqual(bytes, png.count * 3)
        await cache.select(nil)
        let cancelledQueuedResult = await queued.value
        XCTAssertNil(cancelledQueuedResult)
        let clearedCount = await cache.inFlightCount
        let clearedBytes = await cache.pendingEncodedBytes
        XCTAssertEqual(clearedCount, 2, "Cancelled decodes remain reserved while their decoder closures still retain input.")
        XCTAssertEqual(clearedBytes, png.count * 2, "Cancellation must not release encoded-byte accounting while active tasks still retain input.")
        await cache.select(ids[3])
        let replacement = Task { await cache.image(for: ids[3], descriptor: descriptor, data: png) }
        gate.open(2)
        await gate.waitForEntries(3)
        gate.open(1)
        let replacementResult = await replacement.value
        _ = await (first.value, second.value)
        XCTAssertNotNil(replacementResult)
        XCTAssertEqual(gate.entries, 3)
        let completedCount = await cache.inFlightCount
        let completedBytes = await cache.pendingEncodedBytes
        XCTAssertEqual(completedCount, 0)
        XCTAssertEqual(completedBytes, 0)
    }

    func testCoalescedWaitersShareDecodeAndCancellationOfOneCallerKeepsWork() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let gate = DecodeGate()
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in gate.enterAndWait(); return decoded })
        }
        let request = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
        await cache.select(request)
        let a = Task { await cache.image(for: request, descriptor: descriptor, data: png) }
        await gate.waitForEntries(1)
        let b = Task { await cache.image(for: request, descriptor: descriptor, data: png) }
        await Task.yield()
        a.cancel()
        gate.open(1)
        let first = await a.value
        let second = await b.value
        XCTAssertNotNil(first)
        XCTAssertNotNil(second)
        XCTAssertEqual(gate.entries, 1)
    }

    func testCancellationKeepsActiveDecodeReservationsUntilTasksTerminate() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let gate = DecodeGate()
        let decoded = image()
        let maximumPendingCount = await MainActor.run { MediaImageCache.maximumPendingDecodeCount }
        let maximumPendingBytes = await MainActor.run { MediaImageCache.maximumPendingEncodedBytes }
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in gate.enterAndWait(); return decoded })
        }
        let firstID = MediaImageRequestIdentity(hit: key, sample: sample, generation: 1)
        let secondID = MediaImageRequestIdentity(hit: key, sample: sample, generation: 2)
        await cache.select(firstID)
        let first = Task { await cache.image(for: firstID, descriptor: descriptor, data: png) }
        await gate.waitForEntries(1)
        await cache.select(secondID)
        let second = Task { await cache.image(for: secondID, descriptor: descriptor, data: png) }
        await gate.waitForEntries(2)
        await cache.select(nil)
        let retainedCount = await cache.inFlightCount
        XCTAssertEqual(retainedCount, 2, "Both active tasks still retain their encoded input until decode exits.")
        for generation in 3...52 {
            let queuedID = MediaImageRequestIdentity(hit: key, sample: sample, generation: UInt64(generation))
            await cache.select(queuedID)
            let queued = Task { await cache.image(for: queuedID, descriptor: descriptor, data: png) }
            await waitForPendingCount(3, cache: cache)
            let retainedCount = await cache.inFlightCount
            let retainedBytes = await cache.pendingEncodedBytes
            XCTAssertLessThanOrEqual(retainedCount, maximumPendingCount)
            XCTAssertLessThanOrEqual(retainedBytes, maximumPendingBytes)
            XCTAssertEqual(retainedBytes, png.count * 3)
            await cache.select(nil)
            let cancelledResult = await queued.value
            XCTAssertNil(cancelledResult)
            let afterCancellationCount = await cache.inFlightCount
            let afterCancellationBytes = await cache.pendingEncodedBytes
            XCTAssertEqual(afterCancellationCount, 2)
            XCTAssertEqual(afterCancellationBytes, png.count * 2)
        }
        gate.open(2)
        _ = await (first.value, second.value)
        let completedCount = await cache.inFlightCount
        XCTAssertEqual(completedCount, 0)
    }

    func testCancelledQueuedPayloadIsReleasedWhileBothDecodePermitsRemainOccupied() async throws {
        let (key, sample, png) = try payload()
        let descriptor = MediaImageDescriptor(sample: sample)
        let gate = DecodeGate()
        let firstStorage = PayloadReleaseProbe()
        let secondStorage = PayloadReleaseProbe()
        let queuedStorage = PayloadReleaseProbe()
        var firstData: Data? = Self.ownedData(copying: png, releaseProbe: firstStorage)
        var secondData: Data? = Self.ownedData(copying: png, releaseProbe: secondStorage)
        var queuedData: Data? = Self.ownedData(copying: png, releaseProbe: queuedStorage)
        let decoded = image()
        let cache = await MainActor.run {
            MediaImageCache(decodeImage: { _, _, _, _ in gate.enterAndWait(); return decoded })
        }
        let ids = (1...3).map { MediaImageRequestIdentity(hit: key, sample: sample, generation: UInt64($0)) }
        await cache.select(ids[0])
        let first = Self.startDecode(cache: cache, identity: ids[0], descriptor: descriptor, data: firstData!)
        firstData = nil
        await gate.waitForEntries(1)
        await cache.select(ids[1])
        let second = Self.startDecode(cache: cache, identity: ids[1], descriptor: descriptor, data: secondData!)
        secondData = nil
        await gate.waitForEntries(2)
        await cache.select(ids[2])
        let queued = Self.startDecode(cache: cache, identity: ids[2], descriptor: descriptor, data: queuedData!)
        queuedData = nil
        await waitForPendingCount(3, cache: cache)

        XCTAssertFalse(firstStorage.wasReleased)
        XCTAssertFalse(secondStorage.wasReleased)
        XCTAssertFalse(queuedStorage.wasReleased)
        XCTAssertEqual(gate.entries, 2)

        await cache.select(nil)
        let queuedResult = await queued.value
        XCTAssertNil(queuedResult)
        XCTAssertTrue(queuedStorage.waitForRelease(), "The cancelled queued task must relinquish its actual encoded allocation while both decode permits remain occupied.")
        XCTAssertFalse(firstStorage.wasReleased, "An active decoder still owns its encoded allocation.")
        XCTAssertFalse(secondStorage.wasReleased, "An active decoder still owns its encoded allocation.")
        XCTAssertEqual(gate.entries, 2)

        gate.open(2)
        _ = await (first.value, second.value)
        XCTAssertTrue(firstStorage.waitForRelease())
        XCTAssertTrue(secondStorage.waitForRelease())
    }

    private static func startDecode(cache: MediaImageCache, identity: MediaImageRequestIdentity, descriptor: MediaImageDescriptor, data: Data) -> Task<CGImage?, Never> {
        Task { await cache.image(for: identity, descriptor: descriptor, data: data) }
    }

    private static func ownedData(copying source: Data, releaseProbe: PayloadReleaseProbe) -> Data {
        let storage = UnsafeMutableRawPointer.allocate(byteCount: source.count, alignment: 16)
        source.copyBytes(to: UnsafeMutableBufferPointer(start: storage.assumingMemoryBound(to: UInt8.self), count: source.count), count: source.count)
        return Data(bytesNoCopy: storage, count: source.count, deallocator: .custom { pointer, _ in
            pointer.deallocate()
            releaseProbe.markReleased()
        })
    }

    private func waitForPendingCount(_ expected: Int, cache: MediaImageCache) async {
        for _ in 0..<10_000 {
            if await cache.inFlightCount >= expected { return }
            await Task.yield()
        }
        XCTFail("Timed out waiting for \(expected) retained decode tasks.")
    }
}

private final class CallCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0
    func increment() { lock.lock(); count += 1; lock.unlock() }
    var value: Int { lock.lock(); defer { lock.unlock() }; return count }
}

private final class DecodeGate: @unchecked Sendable {
    private let condition = NSCondition()
    private var count = 0
    private var permits = 0
    var entries: Int { condition.lock(); defer { condition.unlock() }; return count }
    func enterAndWait() {
        condition.lock()
        count += 1
        condition.broadcast()
        while permits == 0 { condition.wait() }
        permits -= 1
        condition.unlock()
    }
    func waitForEntries(_ expected: Int) async {
        while entries < expected { await Task.yield() }
    }
    func open(_ amount: Int) {
        condition.lock(); permits += amount; condition.broadcast(); condition.unlock()
    }
}

private final class PayloadReleaseProbe: @unchecked Sendable {
    private let condition = NSCondition()
    private var released = false
    var wasReleased: Bool { condition.lock(); defer { condition.unlock() }; return released }
    func markReleased() { condition.lock(); released = true; condition.broadcast(); condition.unlock() }
    func waitForRelease() -> Bool {
        condition.lock(); defer { condition.unlock() }
        let deadline = Date(timeIntervalSinceNow: 2)
        while !released && condition.wait(until: deadline) {}
        return released
    }
}
