import AVFoundation
import XCTest
@testable import VIPDesktop

final class PlaybackControllerDiagnosticsTests: XCTestCase {
    private func makeSegment(
        _ sourceStart: Int64,
        _ targetStart: Int64,
        _ duration: Int64,
        timescale: CMTimeScale = 1000,
        targetDuration: Int64? = nil,
        isEmpty: Bool = false
    ) -> PlaybackSegmentMapping {
        PlaybackSegmentMapping(
            isEmpty: isEmpty,
            source: CMTimeRange(
                start: CMTime(value: sourceStart, timescale: timescale),
                duration: CMTime(value: duration, timescale: timescale)
            ),
            target: CMTimeRange(
                start: CMTime(value: targetStart, timescale: timescale),
                duration: CMTime(value: targetDuration ?? duration, timescale: timescale)
            )
        )
    }

    func testPresentationMappingRejectsInvalidTimestampsAndEmptySegments() {
        let valid = makeSegment(1000, 0, 1000)
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: -1, timescale: 1000), segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(.invalid, segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(.indefinite, segments: [valid]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: 500, timescale: 1000), segments: []),
            .failure(.emptySegments)
        )
    }

    func testPresentationMappingRejectsInvalidRangeDurationMismatchAndTimelineBreaks() {
        let probe = CMTime(value: 500, timescale: 1000)
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(probe, segments: [makeSegment(1000, 0, 1000, targetDuration: 0)]),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(probe, segments: [makeSegment(1000, 0, 0, targetDuration: 1000)]),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(probe, segments: [makeSegment(1000, 0, 1000, targetDuration: 900)]),
            .failure(.durationMismatch)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(probe, segments: [makeSegment(1000, 0, 1000), makeSegment(2000, 1100, 1000)]),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(probe, segments: [makeSegment(1000, 0, 1000), makeSegment(2000, 900, 1000)]),
            .failure(.timelineGapOrOverlap)
        )
    }

    func testPresentationMappingRejectsEmptyOrUnmappedTargetAndMatchesWrapper() {
        let leadingEmpty = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: .zero, duration: .zero),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 1000, timescale: 1000))
        )
        let trailingMedia = makeSegment(0, 1000, 1000)
        let segments = [leadingEmpty, trailingMedia]

        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: 500, timescale: 1000), segments: segments),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(CMTime(value: 2500, timescale: 1000), segments: segments),
            .failure(.unmappedOrEmptyTarget)
        )
        let mapped = CMTime(value: 1500, timescale: 1000)
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTargetResult(mapped, segments: segments),
            .success(mapped)
        )
        XCTAssertEqual(
            PlaybackController.mapPresentationTimeToTarget(mapped, segments: segments),
            mapped
        )
    }

    func testSourceOffsetMappingRejectsInvalidTimestampEmptySegmentsAndInvalidRanges() {
        let seg1 = makeSegment(0, 10, 60, timescale: 30)
        let invalidSeg = makeSegment(0, 0, 0, timescale: 30, targetDuration: 30)
        let warpedSeg = makeSegment(0, 0, 60, timescale: 30, targetDuration: 50)
        let probe = CMTime(value: 30, timescale: 30)

        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(CMTime(value: -1, timescale: 30), segments: [seg1]),
            .failure(.invalidTimestamp)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: []),
            .failure(.emptySegments)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [invalidSeg]),
            .failure(.invalidSegmentRange)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [warpedSeg]),
            .failure(.durationMismatch)
        )
    }

    func testSourceOffsetMappingRejectsTimelineBreaksAndUnmappedTargets() {
        let seg1 = makeSegment(0, 10, 60, timescale: 30)
        let emptySeg = makeSegment(60, 70, 30, timescale: 30, isEmpty: true)
        let gappedSeg = makeSegment(65, 75, 30, timescale: 30)
        let overlappingSeg = makeSegment(55, 65, 30, timescale: 30)
        let probe = CMTime(value: 30, timescale: 30)

        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, emptySeg]),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, gappedSeg]),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1, overlappingSeg]),
            .failure(.timelineGapOrOverlap)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(CMTime(value: 90, timescale: 30), segments: [seg1]),
            .failure(.unmappedOrEmptyTarget)
        )
        XCTAssertEqual(
            PlaybackController.mapSourceOffsetToTargetResult(probe, segments: [seg1]),
            .success(CMTime(value: 40, timescale: 30))
        )
    }

    @MainActor
    func testSeekWhenReadyResultReportsMissingItem() async {
        let emptyPlayer = AVPlayer()
        let missingResult = await PlaybackController.seekWhenReadyResult(player: emptyPlayer, to: .zero)
        guard case .failure(.missingPlayerItem) = missingResult else {
            return XCTFail("Expected .missingPlayerItem, got \(missingResult)")
        }
        let missingBool = await PlaybackController.seekWhenReady(player: emptyPlayer, to: .zero)
        XCTAssertFalse(missingBool)
    }

    @MainActor
    func testSeekWhenReadyResultReportsCancelledTask() async {
        let preCancelledTask = Task { @MainActor in
            let player = AVPlayer()
            withUnsafeCurrentTask { $0?.cancel() }
            return await PlaybackController.seekWhenReadyResult(player: player, to: .zero)
        }
        let preCancelledResult = await preCancelledTask.value
        guard case .failure(.cancelled) = preCancelledResult else {
            return XCTFail("Expected .cancelled, got \(preCancelledResult)")
        }
    }

    @MainActor
    func testSeekWhenReadyResultReportsFailedItem() async {
        let failingPlayer = AVPlayer(playerItem: AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-seek-fail.mov")))
        let failedResult = await PlaybackController.seekWhenReadyResult(player: failingPlayer, to: .zero)
        guard case .failure(.itemFailed) = failedResult else {
            return XCTFail("Expected .itemFailed, got \(failedResult)")
        }
    }
}
