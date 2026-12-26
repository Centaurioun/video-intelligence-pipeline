import AVFoundation
import Foundation

enum PlaybackMappingRefusalReason: Error, Equatable, Hashable, Sendable {
    case invalidTimestamp
    case emptySegments
    case invalidSegmentRange
    case durationMismatch
    case timelineGapOrOverlap
    case unmappedOrEmptyTarget
}

enum PlaybackSeekFailureReason: Error, Equatable, Hashable, Sendable {
    case cancelled
    case missingPlayerItem
    case itemFailed
    case seekRejected
}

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
    case abandonedWorkLimitReached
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

/// Thread-safe, atomic capacity gate for bounded framework operations (asset preparation
/// and zero-tolerance seeks).
///
/// Capacity is reserved synchronously *before* asynchronous framework work starts.
/// On timeout or cancellation, the permit is marked abandoned synchronously *before*
/// returning to the caller, so delayed bookkeeping cannot admit replacement operations
/// beyond `maxOutstandingOperations`. Capacity is released *exactly once* when the
/// underlying operation actually settles.
///
/// AVFoundation limitation: `AVAsset.cancelLoading()` and `AVPlayerItem.cancelPendingSeeks()`
/// are best-effort; caller timeout/cancellation bounds caller completion, not underlying
/// CoreMedia/MediaToolbox termination. If AVFoundation work cannot be confirmed terminated,
/// its permit is conservatively retained, bounding leaked work at the cost of reduced
/// availability (failing closed with `.abandonedWorkLimitReached` once capacity is full).
final class PlaybackOperationGate: @unchecked Sendable {
    static let defaultMaxOutstandingOperations = 4

    let maxOutstandingOperations: Int
    private let lock = NSLock()
    private var _outstandingCount: Int = 0
    private var _abandonedCount: Int = 0

    init(maxOutstandingOperations: Int = defaultMaxOutstandingOperations) {
        self.maxOutstandingOperations = max(1, maxOutstandingOperations)
    }

    var outstandingCount: Int {
        lock.lock()
        defer { lock.unlock() }
        return _outstandingCount
    }

    var abandonedCount: Int {
        lock.lock()
        defer { lock.unlock() }
        return _abandonedCount
    }

    var canAcceptOperation: Bool {
        lock.lock()
        defer { lock.unlock() }
        return _outstandingCount < maxOutstandingOperations
    }

    /// Atomically reserves one operation slot before starting asynchronous work.
    /// Returns `nil` if the gate is already at capacity.
    func tryReserve() -> PlaybackOperationPermit? {
        lock.lock()
        defer { lock.unlock() }
        guard _outstandingCount < maxOutstandingOperations else { return nil }
        _outstandingCount += 1
        return PlaybackOperationPermit(gate: self)
    }

    fileprivate func recordAbandoned() {
        lock.lock()
        _abandonedCount += 1
        lock.unlock()
    }

    fileprivate func recordReleased(wasAbandoned: Bool) {
        lock.lock()
        _outstandingCount = max(0, _outstandingCount - 1)
        if wasAbandoned {
            _abandonedCount = max(0, _abandonedCount - 1)
        }
        lock.unlock()
    }
}

/// One-shot reservation token issued by `PlaybackOperationGate.tryReserve()`.
final class PlaybackOperationPermit: @unchecked Sendable {
    private let gate: PlaybackOperationGate
    private let lock = NSLock()
    private var abandoned = false
    private var released = false

    fileprivate init(gate: PlaybackOperationGate) {
        self.gate = gate
    }

    /// Synchronously accounts for an abandoned in-flight operation before returning
    /// timeout or cancellation to the caller.
    func markAbandoned() {
        lock.lock()
        guard !released, !abandoned else {
            lock.unlock()
            return
        }
        abandoned = true
        lock.unlock()
        gate.recordAbandoned()
    }

