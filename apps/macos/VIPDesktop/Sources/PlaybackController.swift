import AVFoundation
import Foundation

struct PlaybackSegmentMapping: Equatable, Sendable {
    let isEmpty: Bool
    let source: CMTimeRange
    let target: CMTimeRange

    init(isEmpty: Bool, source: CMTimeRange, target: CMTimeRange) {
        self.isEmpty = isEmpty
        self.source = source
        self.target = target
    }

    init(segment: AVAssetTrackSegment) {
        self.isEmpty = segment.isEmpty
        self.source = segment.timeMapping.source
        self.target = segment.timeMapping.target
    }
}

enum PlaybackSeekValidationMode: Equatable, Sendable {
    /// Strict 502-C validation in the AVFoundation track presentation/target timeline
    /// (`PlaybackController.mapPresentationTimeToTarget`). Required for Collections,
    /// video-hit playback, and RC03 Discover responses carrying `source_pts` and
    /// `stream_start_pts`.
    case presentationTime(CMTime)

    /// Explicit RC02 compatibility fallback (`PlaybackController.mapSourceOffsetToTarget`),
    /// permitted only when a legacy Discover bridge omits both `source_pts` and
    /// `stream_start_pts`.
    case rc02SourceOffset(CMTime)
}

enum PlaybackEditListRejectionReason: Equatable, Sendable {
    case missingVideoTrack
    case ambiguousVideoTrack(count: Int)
    case segmentLoadFailed
    case preparationTimedOut
    case unmappedOrUnsupportedEditList
    case assetPlayerMismatch

    var statusMessage: String {
        switch self {
        case .missingVideoTrack:
            return "Playback authorized · source timing could not be verified (no video track)."
        case .ambiguousVideoTrack(let count):
            return "Playback authorized · source timing could not be verified (ambiguous container with \(count) video tracks)."
        case .segmentLoadFailed:
            return "Playback authorized · source timing could not be verified (track segments unavailable)."
        case .preparationTimedOut:
            return "Playback authorized · source track segment inspection timed out."
        case .unmappedOrUnsupportedEditList:
            return "Playback authorized · source timing could not be verified (unsupported edit list)."
        case .assetPlayerMismatch:
            return "Playback authorized · player asset did not match validated source context."
        }
    }
}

enum PlaybackReadinessResult: Equatable, Sendable {
    case ready
    case failed
    case timedOut
    case cancelled
}

enum PlaybackSeekStageResult: Equatable, Sendable {
    case completed
    case failed
    case timedOut
    case cancelled
}

enum PlaybackSeekOutcome: Equatable {
    case completed(player: AVPlayer, targetTime: CMTime)
    case editListRejected(reason: PlaybackEditListRejectionReason)
    case readinessFailed(timedOut: Bool)
    case seekFailed
    case seekTimedOut
    case abandonedWorkLimitReached
    case cancelled

    var statusMessage: String {
        switch self {
        case .completed:
            return "Source seek completed."
        case .editListRejected(let reason):
            return reason.statusMessage
        case .readinessFailed(let timedOut):
            return timedOut
                ? "Playback authorized · player readiness timed out."
                : "Playback authorized · player item failed to become ready."
        case .seekFailed:
            return "Playback authorized · source seek failed."
        case .seekTimedOut:
            return "Playback authorized · source seek timed out."
        case .abandonedWorkLimitReached:
            return "Playback paused · previous framework operations are still unwinding."
        case .cancelled:
            return "Playback cancelled before seek completed."
        }
    }
}

struct PlaybackSeekDeadlines: Equatable, Sendable {
    let preparation: Duration
    let readiness: Duration
    let seek: Duration

    static let `default` = PlaybackSeekDeadlines(
        preparation: PlaybackController.defaultPreparationTimeout,
        readiness: PlaybackController.defaultReadinessTimeout,
        seek: PlaybackController.defaultSeekTimeout
    )

    init(
        preparation: Duration = PlaybackController.defaultPreparationTimeout,
        readiness: Duration = PlaybackController.defaultReadinessTimeout,
        seek: Duration = PlaybackController.defaultSeekTimeout
    ) {
        self.preparation = preparation
        self.readiness = readiness
        self.seek = seek
    }
}

/// Validated asset and single-video-track context produced during preparation and
/// reused for `AVPlayerItem` construction so playback uses the same validated asset.
struct PlaybackPreparedAssetContext {
    let url: URL
    let asset: AVAsset?
    let validatedTrackID: CMPersistentTrackID?
    let videoTrackCount: Int
    let segments: [PlaybackSegmentMapping]

