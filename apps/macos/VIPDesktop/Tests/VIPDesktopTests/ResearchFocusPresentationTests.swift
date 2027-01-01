import XCTest
@testable import VIPDesktop

final class ResearchFocusPresentationTests: XCTestCase {
    private func hit(_ fingerprint: String, occurrenceID: String, startPTS: Int64,
                     timebaseNum: Int64 = 1, timebaseDen: Int64 = 1000, stream: Int = 0) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(occurrence_id: occurrenceID, window_fingerprint: fingerprint, score: 1,
            stream_index: stream, start_pts: startPTS, end_pts_exclusive: startPTS + 10,
            timebase_num: timebaseNum, timebase_den: timebaseDen,
            source_revision_id: "revision", relative_path: "clip.mp4")
    }

    func testDefaultAndIndependentResearchFocus() {
        let presentation = ResearchFocusPresentation()

        XCTAssertFalse(presentation.isRequested)
        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: true),
            .standard
        )

        var requested = presentation
        requested.isRequested = true
        XCTAssertEqual(
            requested.content(section: .search, layout: .research, hasSelection: true),
            .selectedDetail
        )
        XCTAssertFalse(presentation.isRequested)
    }

    func testFocusOnlyInDiscoveryResearch() {
        let presentation = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: true),
            .selectedDetail
        )
        XCTAssertEqual(
            presentation.content(section: .search, layout: .discovery, hasSelection: true),
            .standard
        )
        XCTAssertEqual(
            presentation.content(section: .library, layout: .research, hasSelection: true),
            .standard
        )
    }

    func testNoSelectionHasHonestEmptyState() {
        let presentation = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            presentation.content(section: .search, layout: .research, hasSelection: false),
            .noSelection
        )
    }

    func testFocusRestoresStandardWithoutMutatingPreferences() {
        let workspace = WorkspacePresentation(layout: .research, display: .list, inspectorOpen: false)
        var focus = ResearchFocusPresentation(isRequested: true)

        XCTAssertEqual(
            focus.content(section: .search, layout: workspace.layout, hasSelection: true),
            .selectedDetail
        )
        focus.isRequested = false

        XCTAssertEqual(
            focus.content(section: .search, layout: workspace.layout, hasSelection: true),
            .standard
        )
        XCTAssertEqual(workspace, WorkspacePresentation(layout: .research, display: .list, inspectorOpen: false))
    }

    func testFocusedSampleNavigationIsBoundedAndRejectsInvalidScope() {
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: -1, count: 3), 0)
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 1, delta: 1, count: 3), 2)
        XCTAssertEqual(ResearchFocusPresentation.steppedSampleIndex(current: 2, delta: 1, count: 3), 2)
        XCTAssertNil(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: 0, count: 3))
        XCTAssertNil(ResearchFocusPresentation.steppedSampleIndex(current: 0, delta: 1, count: 0))
    }

    func testFocusSamplesStayInSelectedOccurrenceAndUseChronologicalPTSOrder() {
        let hits = [
            hit("late", occurrenceID: "source-a", startPTS: 90, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("foreign", occurrenceID: "source-b", startPTS: 10, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("early", occurrenceID: "source-a", startPTS: 10, timebaseNum: 1, timebaseDen: 1000, stream: 0),
            hit("middle", occurrenceID: "source-a", startPTS: 40, timebaseNum: 1, timebaseDen: 1000, stream: 0),
        ]

        XCTAssertEqual(ResearchResultProjection.orderedCandidateLocalSamples(hits, selectedOccurrenceID: "source-a", selectedStreamIndex: 0)
            .map(\.window_fingerprint), ["early", "middle", "late"])
    }

    func testFocusOrderingUsesExactRationalTimeAndExcludesDifferentStreams() {
        let hits = [
            hit("two-seconds", occurrenceID: "source-a", startPTS: 2, timebaseNum: 1, timebaseDen: 1, stream: 0),
            hit("one-second", occurrenceID: "source-a", startPTS: 100, timebaseNum: 1, timebaseDen: 100, stream: 0),
            hit("other-stream", occurrenceID: "source-a", startPTS: 0, timebaseNum: 1, timebaseDen: 1000, stream: 1),
        ]

        XCTAssertEqual(ResearchResultProjection.orderedCandidateLocalSamples(hits, selectedOccurrenceID: "source-a", selectedStreamIndex: 0)
            .map(\.window_fingerprint), ["one-second", "two-seconds"])
    }

    func testFocusOrderingFailsClosedForInvalidOrUnrepresentableTiming() {
        let valid = hit("valid", occurrenceID: "source-a", startPTS: 20, timebaseNum: 1, timebaseDen: 10)
        let invalidDenominator = hit("invalid-denominator", occurrenceID: "source-a", startPTS: 1,
            timebaseNum: 1, timebaseDen: 0)
        let overflow = hit("overflow", occurrenceID: "source-a", startPTS: Int64.max - 10,
            timebaseNum: 2, timebaseDen: 1)

        XCTAssertTrue(ResearchResultProjection.orderedCandidateLocalSamples(
            [valid, invalidDenominator], selectedOccurrenceID: "source-a", selectedStreamIndex: 0).isEmpty)
        XCTAssertTrue(ResearchResultProjection.orderedCandidateLocalSamples(
            [valid, overflow], selectedOccurrenceID: "source-a", selectedStreamIndex: 0).isEmpty)
    }

    func testCrossPageSelectionRequestsMoreSourceSamplesUntilSelectedWindowIsLoaded() {
        XCTAssertTrue(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: "window-34", loadedWindowFingerprints: Set((1...32).map { "window-\($0)" }),
            loadedCount: 32, totalCount: 34))
        XCTAssertFalse(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: "window-34", loadedWindowFingerprints: ["window-34"],
            loadedCount: 34, totalCount: 34))
        XCTAssertFalse(ResearchResultProjection.shouldLoadNextSamplePage(
            selectedWindowFingerprint: nil, loadedWindowFingerprints: [], loadedCount: 0, totalCount: 34))
    }

    func testFocusScopeSteppingAcrossSameOccurrenceAndAllRankedHits() {
        let clipALate = hit("a-late", occurrenceID: "source-a", startPTS: 90, stream: 0)
        let clipB = hit("b-only", occurrenceID: "source-b", startPTS: 20, stream: 0)
        let clipAEarly = hit("a-early", occurrenceID: "source-a", startPTS: 10, stream: 0)
        let rankedHits = [clipALate, clipB, clipAEarly]

        // Same-occurrence scope restricts to chronological samples of selected source
        let sameOccurrence = ResearchResultProjection.focusItems(
            hits: rankedHits,
            selectedHit: clipALate,
            scope: .sameOccurrence
        )
        XCTAssertEqual(sameOccurrence.map(\.window_fingerprint), ["a-early", "a-late"])
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipAEarly.id, delta: 1)?.id,
            clipALate.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipAEarly.id, delta: -1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: sameOccurrence, currentHitID: clipALate.id, delta: 1)?.id,
            clipALate.id
        )

        // All-ranked scope preserves rank order across different source occurrences
        let allRanked = ResearchResultProjection.focusItems(
            hits: rankedHits,
            selectedHit: clipALate,
            scope: .allRankedHits
        )
        XCTAssertEqual(allRanked.map(\.window_fingerprint), ["a-late", "b-only", "a-early"])
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipALate.id, delta: 1)?.id,
            clipB.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipB.id, delta: 1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipAEarly.id, delta: 1)?.id,
            clipAEarly.id
        )
        XCTAssertEqual(
            ResearchResultProjection.steppedHit(in: allRanked, currentHitID: clipALate.id, delta: -1)?.id,
            clipALate.id
        )
    }

    func testFocusScopeHandlesEmptyListsUnknownSelectionAndInvalidDelta() {
        let sample = hit("only", occurrenceID: "source-a", startPTS: 10, stream: 0)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [], selectedHit: nil, scope: .sameOccurrence).isEmpty)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [], selectedHit: nil, scope: .allRankedHits).isEmpty)
        XCTAssertTrue(ResearchResultProjection.focusItems(hits: [sample], selectedHit: nil, scope: .sameOccurrence).isEmpty)
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [], currentHitID: sample.id, delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: nil, delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: "unknown", delta: 1))
        XCTAssertNil(ResearchResultProjection.steppedHit(in: [sample], currentHitID: sample.id, delta: 0))
    }

    func testFocusAnnouncementIncludesSourceTimingAndIndexForBothScopes() {
        let named = ManagedLibraryReply.Hit(
            occurrence_id: "occ-1", window_fingerprint: "win-1", score: 0.9,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, relative_path: "folder/clip.mp4"
        )
        let rankedAnnouncement = ResearchResultProjection.focusAnnouncement(
            for: named, index: 1, count: 4, scope: .allRankedHits
        )
        XCTAssertTrue(rankedAnnouncement.contains("folder/clip.mp4"))
        XCTAssertTrue(rankedAnnouncement.contains(named.windowTiming))
        XCTAssertTrue(rankedAnnouncement.contains("2 of 4"))
        XCTAssertTrue(rankedAnnouncement.contains("all ranked results"))

        let unnamed = ManagedLibraryReply.Hit(
            occurrence_id: "occ-fallback", window_fingerprint: "win-2", score: 0.8,
            stream_index: 0, start_pts: 30, end_pts_exclusive: 40,
            timebase_num: 1, timebase_den: 30, relative_path: nil
        )
        let localAnnouncement = ResearchResultProjection.focusAnnouncement(
            for: unnamed, index: 0, count: 2, scope: .sameOccurrence
        )
        XCTAssertTrue(localAnnouncement.contains("occ-fallback"))
        XCTAssertTrue(localAnnouncement.contains("1 of 2"))
        XCTAssertTrue(localAnnouncement.contains("same source"))
    }

    func testCatalogLookupArgumentsIncludeOptionalRevisionAndRejectBlankIdentifiers() {
        let withRevision = ManagedLibraryReply.Hit(
            occurrence_id: "occ-850", window_fingerprint: "win-1", score: 0.9,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev-850"
        )
        let args = ResearchResultProjection.catalogLookupArguments(libraryID: "lib-1", for: withRevision)
        XCTAssertEqual(args?["library_id"] as? String, "lib-1")
        XCTAssertEqual(args?["occurrence_id"] as? String, "occ-850")
        XCTAssertEqual(args?["source_revision_id"] as? String, "rev-850")
        XCTAssertEqual(args?["limit"] as? Int, 1)
        XCTAssertEqual(args?["offset"] as? Int, 0)

        let withoutRevision = ManagedLibraryReply.Hit(
            occurrence_id: "occ-851", window_fingerprint: "win-2", score: 0.8,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, source_revision_id: nil
        )
        let argsNoRev = ResearchResultProjection.catalogLookupArguments(libraryID: "lib-1", for: withoutRevision)
        XCTAssertEqual(argsNoRev?["occurrence_id"] as? String, "occ-851")
        XCTAssertNil(argsNoRev?["source_revision_id"])

        let blankOccurrence = ManagedLibraryReply.Hit(
            occurrence_id: "   ", window_fingerprint: "win-3", score: 0.8,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev-1"
        )
        XCTAssertNil(ResearchResultProjection.catalogLookupArguments(libraryID: "lib-1", for: blankOccurrence))
        XCTAssertNil(ResearchResultProjection.catalogLookupArguments(libraryID: " ", for: withRevision))
    }

    func testResearchSourceCatalogCacheResolvesReusesAndReportsTruthfulStatuses() throws {
        var cache = ResearchSourceCatalogCache()
        let generationA = String(repeating: "a", count: 64)
        let generationB = String(repeating: "b", count: 64)
        let hit850 = ManagedLibraryReply.Hit(
            occurrence_id: "occ-850", window_fingerprint: "win-850-a", score: 0.95,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev-850"
        )
        let hit850SecondWindow = ManagedLibraryReply.Hit(
            occurrence_id: "occ-850", window_fingerprint: "win-850-b", score: 0.90,
            stream_index: 0, start_pts: 30, end_pts_exclusive: 40,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev-850"
        )
        let hitMissing = ManagedLibraryReply.Hit(
            occurrence_id: "occ-missing", window_fingerprint: "win-missing", score: 0.80,
            stream_index: 0, start_pts: 10, end_pts_exclusive: 20,
            timebase_num: 1, timebase_den: 30, source_revision_id: "rev-missing"
        )

        XCTAssertTrue(cache.bind(libraryID: "lib-1", generation: generationA))
        XCTAssertFalse(cache.bind(libraryID: "lib-1", generation: generationA))
        XCTAssertEqual(cache.statusMessage(for: hit850), "Loading source context…")
        XCTAssertTrue(cache.beginLookup(for: hit850))

        let matchedReply = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
            {
              "status": "OK",
              "library_id": "lib-1",
              "generation": "\(generationA)",
              "offset": 0,
              "total": 1,
              "items": [
                {
                  "occurrence_id": "occ-850",
                  "source_revision_id": "rev-850",
                  "relative_path": "clips/video-850.mov",
                  "index_state": "INDEXED"
                }
              ]
            }
            """.utf8))
        cache.applyReply(matchedReply, expectedLibraryID: "lib-1", expectedGeneration: generationA, for: hit850)
        XCTAssertEqual(cache.source(for: hit850)?.relative_path, "clips/video-850.mov")
        XCTAssertEqual(cache.statusMessage(for: hit850), "Source context loaded.")
        // Revisiting another hit from the same cached source avoids a bridge call.
        XCTAssertFalse(cache.beginLookup(for: hit850SecondWindow))
        XCTAssertEqual(cache.source(for: hit850SecondWindow)?.occurrence_id, "occ-850")

        // Uncached hit never displays "Source context loaded." before lookup completes.
        XCTAssertEqual(cache.statusMessage(for: hitMissing), "Loading source context…")
        XCTAssertTrue(cache.beginLookup(for: hitMissing))
        let emptyReply = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
            {
              "status": "OK",
              "library_id": "lib-1",
              "generation": "\(generationA)",
              "offset": 0,
              "total": 0,
              "items": []
            }
            """.utf8))
        cache.applyReply(emptyReply, expectedLibraryID: "lib-1", expectedGeneration: generationA, for: hitMissing)
        XCTAssertNil(cache.source(for: hitMissing))
        XCTAssertEqual(
            cache.statusMessage(for: hitMissing),
            "Selected source is not present in the published catalog."
        )

        // Generation mismatch prompts library refresh.
        let staleReply = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data("""
            {
              "status": "OK",
              "library_id": "lib-1",
              "generation": "\(generationB)",
              "offset": 0,
              "total": 0,
              "items": []
            }
            """.utf8))
        cache.applyReply(staleReply, expectedLibraryID: "lib-1", expectedGeneration: generationA, for: hitMissing)
        XCTAssertEqual(
            cache.statusMessage(for: hitMissing),
            "Source catalog generation changed; refresh the library."
        )

        // Switching generation invalidates cached sources and resets to loading.
        XCTAssertTrue(cache.bind(libraryID: "lib-1", generation: generationB))
        XCTAssertNil(cache.source(for: hit850))
        XCTAssertEqual(cache.statusMessage(for: hit850), "Loading source context…")

        // Bridge error reports unavailable truthfully.
        cache.markUnavailable(expectedLibraryID: "lib-1", expectedGeneration: generationB, for: hit850)
        XCTAssertEqual(cache.statusMessage(for: hit850), "Source catalog unavailable.")
    }
}
