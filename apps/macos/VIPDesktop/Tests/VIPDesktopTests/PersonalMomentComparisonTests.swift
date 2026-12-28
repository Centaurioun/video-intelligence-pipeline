import AppKit
import XCTest
@testable import VIPDesktop

final class PersonalMomentComparisonTests: XCTestCase {
    private struct HitTiming {
        let startPTS: Int64
        let timebaseNum: Int64
        let timebaseDen: Int64
        let streamIndex: Int?

        init(startPTS: Int64 = 0, timebaseNum: Int64 = 1, timebaseDen: Int64 = 30, streamIndex: Int? = 0) {
            self.startPTS = startPTS
            self.timebaseNum = timebaseNum
            self.timebaseDen = timebaseDen
            self.streamIndex = streamIndex
        }
    }

    private func makeHit(
        _ occurrenceID: String,
        fingerprint: String,
        score: Double,
        timing: HitTiming = HitTiming()
    ) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: occurrenceID,
            window_fingerprint: fingerprint,
            score: score,
            stream_index: timing.streamIndex,
            start_pts: timing.startPTS,
            end_pts_exclusive: timing.startPTS + 30,
            timebase_num: timing.timebaseNum,
            timebase_den: timing.timebaseDen,
            relative_path: "\(occurrenceID).mp4"
        )
    }

    func testSameSourceSameStreamDiffComputesExactPTSAndScoreDelta() {
        let primary = makeHit("clip-1", fingerprint: "w1", score: 0.70, timing: HitTiming(startPTS: 30))
        let secondary = makeHit("clip-1", fingerprint: "w2", score: 0.85, timing: HitTiming(startPTS: 90))

        let diff = MomentComparisonDiff(primary: primary, secondary: secondary)
        XCTAssertEqual(diff.sourceRelation, .sameSourceAndStream(streamIndex: 0))
        XCTAssertEqual(diff.sourceRelationBadge, "Same source · stream 0")
        XCTAssertEqual(diff.scoreDeltaBadge, "Score Δ +0.150 (B − A)")
        XCTAssertEqual(diff.timingOffset, .sameTimebasePTS(deltaPTS: 60, timebaseNum: 1, timebaseDen: 30))
        XCTAssertEqual(diff.timingOffsetBadge, "PTS Δ +60 @ 1/30 (+2.00 s)")
    }

    func testSameSourceDifferentStreamAndMissingStreamIndexHandledHonestly() {
        let stream0 = makeHit("clip-1", fingerprint: "w1", score: 0.90, timing: HitTiming(startPTS: 60, streamIndex: 0))
        let stream1 = makeHit("clip-1", fingerprint: "w2", score: 0.80, timing: HitTiming(startPTS: 30, streamIndex: 1))
        let missingStream = makeHit("clip-1", fingerprint: "w3", score: 0.80, timing: HitTiming(startPTS: 30, streamIndex: nil))

        let diffStreams = MomentComparisonDiff(primary: stream0, secondary: stream1)
        XCTAssertEqual(diffStreams.sourceRelation, .sameSourceDifferentStream(primaryStream: 0, secondaryStream: 1))
        XCTAssertEqual(diffStreams.sourceRelationBadge, "Same source · streams 0 vs 1")
        XCTAssertEqual(diffStreams.timingOffset, .sameTimebasePTS(deltaPTS: -30, timebaseNum: 1, timebaseDen: 30))
        XCTAssertEqual(diffStreams.timingOffsetBadge, "PTS Δ -30 @ 1/30 (-1.00 s)")

        let diffMissing = MomentComparisonDiff(primary: stream0, secondary: missingStream)
        XCTAssertEqual(diffMissing.sourceRelation, .sameSourceStreamUnavailable)
        XCTAssertEqual(diffMissing.sourceRelationBadge, "Same source · stream unavailable")
    }

    func testCrossSourceDiffMarksDifferentSourcesAndOmitsPTSOffset() {
        let primary = makeHit("clip-a", fingerprint: "w1", score: 0.65, timing: HitTiming(startPTS: 30))
        let secondary = makeHit("clip-b", fingerprint: "w2", score: 0.65, timing: HitTiming(startPTS: 120))

        let diff = MomentComparisonDiff(primary: primary, secondary: secondary)
        XCTAssertEqual(diff.sourceRelation, .differentSources)
        XCTAssertEqual(diff.sourceRelationBadge, "Different sources")
        XCTAssertEqual(diff.timingOffset, .unavailable)
        XCTAssertNil(diff.timingOffsetBadge)
    }

    func testZeroTimebaseDenominatorAndOverflowFailClosedToUnavailable() {
        let valid = makeHit("clip-1", fingerprint: "w1", score: 0.5, timing: HitTiming(startPTS: 10, timebaseDen: 30))
        let zeroDen = makeHit("clip-1", fingerprint: "w2", score: 0.6, timing: HitTiming(startPTS: 20, timebaseDen: 0))

        let zeroDiff = MomentComparisonDiff(primary: valid, secondary: zeroDen)
        XCTAssertEqual(zeroDiff.timingOffset, .unavailable)
        XCTAssertEqual(zeroDiff.timingOffsetBadge, "PTS offset unavailable")

        let minPTS = makeHit("clip-1", fingerprint: "w3", score: 0.5, timing: HitTiming(startPTS: Int64.min + 1))
        let maxPTS = makeHit("clip-1", fingerprint: "w4", score: 0.6, timing: HitTiming(startPTS: Int64.max - 1))
        let overflowDiff = MomentComparisonDiff(primary: minPTS, secondary: maxPTS)
        XCTAssertEqual(overflowDiff.timingOffset, .unavailable)
        XCTAssertEqual(overflowDiff.timingOffsetBadge, "PTS offset unavailable")
    }

    func testSameSourceCrossTimebaseComputesSecondsOffset() {
        let primary = makeHit("clip-1", fingerprint: "w1", score: 0.5,
                              timing: HitTiming(startPTS: 30, timebaseNum: 1, timebaseDen: 30))
        let secondary = makeHit("clip-1", fingerprint: "w2", score: 0.6,
                                timing: HitTiming(startPTS: 2500, timebaseNum: 1, timebaseDen: 1000))

        let diff = MomentComparisonDiff(primary: primary, secondary: secondary)
        XCTAssertEqual(diff.timingOffset, .crossTimebaseSeconds(deltaSeconds: 1.5))
        XCTAssertEqual(diff.timingOffsetBadge, "Window offset +1.50 s")
    }

    func testEvictedPreviewNeverReportsAvailableWithoutCachedImage() {
        XCTAssertEqual(effectivePreviewCardState(image: nil, rawState: .available), .notRequested)
        XCTAssertEqual(effectivePreviewCardState(image: nil, rawState: .loading), .loading)
        XCTAssertEqual(effectivePreviewCardState(image: nil, rawState: .unavailable), .unavailable)
        XCTAssertEqual(effectivePreviewCardState(image: nil, rawState: .failed("ERR")), .failed("ERR"))
        let image = NSImage(size: NSSize(width: 4, height: 4))
        XCTAssertEqual(effectivePreviewCardState(image: image, rawState: .notRequested), .available)
    }
}
