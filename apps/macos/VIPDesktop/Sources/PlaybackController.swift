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
    case segmentLoadFailed
    case unmappedOrUnsupportedEditList
}

enum PlaybackReadinessResult: Equatable, Sendable {
    case ready
    case failed
    case timedOut
    case cancelled
}

enum PlaybackSeekOutcome: Equatable {
    case completed(player: AVPlayer, targetTime: CMTime)
    case editListRejected(reason: PlaybackEditListRejectionReason)
    case readinessFailed(timedOut: Bool)
    case seekFailed
    case cancelled
}

@MainActor
struct PlaybackSeekCoordinator {
    typealias SegmentLoader = @MainActor (URL) async throws -> [PlaybackSegmentMapping]?
    typealias PlayerFactory = @MainActor (URL) -> AVPlayer
    typealias ReadinessWaiter = @MainActor (AVPlayer, Duration) async -> PlaybackReadinessResult
    typealias ZeroToleranceSeeker = @MainActor (AVPlayer, CMTime) async -> Bool

    let readinessTimeout: Duration
    let loadVideoSegments: SegmentLoader
    let makePlayer: PlayerFactory
    let awaitReadiness: ReadinessWaiter
    let performSeek: ZeroToleranceSeeker

    static let live = PlaybackSeekCoordinator()

    init(
        readinessTimeout: Duration = PlaybackController.defaultReadinessTimeout,
        loadVideoSegments: @escaping SegmentLoader = { url in
            try await PlaybackController.loadFirstVideoTrackSegments(for: url)
        },
        makePlayer: @escaping PlayerFactory = { url in
            AVPlayer(playerItem: AVPlayerItem(asset: AVURLAsset(url: url)))
        },
        awaitReadiness: @escaping ReadinessWaiter = { player, timeout in
            guard let item = player.currentItem else { return .failed }
            return await PlaybackController.awaitReadiness(item, timeout: timeout)
        },
        performSeek: @escaping ZeroToleranceSeeker = { player, target in
            await player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)
        }
    ) {
        self.readinessTimeout = readinessTimeout
        self.loadVideoSegments = loadVideoSegments
        self.makePlayer = makePlayer
        self.awaitReadiness = awaitReadiness
        self.performSeek = performSeek
    }

    func seek(url: URL, mode: PlaybackSeekValidationMode) async -> PlaybackSeekOutcome {
        await PlaybackController.coordinateSeek(url: url, mode: mode, coordinator: self)
    }
}

@MainActor
final class PlaybackController {
    nonisolated static let defaultReadinessTimeout: Duration = .seconds(10)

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
        guard offset.isValid, offset.isNumeric, !offset.isIndefinite,
              CMTimeCompare(offset, .zero) >= 0,
              !segments.isEmpty else {
            return nil
        }

        // Reject any empty or invalid segment upfront.
        for segment in segments {
            guard !segment.isEmpty,
                  segment.source.isValid, !segment.source.isEmpty, !segment.source.isIndefinite,
                  segment.target.isValid, !segment.target.isEmpty, !segment.target.isIndefinite,
                  CMTimeCompare(segment.source.duration, .zero) > 0,
                  CMTimeCompare(segment.target.duration, .zero) > 0,
                  CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else {
                return nil
            }
        }

        // Sort by source start time and reject gaps or overlaps.
        let ordered = segments.sorted { lhs, rhs in
            CMTimeCompare(lhs.source.start, rhs.source.start) < 0
        }
        for idx in 1..<ordered.count {
            let prevEnd = CMTimeRangeGetEnd(ordered[idx - 1].source)
            let currStart = ordered[idx].source.start
            let cmp = CMTimeCompare(prevEnd, currStart)
            if cmp != 0 {
                // cmp < 0: unsupported gap; cmp > 0: ambiguous overlap.
                return nil
            }
        }