    static func synthetic(
        url: URL,
        segments: [PlaybackSegmentMapping],
        videoTrackCount: Int = 1,
        validatedTrackID: CMPersistentTrackID? = nil
    ) -> PlaybackPreparedAssetContext {
        PlaybackPreparedAssetContext(
            url: url,
            asset: nil,
            validatedTrackID: validatedTrackID,
            videoTrackCount: videoTrackCount,
            segments: segments
        )
    }

    static func urlOnly(_ url: URL) -> PlaybackPreparedAssetContext {
        PlaybackPreparedAssetContext(
            url: url,
            asset: nil,
            validatedTrackID: nil,
            videoTrackCount: 0,
            segments: []
        )
    }
}

/// Tracks residual non-cooperative framework operations that have not yet exited
/// after caller timeout or cancellation. Prevents repeated replacement bursts from
/// accumulating unbounded detached framework work without introducing a scheduler.
///
/// AVFoundation limit: `AVAsset.cancelLoading()` and `AVPlayerItem.cancelPendingSeeks()`
/// are best-effort; caller timeout bounds caller completion but does not prove
/// underlying OS-thread termination inside CoreMedia/MediaToolbox.
@MainActor
final class PlaybackOperationGate {
    static let defaultMaxResidualAbandoned = 4

    let maxResidualAbandoned: Int
    private(set) var residualAbandonedCount: Int = 0

    init(maxResidualAbandoned: Int = defaultMaxResidualAbandoned) {
        self.maxResidualAbandoned = max(1, maxResidualAbandoned)
    }

    var canAcceptOperation: Bool {
        residualAbandonedCount < maxResidualAbandoned
    }

    func recordAbandonedStart() {
        residualAbandonedCount += 1
    }

    func recordAbandonedFinish() {
        residualAbandonedCount = max(0, residualAbandonedCount - 1)
    }
}

@MainActor
struct PlaybackSeekCoordinator {
    typealias PreparationOutcome = PlaybackPreparationOutcome
    typealias AssetPreparer = @MainActor (URL, Duration) async -> PreparationOutcome
    typealias SegmentLoader = @MainActor (URL) async throws -> [PlaybackSegmentMapping]?
    typealias ContextPlayerFactory = @MainActor (PlaybackPreparedAssetContext) -> AVPlayer
    typealias PlayerFactory = @MainActor (URL) -> AVPlayer
    typealias ReadinessWaiter = @MainActor (AVPlayer, Duration) async -> PlaybackReadinessResult
    typealias BoundedSeeker = @MainActor (AVPlayer, CMTime, Duration) async -> PlaybackSeekStageResult
    typealias ZeroToleranceSeeker = @MainActor (AVPlayer, CMTime) async -> Bool

    let deadlines: PlaybackSeekDeadlines
    let prepareAsset: AssetPreparer
    let makePlayer: ContextPlayerFactory
    let awaitReadiness: ReadinessWaiter
    let performBoundedSeek: BoundedSeeker
    let operationGate: PlaybackOperationGate

    var readinessTimeout: Duration { deadlines.readiness }

    static let live = PlaybackSeekCoordinator()

    init(
        deadlines: PlaybackSeekDeadlines = .default,
        prepareAsset: @escaping AssetPreparer = { url, timeout in
            await PlaybackController.prepareValidatedAssetContext(for: url, timeout: timeout)
        },
        makePlayerForContext: @escaping ContextPlayerFactory = { context in
            let item = context.asset.map(AVPlayerItem.init(asset:))
                ?? AVPlayerItem(asset: AVURLAsset(url: context.url))
            return AVPlayer(playerItem: item)
        },
        awaitReadiness: @escaping ReadinessWaiter = { player, timeout in
            guard let item = player.currentItem else { return .failed }
            return await PlaybackController.awaitReadiness(item, timeout: timeout)
        },
        performBoundedSeek: @escaping BoundedSeeker = { player, target, timeout in
            await PlaybackController.performBoundedSeek(player: player, to: target, timeout: timeout)
        },
        operationGate: PlaybackOperationGate = PlaybackOperationGate()
    ) {
        self.deadlines = deadlines
        self.prepareAsset = prepareAsset
        self.makePlayer = makePlayerForContext
        self.awaitReadiness = awaitReadiness
        self.performBoundedSeek = performBoundedSeek
        self.operationGate = operationGate
    }

