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

@MainActor
final class PlaybackController {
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
    /// eligible `AVAssetTrackSegment` mappings, returning a typed refusal reason
    /// when a fail-closed check rejects the mapping.
    ///
    /// Fails closed on empty lists, empty segments, invalid/non-positive ranges,
    /// unsupported gaps, ambiguous overlaps, duration-warped mappings, or
    /// unmapped source times. Never infers frame positions from nominal FPS.
    nonisolated static func mapSourceOffsetToTargetResult(
        _ offset: CMTime, segments: [PlaybackSegmentMapping]
    ) -> Result<CMTime, PlaybackMappingRefusalReason> {
        guard offset.isValid, offset.isNumeric, !offset.isIndefinite,
              CMTimeCompare(offset, .zero) >= 0 else {
            return .failure(.invalidTimestamp)
        }
        guard !segments.isEmpty else {
            return .failure(.emptySegments)
        }

        // Reject any empty, invalid, or duration-warped segment upfront.
        for segment in segments {
            guard !segment.isEmpty else {
                return .failure(.unmappedOrEmptyTarget)
            }
            guard segment.source.isValid, !segment.source.isEmpty, !segment.source.isIndefinite,
                  segment.target.isValid, !segment.target.isEmpty, !segment.target.isIndefinite,
                  CMTimeCompare(segment.source.duration, .zero) > 0,
                  CMTimeCompare(segment.target.duration, .zero) > 0 else {
                return .failure(.invalidSegmentRange)
            }
            guard CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else {
                return .failure(.durationMismatch)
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
                return .failure(.timelineGapOrOverlap)
            }
        }

        // Match exactly one segment containing the source offset.
        var matchedTarget: CMTime?
        for segment in ordered {
            guard CMTimeRangeContainsTime(segment.source, time: offset) else { continue }
            if matchedTarget != nil {
                return .failure(.timelineGapOrOverlap)
            }
            let relative = CMTimeSubtract(offset, segment.source.start)
            let candidate = CMTimeAdd(segment.target.start, relative)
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
        guard presentationTime.isValid, presentationTime.isNumeric,
              !presentationTime.isIndefinite,
              CMTimeCompare(presentationTime, .zero) >= 0 else {
            return .failure(.invalidTimestamp)
        }
        guard !segments.isEmpty else {
            return .failure(.emptySegments)
        }

        for segment in segments {
            guard segment.target.isValid, !segment.target.isEmpty, !segment.target.isIndefinite,
                  CMTimeCompare(segment.target.duration, .zero) > 0 else {
                return .failure(.invalidSegmentRange)
            }
            if !segment.isEmpty {
                guard segment.source.isValid, !segment.source.isEmpty, !segment.source.isIndefinite,
                      CMTimeCompare(segment.source.duration, .zero) > 0 else {
                    return .failure(.invalidSegmentRange)
                }
                guard CMTimeCompare(segment.source.duration, segment.target.duration) == 0 else {
                    return .failure(.durationMismatch)
                }
            }
        }

        let ordered = segments.sorted { CMTimeCompare($0.target.start, $1.target.start) < 0 }
        for index in 1..<ordered.count {
            guard CMTimeCompare(CMTimeRangeGetEnd(ordered[index - 1].target), ordered[index].target.start) == 0 else {
                return .failure(.timelineGapOrOverlap)
            }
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

    nonisolated static let defaultReadinessTimeout: Duration = .seconds(10)

    /// Awaits `AVPlayerItem.status == .readyToPlay` before seeking.
    ///
    /// Cancellation-aware and thread-safe: cancels cleanly on `Task` cancellation
    /// or bounded timeout expiration with guaranteed KVO observer invalidation via `NSLock`.
    static func awaitReadyToPlay(
        _ item: AVPlayerItem,
        timeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        if Task.isCancelled { return false }
        if item.status == .readyToPlay { return true }
        if item.status == .failed { return false }
        guard timeout > .zero else { return false }
        final class ReadinessBox: @unchecked Sendable {
            private let lock = NSLock()
            private var observation: NSKeyValueObservation?
            private var timeoutTask: Task<Void, Never>?
            private var finished = false
            private var continuation: CheckedContinuation<Bool, Never>?

            func start(
                item: AVPlayerItem,
                timeout: Duration,
                continuation: CheckedContinuation<Bool, Never>
            ) {
                lock.lock()
                if finished {
                    lock.unlock()
                    continuation.resume(returning: false)
                    return
                }
                self.continuation = continuation
                if item.status == .readyToPlay {
                    finished = true
                    self.continuation = nil
                    lock.unlock()
                    continuation.resume(returning: true)
                    return
                }
                if item.status == .failed {
                    finished = true
                    self.continuation = nil
                    lock.unlock()
                    continuation.resume(returning: false)
                    return
                }
                let obs = item.observe(\.status, options: [.new]) { [weak self] observed, _ in
                    switch observed.status {
                    case .readyToPlay:
                        self?.finish(returning: true)
                    case .failed:
                        self?.finish(returning: false)
                    default:
                        break
                    }
                }
                self.observation = obs
                let timer = Task.detached { [weak self] in
                    do {
                        try await Task.sleep(for: timeout)
                    } catch {
                        return
                    }
                    self?.finish(returning: false)
                }
                self.timeoutTask = timer
                lock.unlock()
            }

            func finish(returning value: Bool) {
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
            box.finish(returning: false)
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay`, then performs a zero-tolerance seek,
    /// returning a typed failure reason when readiness or seeking fails.
    static func seekWhenReadyResult(
        player: AVPlayer,
        to target: CMTime,
        readinessTimeout: Duration = defaultReadinessTimeout
    ) async -> Result<Void, PlaybackSeekFailureReason> {
        if Task.isCancelled {
            return .failure(.cancelled)
        }
        guard let item = player.currentItem else {
            return .failure(.missingPlayerItem)
        }
        let ready = await awaitReadyToPlay(item, timeout: readinessTimeout)
        if Task.isCancelled {
            return .failure(.cancelled)
        }
        guard ready else {
            return .failure(.itemFailed)
        }
        let sought = await player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)
        if sought {
            return .success(())
        }
        return .failure(Task.isCancelled ? .cancelled : .seekRejected)
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay`, then performs a zero-tolerance seek.
    static func seekWhenReady(
        player: AVPlayer,
        to target: CMTime,
        readinessTimeout: Duration = defaultReadinessTimeout
    ) async -> Bool {
        if case .success = await seekWhenReadyResult(
            player: player,
            to: target,
            readinessTimeout: readinessTimeout
        ) {
            return true
        }
        return false
    }
}
