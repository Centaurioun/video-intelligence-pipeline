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
        bindingEligible ?? true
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
    static func awaitReadyToPlay(_ item: AVPlayerItem) async -> Bool {
        if item.status == .readyToPlay { return true }
        if item.status == .failed { return false }
        return await withCheckedContinuation { continuation in
            var observation: NSKeyValueObservation?
            var finished = false
            observation = item.observe(\.status, options: [.new]) { observed, _ in
                guard !finished else { return }
                switch observed.status {
                case .readyToPlay:
                    finished = true
                    observation?.invalidate()
                    observation = nil
                    continuation.resume(returning: true)
                case .failed:
                    finished = true
                    observation?.invalidate()
                    observation = nil
                    continuation.resume(returning: false)
                default:
                    break
                }
            }
        }
    }

    /// Awaits `AVPlayerItem.status == .readyToPlay`, then performs a zero-tolerance seek.
    static func seekWhenReady(player: AVPlayer, to target: CMTime) async -> Bool {
        guard let item = player.currentItem,
              await awaitReadyToPlay(item) else {
            return false
        }
        return await player.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)
    }
}