    /// Convenience initializer preserving injectable segment-loader and seek seams.
    init(
        readinessTimeout: Duration = PlaybackController.defaultReadinessTimeout,
        deadlines: PlaybackSeekDeadlines? = nil,
        loadVideoSegments: @escaping SegmentLoader,
        makePlayer: @escaping PlayerFactory = { url in
            AVPlayer(playerItem: AVPlayerItem(asset: AVURLAsset(url: url)))
        },
        awaitReadiness: @escaping ReadinessWaiter = { player, timeout in
            guard let item = player.currentItem else { return .failed }
            return await PlaybackController.awaitReadiness(item, timeout: timeout)
        },
        performSeek: @escaping ZeroToleranceSeeker = { player, target in
            await PlaybackController.performBoundedSeek(
                player: player, to: target, timeout: PlaybackController.defaultSeekTimeout
            ) == .completed
        },
        cancelPreparation: (@Sendable () -> Void)? = nil,
        cancelSeek: (@MainActor (AVPlayer) -> Void)? = nil,
        operationGate: PlaybackOperationGate = PlaybackOperationGate()
    ) {
        let resolvedDeadlines = deadlines ?? PlaybackSeekDeadlines(
            preparation: PlaybackController.defaultPreparationTimeout,
            readiness: readinessTimeout,
            seek: PlaybackController.defaultSeekTimeout
        )
        self.init(
            deadlines: resolvedDeadlines,
            prepareAsset: { url, timeout in
                await PlaybackController.runBoundedPreparation(
                    url: url,
                    timeout: timeout,
                    gate: operationGate,
                    onAbort: cancelPreparation,
                    load: {
                        guard let segments = try await loadVideoSegments(url) else {
                            return .missingVideoTrack
                        }
                        return .prepared(.synthetic(url: url, segments: segments))
                    }
                )
            },
            makePlayerForContext: { context in
                makePlayer(context.url)
            },
            awaitReadiness: awaitReadiness,
            performBoundedSeek: { player, target, timeout in
                await PlaybackController.runBoundedSeekClosure(
                    player: player,
                    target: target,
                    timeout: timeout,
                    gate: operationGate,
                    onAbort: {
                        cancelSeek?(player)
                        player.currentItem?.cancelPendingSeeks()
                    },
                    perform: performSeek
                )
            },
            operationGate: operationGate
        )
    }

    func seek(url: URL, mode: PlaybackSeekValidationMode) async -> PlaybackSeekOutcome {
        await PlaybackController.coordinateSeek(url: url, mode: mode, coordinator: self)
    }
}

enum PlaybackPreparationOutcome {
    case prepared(PlaybackPreparedAssetContext)
    case missingVideoTrack
    case ambiguousVideoTrack(count: Int)
    case segmentLoadFailed
    case timedOut
    case cancelled
}

private final class UncheckedBox<Value>: @unchecked Sendable {
    let value: Value
    init(_ value: Value) { self.value = value }
}

private final class OneShotBox<Value: Sendable>: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    private var continuation: CheckedContinuation<Value, Never>?
    private var timeoutTask: Task<Void, Never>?
    private var cleanupAction: (@Sendable () -> Void)?
    private var abortAction: (@Sendable () -> Void)?

    func attach(
        continuation: CheckedContinuation<Value, Never>,
        onAbort: (@Sendable () -> Void)? = nil
    ) -> Bool {
        lock.lock()
        if finished {
            lock.unlock()
            return false
        }
        self.continuation = continuation
        self.abortAction = onAbort
        lock.unlock()
        return true
    }

    func registerCleanup(_ cleanup: @escaping @Sendable () -> Void) {
        lock.lock()
        if finished {
            lock.unlock()
            cleanup()
            return
        }
        self.cleanupAction = cleanup
        lock.unlock()
    }

    func registerTimeout(_ task: Task<Void, Never>) {
        lock.lock()
        if finished {
            lock.unlock()
            task.cancel()
            return
        }
        self.timeoutTask = task
        lock.unlock()
    }

    @discardableResult
    func finish(returning value: Value, aborted: Bool = false) -> Bool {
        lock.lock()
        guard !finished else {
            lock.unlock()
            return false
        }
        finished = true
        let cont = continuation; continuation = nil
        let timer = timeoutTask; timeoutTask = nil
        let cleanup = cleanupAction; cleanupAction = nil
        let abort = aborted ? abortAction : nil
        abortAction = nil
        lock.unlock()

        timer?.cancel()
        cleanup?()
        abort?()
        cont?.resume(returning: value)
        return true
    }
}

private final class AbandonmentFlag: @unchecked Sendable {
    private let lock = NSLock()
    private var workFinished = false
    private var abandoned = false

    func markAbandonedIfRunning() -> Bool {
        lock.lock()
        defer { lock.unlock() }
        guard !workFinished, !abandoned else { return false }
        abandoned = true
        return true
    }

    func markWorkFinished() -> Bool {
        lock.lock()
        defer { lock.unlock() }
        workFinished = true
        return abandoned
    }
}