        // Match exactly one segment containing the source offset.
        var matchedTarget: CMTime?
        for segment in ordered {
            guard CMTimeRangeContainsTime(segment.source, time: offset) else { continue }
            if matchedTarget != nil {
                return nil
            }
            let relative = CMTimeSubtract(offset, segment.source.start)
            let candidate = CMTimeAdd(segment.target.start, relative)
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
        guard presentationTime.isValid, presentationTime.isNumeric,
              !presentationTime.isIndefinite,
              CMTimeCompare(presentationTime, .zero) >= 0,
              !segments.isEmpty else { return nil }

        for segment in segments {
            guard segment.target.isValid, !segment.target.isEmpty, !segment.target.isIndefinite,
                  CMTimeCompare(segment.target.duration, .zero) > 0 else {
                return nil
            }
            if !segment.isEmpty {
                guard segment.source.isValid, !segment.source.isEmpty, !segment.source.isIndefinite,
                      CMTimeCompare(segment.source.duration, .zero) > 0,
                      CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else { return nil }
            }
        }

        let ordered = segments.sorted { CMTimeCompare($0.target.start, $1.target.start) < 0 }
        for index in 1..<ordered.count {
            guard CMTimeCompare(CMTimeRangeGetEnd(ordered[index - 1].target), ordered[index].target.start) == 0 else {
                return nil
            }
        }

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
    /// bridge. Partial or inconsistent payloads fail closed (`nil`).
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

    /// Loads the first video `AVAssetTrack` and its edit-list `AVAssetTrackSegment`
    /// list from `url`. Returns `nil` when the asset has no video track.
    nonisolated static func loadFirstVideoTrackSegments(for url: URL) async throws -> [PlaybackSegmentMapping]? {
        let asset = AVURLAsset(url: url)
        guard let track = try await asset.loadTracks(withMediaType: .video).first else {
            return nil
        }
        let segments = try await track.load(.segments)
        return segments.map(PlaybackSegmentMapping.init(segment:))
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within a bounded `timeout`,
    /// distinguishing `.ready`, `.failed`, `.timedOut`, and `.cancelled`.
    ///
    /// Cancellation-aware and thread-safe: cancels cleanly on `Task` cancellation
    /// or timeout expiry with guaranteed KVO observer invalidation via `NSLock`.
    static func awaitReadiness(
        _ item: AVPlayerItem,
        timeout: Duration = defaultReadinessTimeout
    ) async -> PlaybackReadinessResult {
        if Task.isCancelled { return .cancelled }
        if item.status == .readyToPlay { return .ready }
        if item.status == .failed { return .failed }
        if timeout <= .zero { return .timedOut }
        final class ReadinessBox: @unchecked Sendable {
            private let lock = NSLock()
            private var observation: NSKeyValueObservation?
            private var timeoutTask: Task<Void, Never>?
            private var finished = false
            private var continuation: CheckedContinuation<PlaybackReadinessResult, Never>?

            func start(
                item: AVPlayerItem,
                timeout: Duration,
                continuation: CheckedContinuation<PlaybackReadinessResult, Never>
            ) {
                lock.lock()
                if finished {
                    lock.unlock()
                    continuation.resume(returning: .cancelled)
                    return
                }
                self.continuation = continuation
                if item.status == .readyToPlay {
                    finished = true
                    self.continuation = nil
                    lock.unlock()
                    continuation.resume(returning: .ready)
                    return
                }
                if item.status == .failed {
                    finished = true
                    self.continuation = nil
                    lock.unlock()
                    continuation.resume(returning: .failed)
                    return
                }
                let obs = item.observe(\.status, options: [.new]) { [weak self] observed, _ in
                    switch observed.status {
                    case .readyToPlay:
                        self?.finish(returning: .ready)
                    case .failed:
                        self?.finish(returning: .failed)
                    default:
                        break
                    }
                }
                let timer = Task { [weak self] in
                    do {
                        try await Task.sleep(for: timeout)
                        self?.finish(returning: .timedOut)
                    } catch {
                        // Cancelled when readiness settles or parent task cancels.
                    }
                }
                self.observation = obs
                self.timeoutTask = timer
                lock.unlock()
            }

            func finish(returning value: PlaybackReadinessResult) {
                lock.lock()
                guard !finished else {
                    lock.unlock()
                    return
                }
                finished = true
                let obs = observation
                observation = nil
                let timer = timeoutTask
                timeoutTask = nil
                let cont = continuation
                continuation = nil
                lock.unlock()
                timer?.cancel()
                obs?.invalidate()
                cont?.resume(returning: value)
            }
        }
        let box = ReadinessBox()
        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                box.start(item: item, timeout: timeout, continuation: continuation)
            }
        } onCancel: {
            box.finish(returning: .cancelled)
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` before seeking, failing closed
    /// on `.failed`, bounded timeout expiry, or `Task` cancellation.
    ///
    /// Cancellation-aware and thread-safe: cancels cleanly on `Task` cancellation
    /// or timeout expiry with guaranteed KVO observer invalidation via `NSLock`.
    static func awaitReadyToPlay(
        _ item: AVPlayerItem,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        await awaitReadiness(item, timeout: timeout) == .ready
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay` within `timeout`, then performs a zero-tolerance seek.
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
        return await player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)
    }

