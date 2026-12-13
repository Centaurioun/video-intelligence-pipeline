import XCTest
@testable import VIPDesktop

final class DiscoveryQueryPresentationTests: XCTestCase {
    func testExactSubmittedTextIndependentOfEdit() {
        let contextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        var editableText = "  arabesque  "

        let submission = presentation.begin(query: editableText, mode: .hybrid, contextID: contextID)
        editableText = "edited after submit"

        XCTAssertEqual(editableText, "edited after submit")
        XCTAssertEqual(submission?.query, "  arabesque  ")
        XCTAssertEqual(submission?.mode, .hybrid)
        XCTAssertEqual(submission?.contextID, contextID)
        XCTAssertEqual(presentation.pending, submission)
        XCTAssertNil(presentation.accepted)
    }

    func testEmptySubmissionDoesNotChangeState() {
        let contextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        let original = presentation.begin(query: "query", mode: .dense, contextID: contextID)!
        XCTAssertTrue(presentation.accept(token: original.id, mode: .dense, contextID: contextID))
        let before = presentation

        XCTAssertNil(presentation.begin(query: " \n\t ", mode: .video, contextID: UUID()))
        XCTAssertEqual(presentation, before)
    }

    func testLateSuccessAndFailureDoNotReplaceNewerAcceptedReceipt() {
        let contextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        let older = presentation.begin(query: "older", mode: .dense, contextID: contextID)!
        let newer = presentation.begin(query: "newer", mode: .dense, contextID: contextID)!
        XCTAssertTrue(presentation.accept(token: newer.id, mode: .dense, contextID: contextID))
        let accepted = presentation.accepted

        XCTAssertFalse(presentation.accept(token: older.id, mode: .dense, contextID: contextID))
        XCTAssertFalse(presentation.fail(token: older.id, mode: .dense, contextID: contextID))
        XCTAssertEqual(presentation.accepted, accepted)
        XCTAssertNil(presentation.pending)
    }

    func testWrongModeOrContextRejectedIncludingChangeAndReturn() {
        let contextID = UUID()
        let otherContextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        let submission = presentation.begin(query: "query", mode: .hybrid, contextID: contextID)!

        XCTAssertFalse(presentation.accept(token: submission.id, mode: .dense, contextID: contextID))
        XCTAssertFalse(presentation.accept(token: submission.id, mode: .hybrid, contextID: otherContextID))
        XCTAssertFalse(presentation.fail(token: submission.id, mode: .dense, contextID: contextID))
        XCTAssertFalse(presentation.fail(token: submission.id, mode: .hybrid, contextID: otherContextID))
        XCTAssertTrue(presentation.accept(token: submission.id, mode: .hybrid, contextID: contextID))

        let invalidated = presentation.begin(query: "pending", mode: .hybrid, contextID: contextID)!
        presentation.invalidate()
        XCTAssertFalse(presentation.accept(token: invalidated.id, mode: .hybrid, contextID: contextID))
        XCTAssertFalse(presentation.fail(token: invalidated.id, mode: .hybrid, contextID: contextID))
        XCTAssertNil(presentation.pending)
        XCTAssertNil(presentation.accepted)
    }

    func testCurrentFailureClearsAcceptedReceipt() {
        let contextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        let first = presentation.begin(query: "first", mode: .video, contextID: contextID)!
        XCTAssertTrue(presentation.accept(token: first.id, mode: .video, contextID: contextID))
        let current = presentation.begin(query: "second", mode: .video, contextID: contextID)!

        XCTAssertTrue(presentation.fail(token: current.id, mode: .video, contextID: contextID))
        XCTAssertNil(presentation.pending)
        XCTAssertNil(presentation.accepted)
    }

    func testPendingPreservesPreviousAcceptedContext() {
        let priorContextID = UUID()
        let currentContextID = UUID()
        var presentation = DiscoveryQueryPresentation()
        let prior = presentation.begin(query: "prior", mode: .dense, contextID: priorContextID)!
        XCTAssertTrue(presentation.accept(token: prior.id, mode: .dense, contextID: priorContextID))

        let pending = presentation.begin(query: "current", mode: .hybrid, contextID: currentContextID)!

        XCTAssertEqual(presentation.pending, pending)
        XCTAssertEqual(presentation.accepted, prior)
        XCTAssertEqual(presentation.accepted?.contextID, priorContextID)
    }
}