    /// Releases the reserved slot exactly once when the underlying operation settles.
    func release() {
        lock.lock()
        guard !released else {
            lock.unlock()
            return
        }
        released = true
        let wasAbandoned = abandoned
        lock.unlock()
        gate.recordReleased(wasAbandoned: wasAbandoned)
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

    static func defaultMakePlayer(for context: PlaybackPreparedAssetContext) -> AVPlayer {
        let item = context.asset.map(AVPlayerItem.init(asset:))
            ?? AVPlayerItem(asset: AVURLAsset(url: context.url))
        return AVPlayer(playerItem: item)
    }

    static func defaultAwaitReadiness(player: AVPlayer, timeout: Duration) async -> PlaybackReadinessResult {
        guard let item = player.currentItem else { return .failed }
        return await PlaybackController.awaitReadiness(item, timeout: timeout)
    }

    init(
        deadlines: PlaybackSeekDeadlines = .default,
        prepareAsset: AssetPreparer? = nil,
        makePlayerForContext: @escaping ContextPlayerFactory = PlaybackSeekCoordinator.defaultMakePlayer,
        awaitReadiness: @escaping ReadinessWaiter = PlaybackSeekCoordinator.defaultAwaitReadiness,
        performBoundedSeek: BoundedSeeker? = nil,
        operationGate: PlaybackOperationGate = PlaybackOperationGate()
    ) {
        self.deadlines = deadlines
        self.prepareAsset = prepareAsset ?? { url, timeout in
            await PlaybackController.prepareValidatedAssetContext(
                for: url,
                timeout: timeout,
                gate: operationGate
            )
        }
        self.makePlayer = makePlayerForContext
        self.awaitReadiness = awaitReadiness
        self.performBoundedSeek = performBoundedSeek ?? { player, target, timeout in
            await PlaybackController.performBoundedSeek(
                player: player,
                to: target,
                timeout: timeout,
                gate: operationGate
            )
        }
        self.operationGate = operationGate
    }

    /// Convenience initializer injecting at the framework-operation boundary while sharing
    /// the exact same gated admission, bounded deadline, and abandonment lifecycle.
    init(
        readinessTimeout: Duration = PlaybackController.defaultReadinessTimeout,
        deadlines: PlaybackSeekDeadlines? = nil,
        loadVideoSegments: @escaping SegmentLoader,
        makePlayer: @escaping PlayerFactory = { url in
            AVPlayer(playerItem: AVPlayerItem(asset: AVURLAsset(url: url)))
        },
        awaitReadiness: @escaping ReadinessWaiter = PlaybackSeekCoordinator.defaultAwaitReadiness,
        performSeek: ZeroToleranceSeeker? = nil,
        cancelPreparation: (@Sendable () -> Void)? = nil,
        cancelSeek: (@MainActor (AVPlayer) -> Void)? = nil,
        operationGate: PlaybackOperationGate = PlaybackOperationGate()
    ) {
        let resolvedDeadlines = deadlines ?? PlaybackSeekDeadlines(
            preparation: PlaybackController.defaultPreparationTimeout,
            readiness: readinessTimeout,
            seek: PlaybackController.defaultSeekTimeout
        )
        let boundedSeeker: BoundedSeeker? = performSeek.map { injectedSeek in
            { player, target, timeout in
                await PlaybackController.runBoundedSeekClosure(
                    player: player,
                    target: target,
                    timeout: timeout,
                    gate: operationGate,
                    onAbort: {
                        cancelSeek?(player)
                        player.currentItem?.cancelPendingSeeks()
                    },
                    perform: injectedSeek
                )
            }
        }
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
            performBoundedSeek: boundedSeeker,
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
    case abandonedWorkLimitReached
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
    /// eligible `AVAssetTrackSegment` mappings, returning a typed refusal reason
    /// when a fail-closed check rejects the mapping.
    ///
    /// Fails closed on empty lists, empty segments, invalid/non-positive ranges,
    /// unsupported gaps, ambiguous overlaps, duration-warped mappings, or
    /// unmapped source times. Never infers frame positions from nominal FPS.
    nonisolated static func mapSourceOffsetToTargetResult(
        _ offset: CMTime, segments: [PlaybackSegmentMapping]
    ) -> Result<CMTime, PlaybackMappingRefusalReason> {
        guard isValidNonNegativeTime(offset) else { return .failure(.invalidTimestamp) }
        guard !segments.isEmpty else { return .failure(.emptySegments) }
        for segment in segments {
            if let reason = validateNonEmptySegment(segment) {
                return .failure(reason)
            }
        }

        let ordered = segments.sorted { CMTimeCompare($0.source.start, $1.source.start) < 0 }
        guard areContiguous(ordered.map(\.source)) else {
            return .failure(.timelineGapOrOverlap)
        }

        var matchedTarget: CMTime?
        for segment in ordered where CMTimeRangeContainsTime(segment.source, time: offset) {
            if matchedTarget != nil { return .failure(.timelineGapOrOverlap) }
            let candidate = CMTimeAdd(segment.target.start, CMTimeSubtract(offset, segment.source.start))
            guard candidate.isValid, candidate.isNumeric,
                  CMTimeRangeContainsTime(segment.target, time: candidate) else {
                return .failure(.unmappedOrEmptyTarget)
            }
            matchedTarget = candidate
        }
        guard let matchedTarget else {
            return .failure(.unmappedOrEmptyTarget)
        }
        return .success(matchedTarget)
    }

    nonisolated static func mapSourceOffsetToTargetResult(
        _ offset: CMTime, trackSegments: [AVAssetTrackSegment]
    ) -> Result<CMTime, PlaybackMappingRefusalReason> {
        mapSourceOffsetToTargetResult(offset, segments: trackSegments.map(PlaybackSegmentMapping.init(segment:)))
    }

    nonisolated static func mapSourceOffsetToTarget(_ offset: CMTime, segments: [PlaybackSegmentMapping]) -> CMTime? {
        try? mapSourceOffsetToTargetResult(offset, segments: segments).get()
    }

    nonisolated static func mapSourceOffsetToTarget(_ offset: CMTime, trackSegments: [AVAssetTrackSegment]) -> CMTime? {
        try? mapSourceOffsetToTargetResult(offset, trackSegments: trackSegments).get()
    }

    /// Resolves an FFmpeg stream-presentation timestamp against the AVFoundation
    /// track presentation timeline, returning a typed refusal reason when a
    /// fail-closed check rejects the mapping.
    /// `AVAssetTrackSegment.timeMapping.source` is a media-source coordinate and
    /// may begin after the FFmpeg stream origin (for example, because an MP4 edit
    /// list omits encoder priming samples). The FFmpeg presentation timestamp
    /// therefore must be checked in the segment target domain; it must never be
    /// shifted by a guessed source start. Unsupported discontinuities, overlaps,
    /// empty mappings, and duration changes fail closed.
    nonisolated static func mapPresentationTimeToTargetResult(
        _ presentationTime: CMTime, segments: [PlaybackSegmentMapping]
    ) -> Result<CMTime, PlaybackMappingRefusalReason> {
        guard isValidNonNegativeTime(presentationTime) else { return .failure(.invalidTimestamp) }
        guard !segments.isEmpty else { return .failure(.emptySegments) }
        for segment in segments {
            if let reason = validatePresentationSegment(segment) {
                return .failure(reason)
            }
        }

        let ordered = segments.sorted { CMTimeCompare($0.target.start, $1.target.start) < 0 }
        guard areContiguous(ordered.map(\.target)) else {
            return .failure(.timelineGapOrOverlap)
        }

        let matches = ordered.filter {
            !$0.isEmpty && CMTimeRangeContainsTime($0.target, time: presentationTime)
        }
        if matches.count > 1 {
            return .failure(.timelineGapOrOverlap)
        }
        guard matches.count == 1 else {
            return .failure(.unmappedOrEmptyTarget)
        }
        return .success(presentationTime)
    }

    nonisolated static func mapPresentationTimeToTargetResult(
        _ presentationTime: CMTime, trackSegments: [AVAssetTrackSegment]
    ) -> Result<CMTime, PlaybackMappingRefusalReason> {
        mapPresentationTimeToTargetResult(presentationTime, segments: trackSegments.map(PlaybackSegmentMapping.init(segment:)))
    }

    nonisolated static func mapPresentationTimeToTarget(
        _ presentationTime: CMTime, segments: [PlaybackSegmentMapping]
    ) -> CMTime? {
        try? mapPresentationTimeToTargetResult(presentationTime, segments: segments).get()
    }

    nonisolated static func mapPresentationTimeToTarget(
        _ presentationTime: CMTime, trackSegments: [AVAssetTrackSegment]
    ) -> CMTime? {
        try? mapPresentationTimeToTargetResult(presentationTime, trackSegments: trackSegments).get()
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
    /// ambiguous under the current wire contract.
    ///
    /// Single-track limitation: verifying `videoTracks.count == 1` prevents guessing
    /// among multiple video tracks, but does not by itself prove FFmpeg `stream_index`
    /// identity against an AVFoundation `CMPersistentTrackID`. Multi-video containers
    /// therefore fail closed without introducing a new track-selection protocol.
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

    /// Executes a zero-tolerance `AVPlayer.seek` bounded by `timeout` through the
    /// shared `runBoundedSeek` admission and lifecycle mechanism.
    ///
    /// On timeout or `Task` cancellation, marks abandonment synchronously before
    /// returning, requests best-effort `cancelPendingSeeks()` on the current item,
    /// completes the caller exactly once, and suppresses any late completion callback.
    /// Underlying CoreMedia/MediaToolbox termination cannot be guaranteed by AVFoundation;
    /// gate capacity is released only when the seek callback actually settles.
    static func performBoundedSeek(
        player: AVPlayer,
        to target: CMTime,
        timeout: Duration = defaultSeekTimeout,
        gate: PlaybackOperationGate? = nil
    ) async -> PlaybackSeekStageResult {
        let playerBox = UncheckedBox(player)
        let cancelPending: @Sendable () -> Void = {
            Task { @MainActor in
                playerBox.value.currentItem?.cancelPendingSeeks()
            }
        }
        return await runBoundedSeek(
            timeout: timeout,
            gate: gate,
            onAbort: cancelPending,
            startSeek: { complete in
                player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero) { finished in
                    complete(finished)
                }
            }
        )
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within `timeout`, then performs
    /// a bounded zero-tolerance seek, returning a typed failure reason when readiness
    /// or seeking fails.
    static func seekWhenReadyResult(
        player: AVPlayer,
        to target: CMTime,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Result<Void, PlaybackSeekFailureReason> {
        if Task.isCancelled { return .failure(.cancelled) }
        guard let item = player.currentItem else { return .failure(.missingPlayerItem) }
        switch await awaitReadiness(item, timeout: timeout) {
        case .ready:
            break
        case .cancelled:
            return .failure(.cancelled)
        case .failed, .timedOut:
            return .failure(.itemFailed)
        }
        if Task.isCancelled { return .failure(.cancelled) }
        switch await performBoundedSeek(player: player, to: target, timeout: timeout) {
        case .completed:
            return .success(())
        case .cancelled:
            return .failure(.cancelled)
        case .failed, .timedOut, .abandonedWorkLimitReached:
            return .failure(.seekRejected)
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within `timeout`, then performs
    /// a bounded zero-tolerance seek.
    static func seekWhenReady(
        player: AVPlayer,
        to target: CMTime,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        if case .success = await seekWhenReadyResult(player: player, to: target, timeout: timeout) {
            return true
        }
        return false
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

    /// Shared gated, bounded preparation lifecycle used by both default live
    /// `AVURLAsset` loading and injected test loaders.
    static func runBoundedPreparation(
        url: URL,
        timeout: Duration,
        gate: PlaybackOperationGate?,
        onAbort: (@Sendable () -> Void)?,
        load: @escaping @MainActor () async throws -> PlaybackPreparationOutcome
    ) async -> PlaybackPreparationOutcome {
        if Task.isCancelled { return .cancelled }
        if timeout <= .zero { return .timedOut }
        let permit: PlaybackOperationPermit?
        if let gate {
            guard let reserved = gate.tryReserve() else { return .abandonedWorkLimitReached }
            permit = reserved
        } else {
            permit = nil
        }

        let box = OneShotBox<UncheckedBox<PlaybackPreparationOutcome>>()
        let workTaskHolder = OneShotTaskHolder()
        let abortWork: @Sendable () -> Void = {
            permit?.markAbandoned()
            workTaskHolder.cancel()
            onAbort?()
        }

        let boxed = await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard box.attach(continuation: continuation, onAbort: abortWork) else {
                    permit?.release()
                    continuation.resume(returning: UncheckedBox(.cancelled))
                    return
                }
                let task = Task { @MainActor in
                    defer { permit?.release() }
                    let outcome = await executePreparationLoad(load)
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

    private static func executePreparationLoad(
        _ load: @escaping @MainActor () async throws -> PlaybackPreparationOutcome
    ) async -> PlaybackPreparationOutcome {
        do {
            return try await load()
        } catch is CancellationError {
            return .cancelled
        } catch {
            return Task.isCancelled ? .cancelled : .segmentLoadFailed
        }
    }

    /// Shared gated, bounded seek lifecycle used by both default live `AVPlayer.seek`
    /// and injected framework-boundary seek closures.
    static func runBoundedSeek(
        timeout: Duration,
        gate: PlaybackOperationGate?,
        onAbort: (@Sendable () -> Void)?,
        startSeek: @MainActor (@escaping @Sendable (Bool) -> Void) -> Void
    ) async -> PlaybackSeekStageResult {
        if Task.isCancelled { return .cancelled }
        if timeout <= .zero { return .timedOut }
        let permit: PlaybackOperationPermit?
        if let gate {
            guard let reserved = gate.tryReserve() else { return .abandonedWorkLimitReached }
            permit = reserved
        } else {
            permit = nil
        }

        let box = OneShotBox<PlaybackSeekStageResult>()
        let abortWork: @Sendable () -> Void = {
            permit?.markAbandoned()
            onAbort?()
        }

        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                guard box.attach(continuation: continuation, onAbort: abortWork) else {
                    permit?.release()
                    continuation.resume(returning: .cancelled)
                    return
                }
                startSeek { finished in
                    permit?.release()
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

    static func runBoundedSeekClosure(
        player: AVPlayer,
        target: CMTime,
        timeout: Duration,
        gate: PlaybackOperationGate?,
        onAbort: (@MainActor () -> Void)?,
        perform: @escaping @MainActor (AVPlayer, CMTime) async -> Bool
    ) async -> PlaybackSeekStageResult {
        let workTaskHolder = OneShotTaskHolder()
        let abortBox = onAbort.map(UncheckedBox.init)
        let abortWork: @Sendable () -> Void = {
            workTaskHolder.cancel()
            if let abortBox {
                Task { @MainActor in abortBox.value() }
            }
        }
        return await runBoundedSeek(
            timeout: timeout,
            gate: gate,
            onAbort: abortWork,
            startSeek: { complete in
                let task = Task { @MainActor in
                    let sought = await perform(player, target)
                    complete(Task.isCancelled ? false : sought)
                }
                workTaskHolder.store(task)
            }
        )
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
        case .abandonedWorkLimitReached:
            disposePlayer(player)
            return .abandonedWorkLimitReached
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
        case .abandonedWorkLimitReached:
            return .abandonedWorkLimitReached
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

    nonisolated private static func validateNonEmptySegment(
        _ segment: PlaybackSegmentMapping
    ) -> PlaybackMappingRefusalReason? {
        guard !segment.isEmpty else { return .unmappedOrEmptyTarget }
        guard isValidPositiveRange(segment.source), isValidPositiveRange(segment.target) else {
            return .invalidSegmentRange
        }
        guard CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else {
            return .durationMismatch
        }
        return nil
    }

    nonisolated private static func validatePresentationSegment(
        _ segment: PlaybackSegmentMapping
    ) -> PlaybackMappingRefusalReason? {
        guard isValidPositiveRange(segment.target) else { return .invalidSegmentRange }
        if segment.isEmpty { return nil }
        guard isValidPositiveRange(segment.source) else { return .invalidSegmentRange }
        guard CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else {
            return .durationMismatch
        }
        return nil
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