@MainActor
final class PlaybackController {
    nonisolated static let defaultPreparationTimeout: Duration = .seconds(10)
    nonisolated static let defaultReadinessTimeout: Duration = .seconds(10)
    nonisolated static let defaultSeekTimeout: Duration = .seconds(10)

    typealias ReadinessStatusProvider = @MainActor () -> AVPlayerItem.Status
    typealias ReadinessObserverRegistrar = @MainActor (@escaping @Sendable (AVPlayerItem.Status) -> Void) -> @Sendable () -> Void

    private(set) var playbackToken: UInt64 = 0
    private(set) var currentOwner: PlaybackPresentationOwner?

    @discardableResult
    func beginPlayback(owner: PlaybackPresentationOwner) -> UInt64 {
        playbackToken &+= 1
        currentOwner = owner
        return playbackToken
    }

    func invalidate() {
        playbackToken &+= 1
        currentOwner = nil
    }

    func isCurrent(token: UInt64, owner: PlaybackPresentationOwner) -> Bool {
        playbackToken == token && currentOwner == owner
    }

    /// Disposes an abandoned or failed `AVPlayer` under the existing ownership contract:
    /// pauses playback, requests best-effort cancellation of pending seeks on its item,
    /// and detaches the `AVPlayerItem` so AVFoundation releases active decoding/buffering.
    static func disposePlayer(_ player: AVPlayer) {
        player.pause()
        player.currentItem?.cancelPendingSeeks()
        player.replaceCurrentItem(with: nil)
    }

    nonisolated static func isBindingEligible(_ bindingEligible: Bool?) -> Bool {
        bindingEligible == true
    }

    /// Maps a source-native offset into a player target time across one or more
    /// eligible `AVAssetTrackSegment` mappings.
    ///
    /// Fails closed on empty lists, empty segments, invalid/non-positive ranges,
    /// unsupported gaps, ambiguous overlaps, duration-warped mappings, or
    /// unmapped source times. Never infers frame positions from nominal FPS.
    nonisolated static func mapSourceOffsetToTarget(_ offset: CMTime, segments: [PlaybackSegmentMapping]) -> CMTime? {
        guard isValidNonNegativeTime(offset), !segments.isEmpty else { return nil }
        guard segments.allSatisfy(isValidNonEmptySegment) else { return nil }

        let ordered = segments.sorted { CMTimeCompare($0.source.start, $1.source.start) < 0 }
        guard areContiguous(ordered.map(\.source)) else { return nil }

        var matchedTarget: CMTime?
        for segment in ordered where CMTimeRangeContainsTime(segment.source, time: offset) {
            if matchedTarget != nil { return nil }
            let candidate = CMTimeAdd(segment.target.start, CMTimeSubtract(offset, segment.source.start))
            guard candidate.isValid, candidate.isNumeric,
                  CMTimeRangeContainsTime(segment.target, time: candidate) else {
                return nil
            }
            matchedTarget = candidate
        }
        return matchedTarget
    }

    nonisolated static func mapSourceOffsetToTarget(_ offset: CMTime, trackSegments: [AVAssetTrackSegment]) -> CMTime? {
        mapSourceOffsetToTarget(offset, segments: trackSegments.map(PlaybackSegmentMapping.init(segment:)))
    }

    /// Resolves an FFmpeg stream-presentation timestamp against the AVFoundation
    /// track presentation timeline. `AVAssetTrackSegment.timeMapping.source` is
    /// a media-source coordinate and may begin after the FFmpeg stream origin
    /// (for example, because an MP4 edit list omits encoder priming samples).
    /// The FFmpeg presentation timestamp therefore must be checked in the
    /// segment target domain; it must never be shifted by a guessed source start.
    /// Unsupported discontinuities, overlaps, empty mappings, and duration
    /// changes fail closed.
    nonisolated static func mapPresentationTimeToTarget(
        _ presentationTime: CMTime, segments: [PlaybackSegmentMapping]
    ) -> CMTime? {
        guard isValidNonNegativeTime(presentationTime), !segments.isEmpty else { return nil }
        guard segments.allSatisfy(isValidPresentationSegment) else { return nil }

        let ordered = segments.sorted { CMTimeCompare($0.target.start, $1.target.start) < 0 }
        guard areContiguous(ordered.map(\.target)) else { return nil }

        let matches = ordered.filter {
            !$0.isEmpty && CMTimeRangeContainsTime($0.target, time: presentationTime)
        }
        guard matches.count == 1 else { return nil }
        return presentationTime
    }

