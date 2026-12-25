import SwiftUI
import XCTest
@testable import VIPDesktop

final class PersonalAccessibilityControlsTests: XCTestCase {
    func testKeyboardScrubberMapsOnlyHorizontalDirections() {
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.delta(for: .left), -1)
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.delta(for: .right), 1)
        XCTAssertNil(PersonalKeyboardScrubberNavigation.delta(for: .up))
        XCTAssertNil(PersonalKeyboardScrubberNavigation.delta(for: .down))
    }

    func testKeyboardScrubberStepsAndClampsUsingResearchFocusPresentation() {
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.nextIndex(current: nil, direction: .right, count: 3), 1)
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.nextIndex(current: nil, direction: .left, count: 3), 0)
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.nextIndex(current: 1, direction: .left, count: 3), 0)
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.nextIndex(current: 1, direction: .right, count: 3), 2)
        XCTAssertEqual(PersonalKeyboardScrubberNavigation.nextIndex(current: 2, direction: .right, count: 3), 2)
        XCTAssertNil(PersonalKeyboardScrubberNavigation.nextIndex(current: 0, direction: .right, count: 0))
        XCTAssertNil(PersonalKeyboardScrubberNavigation.nextIndex(current: 5, direction: .left, count: 3))
        XCTAssertNil(PersonalKeyboardScrubberNavigation.nextIndex(current: 1, direction: .up, count: 3))
    }

    func testSelectableSurfacePreservesVisibleBordersAndScalesForContrast() {
        XCTAssertGreaterThanOrEqual(
            PersonalSelectableSurfaceStyle.borderLineWidth(isSelected: false, isFocused: false, increaseContrast: false),
            1
        )
        XCTAssertGreaterThan(
            PersonalSelectableSurfaceStyle.borderLineWidth(isSelected: true, isFocused: false, increaseContrast: false),
            PersonalSelectableSurfaceStyle.borderLineWidth(isSelected: false, isFocused: false, increaseContrast: false)
        )
        XCTAssertGreaterThan(
            PersonalSelectableSurfaceStyle.borderLineWidth(isSelected: true, isFocused: false, increaseContrast: true),
            PersonalSelectableSurfaceStyle.borderLineWidth(isSelected: true, isFocused: false, increaseContrast: false)
        )
        XCTAssertEqual(
            PersonalSelectableSurfaceStyle.focusRingLineWidth(isFocused: false, increaseContrast: false),
            0
        )
        XCTAssertGreaterThan(
            PersonalSelectableSurfaceStyle.focusRingLineWidth(isFocused: true, increaseContrast: false),
            0
        )
        XCTAssertGreaterThan(
            PersonalSelectableSurfaceStyle.focusRingLineWidth(isFocused: true, increaseContrast: true),
            PersonalSelectableSurfaceStyle.focusRingLineWidth(isFocused: true, increaseContrast: false)
        )
    }

    func testSourceStatusPresentationDescribesIndexedAndExcludedStates() {
        let indexed = PersonalSourceStatusPresentation.describe(indexState: "INDEXED")
        XCTAssertTrue(indexed.isIndexed)
        XCTAssertEqual(indexed.label, "INDEXED")
        XCTAssertEqual(indexed.symbolName, "checkmark.circle.fill")

        let excluded = PersonalSourceStatusPresentation.describe(indexState: "EXCLUDED")
        XCTAssertFalse(excluded.isIndexed)
        XCTAssertEqual(excluded.label, "EXCLUDED")
        XCTAssertEqual(excluded.symbolName, "exclamationmark.triangle.fill")
        XCTAssertTrue(excluded.accessibilityDescription.contains("EXCLUDED"))

        let unreadable = PersonalSourceStatusPresentation.describe(indexState: "UNREADABLE")
        XCTAssertFalse(unreadable.isIndexed)
        XCTAssertEqual(unreadable.label, "UNREADABLE")
        XCTAssertTrue(unreadable.accessibilityDescription.contains("UNREADABLE"))

        let blank = PersonalSourceStatusPresentation.describe(indexState: "  ")
        XCTAssertFalse(blank.isIndexed)
        XCTAssertEqual(blank.label, "EXCLUDED")
    }
}