    /// Shared 502-C seek coordinator for all native original-source playback surfaces
    /// (Discover, Collections, and video-hit playback).
    ///
    /// Loads the first video track's edit-list segments, validates the requested time
    /// according to `mode`, creates the player, awaits `.readyToPlay` within a bounded
    /// timeout, and executes a zero-tolerance seek. Fails closed at every stage without
    /// ever reporting completion on unvalidated edit lists, stalled items, or failed seeks.
    static func coordinateSeek(
        url: URL,
        mode: PlaybackSeekValidationMode,
        coordinator: PlaybackSeekCoordinator? = nil
    ) async -> PlaybackSeekOutcome {
        let resolvedCoordinator = coordinator ?? .live
        if Task.isCancelled { return .cancelled }

        let segments: [PlaybackSegmentMapping]
        do {
            guard let loaded = try await resolvedCoordinator.loadVideoSegments(url) else {
                return Task.isCancelled ? .cancelled : .editListRejected(reason: .missingVideoTrack)
            }
            segments = loaded
        } catch is CancellationError {
            return .cancelled
        } catch {
            return Task.isCancelled ? .cancelled : .editListRejected(reason: .segmentLoadFailed)
        }

        if Task.isCancelled { return .cancelled }

        let mappedTarget: CMTime?
        switch mode {
        case .presentationTime(let presentationTime):
            mappedTarget = mapPresentationTimeToTarget(presentationTime, segments: segments)
        case .rc02SourceOffset(let offset):
            mappedTarget = mapSourceOffsetToTarget(offset, segments: segments)
        }
        guard let target = mappedTarget else {
            return .editListRejected(reason: .unmappedOrUnsupportedEditList)
        }

        if Task.isCancelled { return .cancelled }

        let player = resolvedCoordinator.makePlayer(url)
        let readiness = await resolvedCoordinator.awaitReadiness(player, resolvedCoordinator.readinessTimeout)
        switch readiness {
        case .ready:
            break
        case .timedOut:
            player.pause()
            return .readinessFailed(timedOut: true)
        case .failed:
            player.pause()
            return .readinessFailed(timedOut: false)
        case .cancelled:
            player.pause()
            return .cancelled
        }

        if Task.isCancelled {
            player.pause()
            return .cancelled
        }

        let sought = await resolvedCoordinator.performSeek(player, target)
        if Task.isCancelled {
            player.pause()
            return .cancelled
        }
        guard sought else {
            player.pause()
            return .seekFailed
        }
        return .completed(player: player, targetTime: target)
    }
}