    nonisolated static func mapPresentationTimeToTarget(
        _ presentationTime: CMTime, trackSegments: [AVAssetTrackSegment]
    ) -> CMTime? {
        mapPresentationTimeToTarget(presentationTime, segments: trackSegments.map(PlaybackSegmentMapping.init(segment:)))
    }

    /// Resolves the explicit 502-C validation mode for a Discover playback reply.
    ///
    /// Uses strict `.presentationTime` when both `source_pts` and `stream_start_pts`
    /// are provided and match `relative_pts`. Falls back to `.rc02SourceOffset` only
    /// when both `source_pts` and `stream_start_pts` are omitted by a legacy RC02
    /// bridge. Partial, overflowing, or inconsistent payloads fail closed (`nil`).
    nonisolated static func discoverValidationMode(
        sourcePTS: Int64?,
        streamStartPTS: Int64?,
        relativePTS: Int64?,
        timebaseNumerator: Int64?,
        timebaseDenominator: Int64?
    ) -> PlaybackSeekValidationMode? {
        guard let relPTS = relativePTS, relPTS >= 0,
              let num64 = timebaseNumerator, let den64 = timebaseDenominator,
              let relInt = Int(exactly: relPTS),
              let num = Int(exactly: num64),
              let den = Int(exactly: den64),
              let offset = sourcePTSAsCMTime(
                  pts: relInt, timebaseNumerator: num, timebaseDenominator: den
              ) else {
            return nil
        }

        switch (sourcePTS, streamStartPTS) {
        case let (srcPTS?, startPTS?):
            let (computedRelative, overflow) = srcPTS.subtractingReportingOverflow(startPTS)
            guard !overflow, computedRelative == relPTS,
                  let srcInt = Int(exactly: srcPTS),
                  let presentationTime = sourcePTSAsCMTime(
                      pts: srcInt, timebaseNumerator: num, timebaseDenominator: den
                  ) else {
                return nil
            }
            return .presentationTime(presentationTime)
        case (nil, nil):
            return .rc02SourceOffset(offset)
        case (.some, nil), (nil, .some):
            return nil
        }
    }

    /// Loads video tracks and segments for `url`, failing closed when no video track
    /// exists or when multiple video tracks make stream-to-track correspondence
    /// ambiguous under the current wire contract. Reuses the same `AVURLAsset` in
    /// the returned `PlaybackPreparedAssetContext` and invokes `asset.cancelLoading()`
    /// on timeout or cancellation.
    static func prepareValidatedAssetContext(
        for url: URL,
        timeout: Duration = defaultPreparationTimeout,
        gate: PlaybackOperationGate? = nil
    ) async -> PlaybackPreparationOutcome {
        let assetBox = UncheckedBox(AVURLAsset(url: url))
        return await runBoundedPreparation(
            url: url,
            timeout: timeout,
            gate: gate,
            onAbort: { assetBox.value.cancelLoading() },
            load: {
                try await loadValidatedContext(for: url, assetBox: assetBox).value
            }
        )
    }

