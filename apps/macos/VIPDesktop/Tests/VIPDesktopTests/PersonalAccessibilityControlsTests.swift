import SwiftUI
import XCTest
@testable import VIPDesktop

final class PersonalAccessibilityControlsTests: XCTestCase {
    func testKeyboardScrubberStepDeltaHandlesHorizontalArrowsOnly() {
        XCTAssertEqual(PersonalKeyboardSampleScrubberLogic.stepDelta(for: .left), -1)
        XCTAssertEqual(PersonalKeyboardSampleScrubberLogic.stepDelta(for: .right), 1)
        XCTAssertNil(PersonalKeyboardSampleScrubberLogic.stepDelta(for: .up))
        XCTAssertNil(PersonalKeyboardSampleScrubberLogic.stepDelta(for: .down))
    }

    func testKeyboardScrubberSteppedIndexClampsWithinBoundsAndRejectsInvalidInput() {
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 0, direction: .left, count: 3),
            0
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 0, direction: .right, count: 3),
            1
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 2, direction: .right, count: 3),
            2
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 2, direction: .left, count: 3),
            1
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 1, direction: .up, count: 3)
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 0, direction: .right, count: 0)
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.steppedIndex(current: 5, direction: .left, count: 3)
        )
    }

    func testActiveSampleIndexPrefersFocusThenSelectionThenHoverThenFirst() {
        let ids = ["sample-0", "sample-1", "sample-2"]

        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
                sampleIDs: ids,
                focusedID: "sample-2",
                selectedID: "sample-1",
                hoveredID: "sample-0"
            ),
            2
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
                sampleIDs: ids,
                focusedID: "stale",
                selectedID: "sample-1",
                hoveredID: "sample-0"
            ),
            1
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
                sampleIDs: ids,
                focusedID: nil,
                selectedID: nil,
                hoveredID: "sample-2"
            ),
            2
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
                sampleIDs: ids,
                focusedID: nil,
                selectedID: nil,
                hoveredID: nil
            ),
            0
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.activeSampleIndex(
                sampleIDs: [],
                focusedID: "sample-0",
                selectedID: "sample-0",
                hoveredID: "sample-0"
            )
        )
    }

    func testSelectableSurfaceStyleProvidesNonColorSelectionAndFocusIndicators() {
        let unselected = PersonalSelectableSurfaceStyle.resolve(
            .init(
                isSelected: false,
                isFocused: false,
                increasedContrast: false,
                reduceTransparency: false
            )
        )
        XCTAssertEqual(unselected.borderWidth, 1)
        XCTAssertEqual(unselected.focusRingWidth, 0)
        XCTAssertFalse(unselected.showsCheckmarkBadge)
        XCTAssertFalse(unselected.addsSelectedTrait)
        XCTAssertTrue(unselected.preservesVisibleBorder)

        let selectedFocused = PersonalSelectableSurfaceStyle.resolve(
            .init(
                isSelected: true,
                isFocused: true,
                increasedContrast: false,
                reduceTransparency: false
            )
        )
        XCTAssertEqual(selectedFocused.borderWidth, 2)
        XCTAssertGreaterThan(selectedFocused.borderWidth, unselected.borderWidth)
        XCTAssertEqual(selectedFocused.focusRingWidth, 2.5)
        XCTAssertTrue(selectedFocused.showsCheckmarkBadge)
        XCTAssertTrue(selectedFocused.addsSelectedTrait)
        XCTAssertTrue(selectedFocused.preservesVisibleBorder)

        let highContrastOpaque = PersonalSelectableSurfaceStyle.resolve(
            .init(
                isSelected: true,
                isFocused: true,
                increasedContrast: true,
                reduceTransparency: true
            )
        )
        XCTAssertEqual(highContrastOpaque.borderWidth, 2.5)
        XCTAssertEqual(highContrastOpaque.focusRingWidth, 3)
        XCTAssertTrue(highContrastOpaque.usesOpaqueBackground)
        XCTAssertTrue(highContrastOpaque.preservesVisibleBorder)
    }

    func testSourceStatusPresentationFormatsIndexedAndExcludedStates() {
        let indexed = PersonalSourceStatusPresentation.make(indexState: "INDEXED")
        XCTAssertTrue(indexed.isIndexed)
        XCTAssertEqual(indexed.iconName, "checkmark.circle.fill")
        XCTAssertEqual(indexed.labelText, "INDEXED")

        let excluded = PersonalSourceStatusPresentation.make(indexState: "EXCLUDED")
        XCTAssertFalse(excluded.isIndexed)
        XCTAssertEqual(excluded.iconName, "exclamationmark.triangle.fill")
        XCTAssertEqual(excluded.labelText, "EXCLUDED")
        XCTAssertTrue(excluded.accessibilityDescription.contains("EXCLUDED"))

        let unreadable = PersonalSourceStatusPresentation.make(indexState: "UNREADABLE")
        XCTAssertFalse(unreadable.isIndexed)
        XCTAssertEqual(unreadable.labelText, "UNREADABLE")
        XCTAssertTrue(unreadable.accessibilityDescription.contains("UNREADABLE"))

        let emptyFallback = PersonalSourceStatusPresentation.make(indexState: "   ")
        XCTAssertFalse(emptyFallback.isIndexed)
        XCTAssertEqual(emptyFallback.labelText, "EXCLUDED")
    }

    func testCardsKeyboardScrubberStepsAndClampsSampleIDs() {
        let sampleIDs = ["win-0", "win-1", "win-2"]

        XCTAssertEqual(PersonalKeyboardSampleScrubberLogic.cardScrubIndex(sampleIDs: sampleIDs, scrubID: nil), 0)
        XCTAssertEqual(PersonalKeyboardSampleScrubberLogic.cardScrubIndex(sampleIDs: sampleIDs, scrubID: "win-1"), 1)
        XCTAssertEqual(PersonalKeyboardSampleScrubberLogic.cardScrubIndex(sampleIDs: sampleIDs, scrubID: "stale"), 0)

        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedCardSampleID(
                sampleIDs: sampleIDs,
                currentScrubID: nil,
                direction: .right
            ),
            "win-1"
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedCardSampleID(
                sampleIDs: sampleIDs,
                currentScrubID: "win-1",
                direction: .left
            ),
            "win-0"
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.steppedCardSampleID(
                sampleIDs: sampleIDs,
                currentScrubID: "win-2",
                direction: .right
            ),
            "win-2"
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.steppedCardSampleID(
                sampleIDs: sampleIDs,
                currentScrubID: "win-1",
                direction: .up
            )
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.steppedCardSampleID(
                sampleIDs: [],
                currentScrubID: nil,
                direction: .right
            )
        )
    }

    func testEvidenceDrawerInfoCardSemanticsAreReadOnlyWithoutButtonTrait() {
        let cards = VIPEvidenceDrawerPanel.infoCardSemantics(
            environmentLabel: "LOCAL · SYNTHETIC",
            activeSelectionLabel: "cand-42",
            statusSummary: "Ready · EXPORT: FALSE"
        )

        XCTAssertEqual(cards.count, 3)
        XCTAssertEqual(cards.map(\.title), [
            "Environment Provenance",
            "Active Selection Continuity",
            "Process & Authority State",
        ])
        for card in cards {
            XCTAssertFalse(card.isInteractive)
            XCTAssertFalse(card.exposesButtonTrait)
            XCTAssertTrue(card.combinesAccessibilityChildren)
            XCTAssertEqual(card.accessibilitySummary, "\(card.title). \(card.subtitle)")
        }
    }
}
