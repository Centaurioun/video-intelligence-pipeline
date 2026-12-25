import AVFoundation
import XCTest
@testable import VIPDesktop

@MainActor
final class PlaybackControllerTests: XCTestCase {
    private let probeURL = URL(fileURLWithPath: "/synthetic/coordinator-probe.mov")

    private static var primingSegment: PlaybackSegmentMapping {
        PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(
                start: CMTime(value: 1024, timescale: 12_288),
                duration: CMTime(value: 61_440, timescale: 12_288)
            ),
            target: CMTimeRange(
                start: .zero,
                duration: CMTime(value: 61_440, timescale: 12_288)
            )
        )
    }

    // MARK: - Validation Modes, Fractional Timebases, Overflow & Precision

    func testDiscoverValidationModePreservesRC02FallbackAndEnforcesRC03PresentationTime() {
        let rc02Mode = PlaybackController.discoverValidationMode(
            sourcePTS: nil, streamStartPTS: nil, relativePTS: 30,
            timebaseNumerator: 1, timebaseDenominator: 30
        )
        XCTAssertEqual(rc02Mode, .rc02SourceOffset(CMTime(value: 30, timescale: 30)))

        let rc03Mode = PlaybackController.discoverValidationMode(
            sourcePTS: 1054, streamStartPTS: 1024, relativePTS: 30,
            timebaseNumerator: 1, timebaseDenominator: 30
        )
        XCTAssertEqual(rc03Mode, .presentationTime(CMTime(value: 1054, timescale: 30)))
    }

    func testDiscoverValidationModeRejectsPartialInconsistentAndOverflowingPairs() {
        // Mismatched source_pts - stream_start_pts != relative_pts.
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: 1055, streamStartPTS: 1024, relativePTS: 30,
            timebaseNumerator: 1, timebaseDenominator: 30
        ))
        // Partial RC03 pairs fail closed.
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: 1054, streamStartPTS: nil, relativePTS: 30,
            timebaseNumerator: 1, timebaseDenominator: 30
        ))
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: nil, streamStartPTS: 1024, relativePTS: 30,
            timebaseNumerator: 1, timebaseDenominator: 30
        ))
        // Negative relative_pts and subtraction overflow fail closed.
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: 100, streamStartPTS: 110, relativePTS: -10,
            timebaseNumerator: 1, timebaseDenominator: 30
        ))
        XCTAssertNil(PlaybackController.discoverValidationMode(
            sourcePTS: Int64.max, streamStartPTS: -1, relativePTS: 0,
            timebaseNumerator: 1, timebaseDenominator: 30
        ))
    }

    func testFractionalTimebasesPreserveExactRationalPrecisionAndRejectOverflow() throws {
        let ntsc = try XCTUnwrap(sourcePTSAsCMTime(pts: 9001, timebaseNumerator: 1001, timebaseDenominator: 30_000))
        XCTAssertEqual(ntsc.value, 9_010_001)
        XCTAssertEqual(ntsc.timescale, 30_000)

        let film = try XCTUnwrap(sourcePTSAsCMTime(pts: 240, timebaseNumerator: 1001, timebaseDenominator: 24_000))
        XCTAssertEqual(film.value, 240_240)
        XCTAssertEqual(film.timescale, 24_000)

        // Overflow in pts * timebaseNumerator fails closed instead of saturating.
        XCTAssertNil(sourcePTSAsCMTime(pts: Int.max, timebaseNumerator: 2, timebaseDenominator: 30_000))
        // Invalid rational timebases fail closed.
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: 0, timebaseDenominator: 30_000))
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: -1, timebaseDenominator: 30_000))
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: 1, timebaseDenominator: 0))
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: 1, timebaseDenominator: -30_000))
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: Int(Int32.max) + 1, timebaseDenominator: 30_000))
        XCTAssertNil(sourcePTSAsCMTime(pts: 10, timebaseNumerator: 1, timebaseDenominator: Int(Int32.max) + 1))
    }

    // MARK: - Coordinator Mapping & Ambiguous Track / Asset Consistency

    func testCoordinateSeekAcceptsValidPrimingAndRC02Fallback() async {
        let probePlayer = AVPlayer()
        var soughtTarget: CMTime?
        let validCoordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [Self.primingSegment] },
            makePlayer: { _ in probePlayer },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, target in
                soughtTarget = target
                return true
            }
        )
        let validOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(CMTime(value: 0, timescale: 12_288)),
            coordinator: validCoordinator
        )
        XCTAssertEqual(validOutcome, .completed(player: probePlayer, targetTime: CMTime(value: 0, timescale: 12_288)))
        XCTAssertEqual(CMTimeCompare(soughtTarget ?? .invalid, .zero), 0)

        let rc02Seg = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 10, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let rc02Coordinator = PlaybackSeekCoordinator(
            loadVideoSegments: { _ in [rc02Seg] },
            makePlayer: { _ in probePlayer },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in true }
        )
        let rc02Outcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .rc02SourceOffset(CMTime(value: 30, timescale: 30)),
            coordinator: rc02Coordinator
        )
        XCTAssertEqual(rc02Outcome, .completed(player: probePlayer, targetTime: CMTime(value: 40, timescale: 30)))
    }

    func testCoordinateSeekRejectsMissingTrackAndSegmentLoadError() async {
        var playerCreated = false
        var seekCalled = false
        let makeUnreachedPlayer: PlaybackSeekCoordinator.PlayerFactory = { _ in
            playerCreated = true
            return AVPlayer()
        }
        let unreachedSeek: PlaybackSeekCoordinator.ZeroToleranceSeeker = { _, _ in
            seekCalled = true
            return true
        }

        let missingOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                loadVideoSegments: { _ in nil },
                makePlayer: makeUnreachedPlayer,
                awaitReadiness: { _, _ in .ready },
                performSeek: unreachedSeek
            )
        )
        XCTAssertEqual(missingOutcome, .editListRejected(reason: .missingVideoTrack))

        let loadErrorOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                loadVideoSegments: { _ in throw BridgeError.invalidPayload },
                makePlayer: makeUnreachedPlayer,
                awaitReadiness: { _, _ in .ready },
                performSeek: unreachedSeek
            )
        )
        XCTAssertEqual(loadErrorOutcome, .editListRejected(reason: .segmentLoadFailed))
        XCTAssertFalse(playerCreated)
        XCTAssertFalse(seekCalled)
    }

    func testCoordinateSeekRejectsWarpedEditListAndAmbiguousVideoTracks() async {
        var playerCreated = false
        var seekCalled = false
        let warped = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 1000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 900, timescale: 1000))
        )
        let warpedOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(CMTime(value: 500, timescale: 1000)),
            coordinator: PlaybackSeekCoordinator(
                loadVideoSegments: { _ in [warped] },
                makePlayer: { _ in playerCreated = true; return AVPlayer() },
                awaitReadiness: { _, _ in .ready },
                performSeek: { _, _ in seekCalled = true; return true }
            )
        )
        XCTAssertEqual(warpedOutcome, .editListRejected(reason: .unmappedOrUnsupportedEditList))

        let ambiguousOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                prepareAsset: { _, _ in .ambiguousVideoTrack(count: 2) },
                makePlayerForContext: { _ in playerCreated = true; return AVPlayer() },
                awaitReadiness: { _, _ in .ready },
                performBoundedSeek: { _, _, _ in seekCalled = true; return .completed }
            )
        )
        XCTAssertEqual(ambiguousOutcome, .editListRejected(reason: .ambiguousVideoTrack(count: 2)))
        XCTAssertFalse(playerCreated)
        XCTAssertFalse(seekCalled)
    }

    func testCoordinateSeekEnforcesAssetPlayerConsistency() async {
        let validatedAsset = AVURLAsset(url: URL(fileURLWithPath: "/synthetic/validated-a.mov"))
        let mismatchedAsset = AVURLAsset(url: URL(fileURLWithPath: "/synthetic/other-b.mov"))
        let context = PlaybackPreparedAssetContext(
            url: probeURL,
            asset: validatedAsset,
            validatedTrackID: 1,
            videoTrackCount: 1,
            segments: [Self.primingSegment]
        )

        var receivedAsset: AVAsset?
        let matchingCoordinator = PlaybackSeekCoordinator(
            prepareAsset: { _, _ in .prepared(context) },
            makePlayerForContext: { ctx in
                receivedAsset = ctx.asset
                return AVPlayer(playerItem: AVPlayerItem(asset: ctx.asset!))
            },
            awaitReadiness: { _, _ in .ready },
            performBoundedSeek: { _, _, _ in .completed }
        )
        let matchedOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: matchingCoordinator
        )
        guard case .completed(let player, _) = matchedOutcome else {
            return XCTFail("Expected matched asset to complete, got \(matchedOutcome)")
        }
        XCTAssertTrue(receivedAsset === validatedAsset)
        XCTAssertTrue(player.currentItem?.asset === validatedAsset)
        PlaybackController.disposePlayer(player)

        let mismatchedCoordinator = PlaybackSeekCoordinator(
            prepareAsset: { _, _ in .prepared(context) },
            makePlayerForContext: { _ in AVPlayer(playerItem: AVPlayerItem(asset: mismatchedAsset)) },
            awaitReadiness: { _, _ in .ready },
            performBoundedSeek: { _, _, _ in .completed }
        )
        let mismatchedOutcome = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: mismatchedCoordinator
        )
        XCTAssertEqual(mismatchedOutcome, .editListRejected(reason: .assetPlayerMismatch))
    }

    // MARK: - Bounded Preparation Timeout, Cancellation & Abandonment Cap

    func testPreparationTimeoutBoundsNonCooperativeLoaderAndSuppressesLateResult() async {
        let abortCount = LockedCounter()
        var lateContinuation: CheckedContinuation<[PlaybackSegmentMapping]?, Error>?
        let gate = PlaybackOperationGate(maxOutstandingOperations: 2)
        let coordinator = PlaybackSeekCoordinator(
            deadlines: PlaybackSeekDeadlines(preparation: .milliseconds(25), readiness: .seconds(1), seek: .seconds(1)),
            loadVideoSegments: { _ in
                try await withCheckedThrowingContinuation { continuation in
                    lateContinuation = continuation
                }
            },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in true },
            cancelPreparation: { abortCount.increment() },
            operationGate: gate
        )

        let outcome = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(outcome, .editListRejected(reason: .preparationTimedOut))
        XCTAssertEqual(abortCount.value, 1)
        // Accounting is synchronous before timeout returns (no async bookkeeping delay).
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)

        lateContinuation?.resume(returning: [Self.primingSegment])
        try? await Task.sleep(for: .milliseconds(20))
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)
    }

    func testPreparationCancellationInvokesAbortAndReturnsCancelled() async {
        let abortCount = LockedCounter()
        let gate = PlaybackOperationGate(maxOutstandingOperations: 2)
        var pending: CheckedContinuation<[PlaybackSegmentMapping]?, Error>?
        let coordinator = PlaybackSeekCoordinator(
            deadlines: PlaybackSeekDeadlines(preparation: .seconds(5), readiness: .seconds(1), seek: .seconds(1)),
            loadVideoSegments: { _ in
                try await withCheckedThrowingContinuation { continuation in
                    pending = continuation
                }
            },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in true },
            cancelPreparation: { abortCount.increment() },
            operationGate: gate
        )

        var observedOutcome: PlaybackSeekOutcome?
        let task = Task { @MainActor in
            observedOutcome = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        }
        try? await Task.sleep(for: .milliseconds(20))
        task.cancel()
        await task.value
        XCTAssertEqual(observedOutcome, .cancelled)
        XCTAssertEqual(abortCount.value, 1)
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)

        pending?.resume(returning: nil)
        try? await Task.sleep(for: .milliseconds(20))
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)
    }

    func testRepeatedTimeoutsAtomicallyEnforceGateLimitWithoutBookkeepingDelay() async {
        let gate = PlaybackOperationGate(maxOutstandingOperations: 2)
        var hungContinuations: [CheckedContinuation<[PlaybackSegmentMapping]?, Error>] = []
        var loadInvocations = 0
        var shouldHang = true
        let coordinator = PlaybackSeekCoordinator(
            deadlines: PlaybackSeekDeadlines(preparation: .milliseconds(20), readiness: .seconds(1), seek: .seconds(1)),
            loadVideoSegments: { _ in
                loadInvocations += 1
                guard shouldHang else { return [Self.primingSegment] }
                return try await withCheckedThrowingContinuation { continuation in
                    hungContinuations.append(continuation)
                }
            },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in true },
            operationGate: gate
        )

        let first = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(first, .editListRejected(reason: .preparationTimedOut))
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)

        let second = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(second, .editListRejected(reason: .preparationTimedOut))
        XCTAssertEqual(gate.outstandingCount, 2)
        XCTAssertEqual(gate.abandonedCount, 2)

        // Immediately issue a 3rd replacement with zero sleep; must fail closed without starting loader.
        let rejected = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(rejected, .abandonedWorkLimitReached)
        XCTAssertEqual(loadInvocations, 2)

        // Settling one hung operation frees exactly one slot for a replacement.
        shouldHang = false
        hungContinuations.removeFirst().resume(returning: nil)
        try? await Task.sleep(for: .milliseconds(20))
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)

        let recovered = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        if case .completed = recovered {
            XCTAssertEqual(gate.outstandingCount, 1)
            XCTAssertEqual(gate.abandonedCount, 1)
        } else {
            XCTFail("Expected coordinator to admit replacement after one slot settled, got \(recovered)")
        }

        hungContinuations.removeFirst().resume(returning: nil)
        try? await Task.sleep(for: .milliseconds(20))
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)
    }

    func testDefaultCoordinatorWiringSharesOperationGateAcrossPreparationAndSeek() async {
        let gate = PlaybackOperationGate(maxOutstandingOperations: 1)
        let defaultCoordinator = PlaybackSeekCoordinator(
            deadlines: PlaybackSeekDeadlines(preparation: .milliseconds(25), readiness: .milliseconds(25), seek: .milliseconds(25)),
            operationGate: gate
        )
        XCTAssertTrue(defaultCoordinator.operationGate === gate)

        // Default performBoundedSeek reserves and releases the gate permit cleanly on an empty player.
        let emptySeek = await defaultCoordinator.performBoundedSeek(AVPlayer(), .zero, .milliseconds(25))
        XCTAssertEqual(emptySeek, .failed)
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)

        // Exhaust the shared gate through an actual timed-out bounded seek (not manual prefill).
        var lateSeekCallback: (@Sendable (Bool) -> Void)?
        let timedOut = await PlaybackController.runBoundedSeek(
            timeout: .milliseconds(20),
            gate: gate,
            onAbort: nil,
            startSeek: { complete in lateSeekCallback = complete }
        )
        XCTAssertEqual(timedOut, .timedOut)
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)

        // Default preparation, default seek, and coordinator.seek all fail closed against the same gate.
        let blockedPrep = await defaultCoordinator.prepareAsset(probeURL, .milliseconds(25))
        if case .abandonedWorkLimitReached = blockedPrep {
            // Expected from default prepareValidatedAssetContext gate wiring.
        } else {
            XCTFail("Expected default prepareAsset to honor shared gate, got \(blockedPrep)")
        }
        let blockedSeek = await defaultCoordinator.performBoundedSeek(AVPlayer(), .zero, .milliseconds(25))
        XCTAssertEqual(blockedSeek, .abandonedWorkLimitReached)
        let blockedCoord = await defaultCoordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(blockedCoord, .abandonedWorkLimitReached)

        // Duplicate late settlement must release capacity exactly once without underflow.
        lateSeekCallback?(true)
        lateSeekCallback?(false)
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)
    }

    // MARK: - Readiness Ordering, Reentrancy, Cancellation & Timeout

    func testAwaitReadinessHandlesBoundedTimeoutAndImmediateZeroTimeout() async {
        let item = AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-timeout-probe.mov"))
        let readiness = await PlaybackController.awaitReadiness(item, timeout: .milliseconds(30))
        XCTAssertEqual(readiness, .timedOut)

        let ready = await PlaybackController.awaitReadyToPlay(item, timeout: .milliseconds(30))
        XCTAssertFalse(ready)

        let immediateTimeout = await PlaybackController.awaitReadiness(item, timeout: .zero)
        XCTAssertEqual(immediateTimeout, .timedOut)
    }

    func testAwaitReadinessDoesNotDeadlockOnSynchronousCallbackDuringObserverRegistration() async {
        let invalidated = LockedCounter()
        let result = await PlaybackController.awaitReadiness(
            currentStatus: { .unknown },
            observeStatus: { onStatus in
                // Simulate synchronous KVO delivery inside observe(...) before observe returns.
                onStatus(.readyToPlay)
                onStatus(.failed) // Duplicate late callback must be suppressed.
                return { invalidated.increment() }
            },
            timeout: .seconds(2)
        )
        XCTAssertEqual(result, .ready)
        XCTAssertEqual(invalidated.value, 1)
    }

    func testAwaitReadinessCatchesTransitionBetweenInitialCheckAndPostRegistrationRecheck() async {
        var reads = 0
        let invalidated = LockedCounter()
        let result = await PlaybackController.awaitReadiness(
            currentStatus: {
                reads += 1
                // First read (pre-registration): .unknown; second read (post-registration): .readyToPlay.
                return reads == 1 ? .unknown : .readyToPlay
            },
            observeStatus: { _ in
                // KVO misses the transition that happened right before registration.
                return { invalidated.increment() }
            },
            timeout: .seconds(2)
        )
        XCTAssertEqual(result, .ready)
        XCTAssertEqual(reads, 2)
        XCTAssertEqual(invalidated.value, 1)
    }

    func testAwaitReadinessCleansUpObserverOnCancellationAndTimeout() async {
        let cancelInvalidated = LockedCounter()
        let cancelTask = Task {
            await PlaybackController.awaitReadiness(
                currentStatus: { .unknown },
                observeStatus: { _ in return { cancelInvalidated.increment() } },
                timeout: .seconds(5)
            )
        }
        try? await Task.sleep(for: .milliseconds(20))
        cancelTask.cancel()
        let cancelResult = await cancelTask.value
        XCTAssertEqual(cancelResult, .cancelled)
        XCTAssertEqual(cancelInvalidated.value, 1)

        let timeoutInvalidated = LockedCounter()
        var capturedCallback: (@Sendable (AVPlayerItem.Status) -> Void)?
        let timeoutResult = await PlaybackController.awaitReadiness(
            currentStatus: { .unknown },
            observeStatus: { onStatus in
                capturedCallback = onStatus
                return { timeoutInvalidated.increment() }
            },
            timeout: .milliseconds(25)
        )
        XCTAssertEqual(timeoutResult, .timedOut)
        XCTAssertEqual(timeoutInvalidated.value, 1)
        // Late KVO callback after timeout must be a safe no-op (exactly-once completion).
        capturedCallback?(.readyToPlay)
        XCTAssertEqual(timeoutInvalidated.value, 1)
    }

    // MARK: - Seek Timeout, Failure, Cancellation & Late Callback Suppression

    func testCoordinateSeekHandlesReadinessAndSeekFailuresAndSeekTimeout() async {
        let readinessTimeout = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                readinessTimeout: .milliseconds(25),
                loadVideoSegments: { _ in [Self.primingSegment] },
                makePlayer: { _ in AVPlayer() },
                awaitReadiness: { _, _ in .timedOut },
                performSeek: { _, _ in true }
            )
        )
        XCTAssertEqual(readinessTimeout, .readinessFailed(timedOut: true))

        let readinessFailed = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                loadVideoSegments: { _ in [Self.primingSegment] },
                makePlayer: { _ in AVPlayer() },
                awaitReadiness: { _, _ in .failed },
                performSeek: { _, _ in true }
            )
        )
        XCTAssertEqual(readinessFailed, .readinessFailed(timedOut: false))

        let seekFailed = await PlaybackController.coordinateSeek(
            url: probeURL,
            mode: .presentationTime(.zero),
            coordinator: PlaybackSeekCoordinator(
                loadVideoSegments: { _ in [Self.primingSegment] },
                makePlayer: { _ in AVPlayer() },
                awaitReadiness: { _, _ in .ready },
                performSeek: { _, _ in false }
            )
        )
        XCTAssertEqual(seekFailed, .seekFailed)
    }

    func testSeekTimeoutInvokesCancelSeekAndSuppressesLateCallback() async {
        var cancelSeekInvocations = 0
        var lateSeekContinuation: CheckedContinuation<Bool, Never>?
        let gate = PlaybackOperationGate(maxOutstandingOperations: 2)
        let coordinator = PlaybackSeekCoordinator(
            deadlines: PlaybackSeekDeadlines(preparation: .seconds(1), readiness: .seconds(1), seek: .milliseconds(25)),
            loadVideoSegments: { _ in [Self.primingSegment] },
            makePlayer: { _ in AVPlayer() },
            awaitReadiness: { _, _ in .ready },
            performSeek: { _, _ in
                await withCheckedContinuation { continuation in
                    lateSeekContinuation = continuation
                }
            },
            cancelSeek: { _ in cancelSeekInvocations += 1 },
            operationGate: gate
        )

        let outcome = await coordinator.seek(url: probeURL, mode: .presentationTime(.zero))
        XCTAssertEqual(outcome, .seekTimedOut)
        // Abandonment is accounted synchronously before timeout returns.
        XCTAssertEqual(gate.outstandingCount, 1)
        XCTAssertEqual(gate.abandonedCount, 1)
        try? await Task.sleep(for: .milliseconds(15))
        XCTAssertEqual(cancelSeekInvocations, 1)

        // Late completion after timeout must not crash or re-resume continuation.
        lateSeekContinuation?.resume(returning: true)
        try? await Task.sleep(for: .milliseconds(20))
        XCTAssertEqual(gate.outstandingCount, 0)
        XCTAssertEqual(gate.abandonedCount, 0)
    }

    // MARK: - Repeated Identical-Owner Operation Identity

    func testPlaybackControllerMintsUniqueTokensForRepeatedIdenticalOwnerRequests() {
        let controller = PlaybackController()
        let owner = PlaybackPresentationOwner.candidate("video-hit:same-hit")

        let first = controller.beginPlayback(owner: owner)
        let second = controller.beginPlayback(owner: owner)
        XCTAssertGreaterThan(second, first)
        XCTAssertFalse(controller.isCurrent(token: first, owner: owner))
        XCTAssertTrue(controller.isCurrent(token: second, owner: owner))
    }
}

private final class LockedCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0

    func increment() {
        lock.lock()
        count += 1
        lock.unlock()
    }

    var value: Int {
        lock.lock()
        defer { lock.unlock() }
        return count
    }
}
