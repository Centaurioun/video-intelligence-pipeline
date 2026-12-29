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

    func testKeyboardFocusRingStyleResolvesStandardAndIncreasedContrast() {
        let unfocused = PersonalKeyboardFocusRingStyle.resolve(isFocused: false, increasedContrast: false)
        XCTAssertFalse(unfocused.showsFocusRing)
        XCTAssertEqual(unfocused.focusRingWidth, 0)

        let unfocusedHighContrast = PersonalKeyboardFocusRingStyle.resolve(isFocused: false, increasedContrast: true)
        XCTAssertFalse(unfocusedHighContrast.showsFocusRing)
        XCTAssertEqual(unfocusedHighContrast.focusRingWidth, 0)

        let focused = PersonalKeyboardFocusRingStyle.resolve(isFocused: true, increasedContrast: false)
        XCTAssertTrue(focused.showsFocusRing)
        XCTAssertEqual(focused.focusRingWidth, 2.5)

        let focusedHighContrast = PersonalKeyboardFocusRingStyle.resolve(isFocused: true, increasedContrast: true)
        XCTAssertTrue(focusedHighContrast.showsFocusRing)
        XCTAssertEqual(focusedHighContrast.focusRingWidth, 3)
        XCTAssertGreaterThan(focusedHighContrast.focusRingWidth, focused.focusRingWidth)
    }

    func testCardScrubActiveIndexPrefersActiveScrubIDBeforeFallback() {
        let ids = ["window-0", "window-1", "window-2"]

        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.cardScrubActiveIndex(
                sampleIDs: ids,
                scrubID: "window-2",
                focusedID: "window-1",
                selectedID: "window-0",
                hoveredID: "window-0"
            ),
            2
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.cardScrubActiveIndex(
                sampleIDs: ids,
                scrubID: "stale-id",
                focusedID: "window-1",
                selectedID: "window-0",
                hoveredID: nil
            ),
            1
        )
        XCTAssertEqual(
            PersonalKeyboardSampleScrubberLogic.cardScrubActiveIndex(
                sampleIDs: ids,
                scrubID: nil,
                focusedID: nil,
                selectedID: nil,
                hoveredID: nil
            ),
            0
        )
        XCTAssertNil(
            PersonalKeyboardSampleScrubberLogic.cardScrubActiveIndex(
                sampleIDs: [],
                scrubID: "window-0",
                focusedID: "window-0",
                selectedID: "window-0",
                hoveredID: "window-0"
            )
        )
    }

    func testEvidenceDrawerAccessibilityStateIsolatesBackgroundAndKeepsProvenanceReadOnly() {
        let closed = VIPEvidenceDrawerAccessibilityState.resolve(isOpen: false)
        XCTAssertFalse(closed.isBackgroundAccessibilityHidden)
        XCTAssertTrue(closed.isBackgroundHitTestingEnabled)
        XCTAssertFalse(closed.showsDismissScrim)
        XCTAssertEqual(closed.dismissScrimLabel, "Dismiss evidence drawer")
        XCTAssertFalse(closed.provenanceCardsAreInteractive)

        let open = VIPEvidenceDrawerAccessibilityState.resolve(isOpen: true)
        XCTAssertTrue(open.isBackgroundAccessibilityHidden)
        XCTAssertFalse(open.isBackgroundHitTestingEnabled)
        XCTAssertTrue(open.showsDismissScrim)
        XCTAssertEqual(open.dismissScrimLabel, "Dismiss evidence drawer")
        XCTAssertFalse(open.provenanceCardsAreInteractive)
    }
}
