import XCTest
@testable import VIPDesktop

final class PersonalSourceSampleSelectionTests: XCTestCase {
    func testSelectionIsBoundToSourceOccurrenceRevisionAndWindow() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        XCTAssertTrue(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-b"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-b",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-2", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-2", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
    }

    func testChangingSourceClearsSelectionButSameSourceDoesNot() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.selectSource(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNotNil(selection.windowFingerprint)

        selection.selectSource(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-b", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
        XCTAssertFalse(selection.contains(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
            sourceRevisionID: "rev-1", windowFingerprint: "window-a"))
    }

    func testChangingLibraryOrGenerationClearsSelection() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.selectSource(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
        selection.select(libraryID: "library-b", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")
        selection.selectSource(libraryID: "library-b", generation: "gen-2", occurrenceID: "occ-a", sourceRevisionID: "rev-1")
        XCTAssertNil(selection.windowFingerprint)
    }

    func testResetClearsSelection() {
        var selection = PersonalSourceSampleSelection()
        selection.select(libraryID: "library-a", generation: "gen-1", occurrenceID: "occ-a",
                         sourceRevisionID: "rev-1", windowFingerprint: "window-a")

        selection.reset()

        XCTAssertNil(selection.windowFingerprint)
    }
}