    nonisolated private static func loadValidatedContext(
        for url: URL,
        assetBox: UncheckedBox<AVURLAsset>
    ) async throws -> UncheckedBox<PlaybackPreparationOutcome> {
        let asset = assetBox.value
        let videoTracks = try await asset.loadTracks(withMediaType: .video)
        guard !videoTracks.isEmpty else { return UncheckedBox(.missingVideoTrack) }
        guard videoTracks.count == 1, let track = videoTracks.first else {
            return UncheckedBox(.ambiguousVideoTrack(count: videoTracks.count))
        }
        let segments = try await track.load(.segments)
        let context = PlaybackPreparedAssetContext(
            url: url,
            asset: asset,
            validatedTrackID: track.trackID,
            videoTrackCount: 1,
            segments: segments.map(PlaybackSegmentMapping.init(segment:))
        )
        return UncheckedBox(.prepared(context))
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within a bounded `timeout`,
    /// distinguishing `.ready`, `.failed`, `.timedOut`, and `.cancelled`.
    ///
    /// Registers the KVO observer outside the lock to avoid synchronous callback
    /// reentrancy, then rechecks `item.status` after registration to close the
    /// status-check / KVO-registration race window. Guarantees exactly-once
    /// completion and observer/timer cleanup.
    static func awaitReadiness(
        _ item: AVPlayerItem,
        timeout: Duration = defaultReadinessTimeout
    ) async -> PlaybackReadinessResult {
        await awaitReadiness(
            currentStatus: { item.status },
            observeStatus: { onStatus in
                let observation = item.observe(\.status, options: [.new]) { observed, _ in
                    onStatus(observed.status)
                }
                let obsBox = UncheckedBox(observation)
                return { obsBox.value.invalidate() }
            },
            timeout: timeout
        )
    }

    static func awaitReadiness(
        currentStatus: ReadinessStatusProvider,
        observeStatus: ReadinessObserverRegistrar,
        timeout: Duration = defaultReadinessTimeout
    ) async -> PlaybackReadinessResult {
        if Task.isCancelled { return .cancelled }
        if let immediate = immediateReadinessResult(for: currentStatus()) { return immediate }
        if timeout <= .zero { return .timedOut }

        let box = OneShotBox<PlaybackReadinessResult>()
        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                startReadinessWait(
                    box: box,
                    currentStatus: currentStatus,
                    observeStatus: observeStatus,
                    timeout: timeout,
                    continuation: continuation
                )
            }
        } onCancel: {
            box.finish(returning: .cancelled)
        }
    }

    private static func startReadinessWait(
        box: OneShotBox<PlaybackReadinessResult>,
        currentStatus: ReadinessStatusProvider,
        observeStatus: ReadinessObserverRegistrar,
        timeout: Duration,
        continuation: CheckedContinuation<PlaybackReadinessResult, Never>
    ) {
        guard box.attach(continuation: continuation) else {
            continuation.resume(returning: .cancelled)
            return
        }
        let invalidate = observeStatus { status in
            if let settled = immediateReadinessResult(for: status) {
                box.finish(returning: settled)
            }
        }
        box.registerCleanup(invalidate)
        if let settled = immediateReadinessResult(for: currentStatus()) {
            box.finish(returning: settled)
            return
        }
        box.registerTimeout(makeTimeoutTask(duration: timeout) {
            box.finish(returning: .timedOut)
        })
    }

    static func awaitReadyToPlay(
        _ item: AVPlayerItem,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        await awaitReadiness(item, timeout: timeout) == .ready
    }

    /// Executes a zero-tolerance `AVPlayer.seek` bounded by `timeout`.
    ///
    /// On timeout or `Task` cancellation, requests best-effort `cancelPendingSeeks()`
    /// on the current item, completes the caller exactly once, and suppresses any
    /// late AVFoundation completion callback.
    static func performBoundedSeek(
        player: AVPlayer,
        to target: CMTime,
        timeout: Duration = defaultSeekTimeout
    ) async -> PlaybackSeekStageResult {
        if Task.isCancelled { return .cancelled }
        if timeout <= .zero { return .timedOut }

        let box = OneShotBox<PlaybackSeekStageResult>()
        let playerBox = UncheckedBox(player)
        let cancelPending: @Sendable () -> Void = {
            Task { @MainActor in
                playerBox.value.currentItem?.cancelPendingSeeks()
            }
        }

        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard box.attach(continuation: continuation, onAbort: cancelPending) else {
                    cancelPending()
                    continuation.resume(returning: .cancelled)
                    return
                }
                player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero) { finished in
                    box.finish(returning: finished ? .completed : .failed)
                }
                box.registerTimeout(makeTimeoutTask(duration: timeout) {
                    box.finish(returning: .timedOut, aborted: true)
                })
            }
        } onCancel: {
            box.finish(returning: .cancelled, aborted: true)
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within `timeout`, then performs
    /// a bounded zero-tolerance seek.
    static func seekWhenReady(
        player: AVPlayer,
        to target: CMTime,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        guard !Task.isCancelled,
              let item = player.currentItem,
              await awaitReadyToPlay(item, timeout: timeout),
              !Task.isCancelled else {
            return false
        }
        return await performBoundedSeek(player: player, to: target, timeout: timeout) == .completed
    }

    /// Shared 502-C seek coordinator for all native original-source playback surfaces
    /// (Discover, Collections, and video-hit playback).
    static func coordinateSeek(
        url: URL,
        mode: PlaybackSeekValidationMode,
        coordinator: PlaybackSeekCoordinator? = nil
    ) async -> PlaybackSeekOutcome {
        let resolved = coordinator ?? .live
        if Task.isCancelled { return .cancelled }
        guard resolved.operationGate.canAcceptOperation else {
            return .abandonedWorkLimitReached
        }

        let preparation = await resolved.prepareAsset(url, resolved.deadlines.preparation)
        if Task.isCancelled { return .cancelled }

        let context: PlaybackPreparedAssetContext
        switch preparation {
        case .prepared(let prepared):
            context = prepared
        default:
            return mapPreparationFailure(preparation)
        }

        guard let target = resolveTargetTime(mode: mode, segments: context.segments) else {
            return .editListRejected(reason: .unmappedOrUnsupportedEditList)
        }
        if Task.isCancelled { return .cancelled }

        return await prepareAndSeekPlayer(
            context: context,
            target: target,
            coordinator: resolved
        )
    }

    // MARK: - Bounded Stage Helpers

    static func runBoundedPreparation(
        url: URL,
        timeout: Duration,
        gate: PlaybackOperationGate?,
        onAbort: (@Sendable () -> Void)?,
        load: @escaping @MainActor () async throws -> PlaybackPreparationOutcome
    ) async -> PlaybackPreparationOutcome {
        if Task.isCancelled { return .cancelled }
        if timeout <= .zero { return .timedOut }

        let box = OneShotBox<UncheckedBox<PlaybackPreparationOutcome>>()
        let abandonment = AbandonmentFlag()
        let gateBox = gate.map(UncheckedBox.init)
        let workTaskHolder = OneShotTaskHolder()

        let abortWork: @Sendable () -> Void = {
            workTaskHolder.cancel()
            onAbort?()
            if abandonment.markAbandonedIfRunning(), let gateBox {
                Task { @MainActor in gateBox.value.recordAbandonedStart() }
            }
        }

        let boxed = await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard box.attach(continuation: continuation, onAbort: abortWork) else {
                    abortWork()
                    continuation.resume(returning: UncheckedBox(.cancelled))
                    return
                }
                let task = Task { @MainActor in
                    defer {
                        if abandonment.markWorkFinished(), let gateBox {
                            gateBox.value.recordAbandonedFinish()
                        }
                    }
                    let outcome: PlaybackPreparationOutcome
                    do {
                        outcome = try await load()
                    } catch is CancellationError {
                        outcome = .cancelled
                    } catch {
                        outcome = Task.isCancelled ? .cancelled : .segmentLoadFailed
                    }
                    box.finish(returning: UncheckedBox(outcome))
                }
                workTaskHolder.store(task)
                box.registerTimeout(makeTimeoutTask(duration: timeout) {
                    box.finish(returning: UncheckedBox(.timedOut), aborted: true)
                })
            }
        } onCancel: {
            box.finish(returning: UncheckedBox(.cancelled), aborted: true)
        }
        return boxed.value
    }

    static func runBoundedSeekClosure(
        player: AVPlayer,
        target: CMTime,
        timeout: Duration,
        gate: PlaybackOperationGate?,
        onAbort: (@MainActor () -> Void)?,
        perform: @escaping @MainActor (AVPlayer, CMTime) async -> Bool
    ) async -> PlaybackSeekStageResult {
        if Task.isCancelled { return .cancelled }
        if timeout <= .zero { return .timedOut }

        let box = OneShotBox<PlaybackSeekStageResult>()
        let abandonment = AbandonmentFlag()
        let gateBox = gate.map(UncheckedBox.init)
        let abortBox = onAbort.map(UncheckedBox.init)
        let workTaskHolder = OneShotTaskHolder()

        let abortWork: @Sendable () -> Void = {
            workTaskHolder.cancel()
            if let abortBox {
                Task { @MainActor in abortBox.value() }
            }
            if abandonment.markAbandonedIfRunning(), let gateBox {
                Task { @MainActor in gateBox.value.recordAbandonedStart() }
            }
        }

        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard box.attach(continuation: continuation, onAbort: abortWork) else {
                    abortWork()
                    continuation.resume(returning: .cancelled)
                    return
                }
                let task = Task { @MainActor in
                    defer {
                        if abandonment.markWorkFinished(), let gateBox {
                            gateBox.value.recordAbandonedFinish()
                        }
                    }
                    let sought = await perform(player, target)
                    let result: PlaybackSeekStageResult = Task.isCancelled ? .cancelled : (sought ? .completed : .failed)
                    box.finish(returning: result)
                }
                workTaskHolder.store(task)
                box.registerTimeout(makeTimeoutTask(duration: timeout) {
                    box.finish(returning: .timedOut, aborted: true)
                })
            }
        } onCancel: {
            box.finish(returning: .cancelled, aborted: true)
        }
    }

    // MARK: - Private Helpers

    private static func prepareAndSeekPlayer(
        context: PlaybackPreparedAssetContext,
        target: CMTime,
        coordinator: PlaybackSeekCoordinator
    ) async -> PlaybackSeekOutcome {
        let player = coordinator.makePlayer(context)
        if let expectedAsset = context.asset,
           player.currentItem?.asset !== expectedAsset {
            disposePlayer(player)
            return .editListRejected(reason: .assetPlayerMismatch)
        }

        let readiness = await coordinator.awaitReadiness(player, coordinator.deadlines.readiness)
        if let failure = mapReadinessFailure(readiness) {
            disposePlayer(player)
            return failure
        }
        if Task.isCancelled {
            disposePlayer(player)
            return .cancelled
        }

        let seekResult = await coordinator.performBoundedSeek(player, target, coordinator.deadlines.seek)
        return finalizeSeekOutcome(player: player, target: target, seekResult: seekResult)
    }

    private static func finalizeSeekOutcome(
        player: AVPlayer,
        target: CMTime,
        seekResult: PlaybackSeekStageResult
    ) -> PlaybackSeekOutcome {
        if Task.isCancelled {
            disposePlayer(player)
            return .cancelled
        }
        switch seekResult {
        case .completed:
            return .completed(player: player, targetTime: target)
        case .failed:
            disposePlayer(player)
            return .seekFailed
        case .timedOut:
            disposePlayer(player)
            return .seekTimedOut
        case .cancelled:
            disposePlayer(player)
            return .cancelled
        }
    }

    nonisolated private static func resolveTargetTime(
        mode: PlaybackSeekValidationMode,
        segments: [PlaybackSegmentMapping]
    ) -> CMTime? {
        switch mode {
        case .presentationTime(let presentationTime):
            return mapPresentationTimeToTarget(presentationTime, segments: segments)
        case .rc02SourceOffset(let offset):
            return mapSourceOffsetToTarget(offset, segments: segments)
        }
    }

    nonisolated private static func mapPreparationFailure(_ outcome: PlaybackPreparationOutcome) -> PlaybackSeekOutcome {
        switch outcome {
        case .prepared:
            return .cancelled
        case .missingVideoTrack:
            return .editListRejected(reason: .missingVideoTrack)
        case .ambiguousVideoTrack(let count):
            return .editListRejected(reason: .ambiguousVideoTrack(count: count))
        case .segmentLoadFailed:
            return .editListRejected(reason: .segmentLoadFailed)
        case .timedOut:
            return .editListRejected(reason: .preparationTimedOut)
        case .cancelled:
            return .cancelled
        }
    }

    nonisolated private static func mapReadinessFailure(_ readiness: PlaybackReadinessResult) -> PlaybackSeekOutcome? {
        switch readiness {
        case .ready:
            return nil
        case .timedOut:
            return .readinessFailed(timedOut: true)
        case .failed:
            return .readinessFailed(timedOut: false)
        case .cancelled:
            return .cancelled
        }
    }

    nonisolated private static func immediateReadinessResult(for status: AVPlayerItem.Status) -> PlaybackReadinessResult? {
        switch status {
        case .readyToPlay:
            return .ready
        case .failed:
            return .failed
        default:
            return nil
        }
    }

    nonisolated private static func makeTimeoutTask(
        duration: Duration,
        onTimeout: @escaping @Sendable () -> Void
    ) -> Task<Void, Never> {
        Task {
            do {
                try await Task.sleep(for: duration)
                onTimeout()
            } catch {}
        }
    }

    nonisolated private static func isValidNonNegativeTime(_ time: CMTime) -> Bool {
        time.isValid && time.isNumeric && !time.isIndefinite && CMTimeCompare(time, .zero) >= 0
    }

    nonisolated private static func isValidPositiveRange(_ range: CMTimeRange) -> Bool {
        range.isValid && !range.isEmpty && !range.isIndefinite && CMTimeCompare(range.duration, .zero) > 0
    }

    nonisolated private static func isValidNonEmptySegment(_ segment: PlaybackSegmentMapping) -> Bool {
        !segment.isEmpty
            && isValidPositiveRange(segment.source)
            && isValidPositiveRange(segment.target)
            && CMTimeCompare(segment.source.duration, segment.target.duration) == 0
    }

    nonisolated private static func isValidPresentationSegment(_ segment: PlaybackSegmentMapping) -> Bool {
        guard isValidPositiveRange(segment.target) else { return false }
        if segment.isEmpty { return true }
        return isValidPositiveRange(segment.source)
            && CMTimeCompare(segment.source.duration, segment.target.duration) == 0
    }

    nonisolated private static func areContiguous(_ ranges: [CMTimeRange]) -> Bool {
        for index in 1..<ranges.count {
            if CMTimeCompare(CMTimeRangeGetEnd(ranges[index - 1]), ranges[index].start) != 0 {
                return false
            }
        }
        return true
    }
}

private final class OneShotTaskHolder: @unchecked Sendable {
    private let lock = NSLock()
    private var task: Task<Void, Never>?
    private var cancelled = false

    func store(_ task: Task<Void, Never>) {
        lock.lock()
        if cancelled {
            lock.unlock()
            task.cancel()
            return
        }
        self.task = task
        lock.unlock()
    }

    func cancel() {
        lock.lock()
        cancelled = true
        let current = task
        task = nil
        lock.unlock()
        current?.cancel()
    }
}
