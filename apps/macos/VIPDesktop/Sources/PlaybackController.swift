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

    /// Awaits `AVPlayerItem.status == .readyToPlay` before seeking.
    ///
    /// Cancellation-aware and thread-safe: cancels cleanly on `Task` cancellation
    /// with guaranteed KVO observer invalidation via `NSLock`.
    static func awaitReadyToPlay(_ item: AVPlayerItem) async -> Bool {
        if Task.isCancelled { return false }
        if item.status == .readyToPlay { return true }
        if item.status == .failed { return false }
        final class ReadinessBox: @unchecked Sendable {
            private let lock = NSLock()
            private var observation: NSKeyValueObservation?
            private var finished = false
            private var continuation: CheckedContinuation<Bool, Never>?

            func start(item: AVPlayerItem, continuation: CheckedContinuation<Bool, Never>) {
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
                let cont = continuation
                continuation = nil
                lock.unlock()
                obs?.invalidate()
                cont?.resume(returning: value)
            }
        }
        let box = ReadinessBox()
        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                box.start(item: item, continuation: continuation)
            }
        } onCancel: {
            box.finish(returning: false)
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay`, then performs a zero-tolerance seek.
    static func seekWhenReady(player: AVPlayer, to target: CMTime) async -> Bool {
        guard !Task.isCancelled,
              let item = player.currentItem,
              await awaitReadyToPlay(item),
              !Task.isCancelled else {
            return false
        }
        return await player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)
    }
}
