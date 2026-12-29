import AppKit
import SwiftUI

enum PersonalSelectionBadgeStyle: Equatable, Sendable {
    case topTrailing
    case inlineTrailing
    case none
}

struct PersonalSelectableSurfaceStyle: Equatable, Sendable {
    struct Input: Equatable, Sendable {
        let isSelected: Bool
        let isFocused: Bool
        let increasedContrast: Bool
        let reduceTransparency: Bool
        var badgeStyle: PersonalSelectionBadgeStyle = .topTrailing
    }

    let borderWidth: CGFloat
    let focusRingWidth: CGFloat
    let showsCheckmarkBadge: Bool
    let preservesVisibleBorder: Bool
    let addsSelectedTrait: Bool
    let usesOpaqueBackground: Bool

    static func resolve(_ input: Input) -> PersonalSelectableSurfaceStyle {
        let baseBorder: CGFloat = input.isSelected ? 2 : 1
        let borderWidth: CGFloat = input.increasedContrast ? baseBorder + 0.5 : baseBorder
        let focusRingWidth: CGFloat = input.isFocused ? (input.increasedContrast ? 3 : 2.5) : 0
        return PersonalSelectableSurfaceStyle(
            borderWidth: borderWidth,
            focusRingWidth: focusRingWidth,
            showsCheckmarkBadge: input.isSelected && input.badgeStyle != .none,
            preservesVisibleBorder: true,
            addsSelectedTrait: input.isSelected,
            usesOpaqueBackground: input.reduceTransparency
        )
    }
}

struct PersonalSelectableSurfaceModifier<FocusValue: Hashable>: ViewModifier {
    let isSelected: Bool
    let focusValue: FocusValue
    var focused: FocusState<FocusValue?>.Binding
    var cornerRadius: CGFloat = 8
    var badgeStyle: PersonalSelectionBadgeStyle = .topTrailing
    var selectionBadgeText: String? = nil
    var unselectedFill: Color = Color.secondary.opacity(0.06)
    var selectedFill: Color = Color.accentColor.opacity(0.14)

    @Environment(\.colorSchemeContrast) private var colorSchemeContrast
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency

    private var isFocused: Bool {
        focused.wrappedValue == focusValue
    }

    private var increasedContrast: Bool {
        colorSchemeContrast == .increased
    }

    private var style: PersonalSelectableSurfaceStyle {
        PersonalSelectableSurfaceStyle.resolve(
            .init(
                isSelected: isSelected,
                isFocused: isFocused,
                increasedContrast: increasedContrast,
                reduceTransparency: reduceTransparency,
                badgeStyle: badgeStyle
            )
        )
    }

    private var fillColor: Color {
        if style.usesOpaqueBackground {
            return isSelected ? Color(nsColor: .selectedContentBackgroundColor).opacity(0.22) : Color(nsColor: .controlBackgroundColor)
        }
        return isSelected ? selectedFill : unselectedFill
    }

    private var borderColor: Color {
        if isSelected {
            return Color.accentColor
        }
        return Color.secondary.opacity(increasedContrast ? 0.72 : 0.32)
    }

    private var focusRingColor: Color {
        Color(nsColor: .keyboardFocusIndicatorColor)
    }

    func body(content: Content) -> some View {
        surfaceBody(content)
            .background(fillColor, in: RoundedRectangle(cornerRadius: cornerRadius))
            .overlay {
                RoundedRectangle(cornerRadius: cornerRadius)
                    .strokeBorder(borderColor, lineWidth: style.borderWidth)
            }
            .overlay {
                if style.focusRingWidth > 0 {
                    ZStack {
                        RoundedRectangle(cornerRadius: cornerRadius)
                            .strokeBorder(Color(nsColor: .windowBackgroundColor), lineWidth: style.focusRingWidth + 1.5)
                        RoundedRectangle(cornerRadius: cornerRadius)
                            .strokeBorder(focusRingColor, lineWidth: style.focusRingWidth)
                    }
                    .allowsHitTesting(false)
                }
            }
            .focused(focused, equals: focusValue)
            .accessibilityAddTraits(style.addsSelectedTrait ? .isSelected : [])
    }

    @ViewBuilder
    private func surfaceBody(_ content: Content) -> some View {
        switch badgeStyle {
        case .inlineTrailing:
            content
                .padding(.trailing, style.showsCheckmarkBadge ? 24 : 0)
                .overlay(alignment: .trailing) {
                    if style.showsCheckmarkBadge {
                        selectionBadge
                            .padding(.trailing, 6)
                            .allowsHitTesting(false)
                    }
                }
        case .topTrailing:
            content.overlay(alignment: .topTrailing) {
                if style.showsCheckmarkBadge {
                    selectionBadge
                        .padding(6)
                        .allowsHitTesting(false)
                }
            }
        case .none:
            content
        }
    }

    private var selectionBadge: some View {
        HStack(spacing: 3) {
            Image(systemName: "checkmark.circle.fill")
                .font(.caption2.weight(.semibold))
            if let selectionBadgeText, !selectionBadgeText.isEmpty {
                Text(selectionBadgeText)
                    .font(.caption2.weight(.semibold))
            }
        }
        .foregroundStyle(Color.accentColor)
        .padding(.horizontal, selectionBadgeText == nil ? 3 : 6)
        .padding(.vertical, 2)
        .background(Color(nsColor: .windowBackgroundColor).opacity(0.92), in: Capsule())
        .overlay(Capsule().strokeBorder(Color.accentColor.opacity(0.7), lineWidth: 1))
        .accessibilityHidden(true)
    }
}

struct PersonalKeyboardFocusRingStyle: Equatable, Sendable {
    let focusRingWidth: CGFloat
    let showsFocusRing: Bool

    static func resolve(isFocused: Bool, increasedContrast: Bool) -> PersonalKeyboardFocusRingStyle {
        let width: CGFloat = isFocused ? (increasedContrast ? 3 : 2.5) : 0
        return PersonalKeyboardFocusRingStyle(
            focusRingWidth: width,
            showsFocusRing: width > 0
        )
    }
}

struct PersonalKeyboardFocusRingModifier: ViewModifier {
    var cornerRadius: CGFloat = 8

    @FocusState private var isFocused: Bool
    @Environment(\.colorSchemeContrast) private var colorSchemeContrast

    private var style: PersonalKeyboardFocusRingStyle {
        PersonalKeyboardFocusRingStyle.resolve(
            isFocused: isFocused,
            increasedContrast: colorSchemeContrast == .increased
        )
    }

    func body(content: Content) -> some View {
        content
            .overlay {
                if style.showsFocusRing {
                    ZStack {
                        RoundedRectangle(cornerRadius: cornerRadius)
                            .strokeBorder(Color(nsColor: .windowBackgroundColor), lineWidth: style.focusRingWidth + 1.5)
                        RoundedRectangle(cornerRadius: cornerRadius)
                            .strokeBorder(Color(nsColor: .keyboardFocusIndicatorColor), lineWidth: style.focusRingWidth)
                    }
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                }
            }
            .focused($isFocused)
    }
}

extension View {
    func personalKeyboardFocusRing(cornerRadius: CGFloat = 8) -> some View {
        modifier(PersonalKeyboardFocusRingModifier(cornerRadius: cornerRadius))
    }

    func personalSelectableSurface<FocusValue: Hashable>(
        isSelected: Bool,
        focusValue: FocusValue,
        focused: FocusState<FocusValue?>.Binding,
        cornerRadius: CGFloat = 8,
        badgeStyle: PersonalSelectionBadgeStyle = .topTrailing,
        selectionBadgeText: String? = nil,
        unselectedFill: Color = Color.secondary.opacity(0.06),
        selectedFill: Color = Color.accentColor.opacity(0.14)
    ) -> some View {
        modifier(
            PersonalSelectableSurfaceModifier(
                isSelected: isSelected,
                focusValue: focusValue,
                focused: focused,
                cornerRadius: cornerRadius,
                badgeStyle: badgeStyle,
                selectionBadgeText: selectionBadgeText,
                unselectedFill: unselectedFill,
                selectedFill: selectedFill
            )
        )
    }
}

enum PersonalKeyboardSampleScrubberLogic {
    static func stepDelta(for direction: MoveCommandDirection) -> Int? {
        switch direction {
        case .left:
            return -1
        case .right:
            return 1
        default:
            return nil
        }
    }

    static func steppedIndex(current: Int, direction: MoveCommandDirection, count: Int) -> Int? {
        guard let delta = stepDelta(for: direction) else { return nil }
        return ResearchFocusPresentation.steppedSampleIndex(current: current, delta: delta, count: count)
    }

    static func activeSampleIndex(
        sampleIDs: [String],
        focusedID: String?,
        selectedID: String?,
        hoveredID: String?
    ) -> Int? {
        guard !sampleIDs.isEmpty else { return nil }
        if let focusedID, let index = sampleIDs.firstIndex(of: focusedID) {
            return index
        }
        if let selectedID, let index = sampleIDs.firstIndex(of: selectedID) {
            return index
        }
        if let hoveredID, let index = sampleIDs.firstIndex(of: hoveredID) {
            return index
        }
        return 0
    }

    static func cardScrubActiveIndex(
        sampleIDs: [String],
        scrubID: String?,
        focusedID: String?,
        selectedID: String?,
        hoveredID: String?
    ) -> Int? {
        guard !sampleIDs.isEmpty else { return nil }
        if let scrubID, let index = sampleIDs.firstIndex(of: scrubID) {
            return index
        }
        return activeSampleIndex(
            sampleIDs: sampleIDs,
            focusedID: focusedID,
            selectedID: selectedID,
            hoveredID: hoveredID
        )
    }
}

struct PersonalKeyboardSampleScrubber<Content: View>: View {
    let sampleCount: Int
    let activeIndex: Int
    let accessibilityLabel: String
    let onStepIndex: (Int) -> Void
    let onFocusActivate: (() -> Void)?
    private let content: Content

    @FocusState private var isContainerFocused: Bool
    @Environment(\.colorSchemeContrast) private var colorSchemeContrast

    init(
        sampleCount: Int,
        activeIndex: Int,
        accessibilityLabel: String,
        onStepIndex: @escaping (Int) -> Void,
        onFocusActivate: (() -> Void)? = nil,
        @ViewBuilder content: () -> Content
    ) {
        self.sampleCount = sampleCount
        self.activeIndex = activeIndex
        self.accessibilityLabel = accessibilityLabel
        self.onStepIndex = onStepIndex
        self.onFocusActivate = onFocusActivate
        self.content = content()
    }

    private var focusRingWidth: CGFloat {
        colorSchemeContrast == .increased ? 3 : 2.5
    }

    var body: some View {
        content
            .padding(2)
            .overlay {
                if isContainerFocused {
                    RoundedRectangle(cornerRadius: 8)
                        .strokeBorder(Color(nsColor: .keyboardFocusIndicatorColor), lineWidth: focusRingWidth)
                        .allowsHitTesting(false)
                }
            }
            .focusable()
            .focused($isContainerFocused)
            .onChange(of: isContainerFocused) { _, focused in
                if focused {
                    onFocusActivate?()
                }
            }
            .onMoveCommand { direction in
                guard let nextIndex = PersonalKeyboardSampleScrubberLogic.steppedIndex(
                    current: activeIndex,
                    direction: direction,
                    count: sampleCount
                ) else { return }
                onStepIndex(nextIndex)
            }
            .accessibilityLabel(accessibilityLabel)
            .accessibilityHint("Use Left and Right arrow keys to step through cached samples.")
    }
}

struct PersonalSourceStatusPresentation: Equatable, Sendable {
    let iconName: String
    let labelText: String
    let isIndexed: Bool
    let accessibilityDescription: String

    static func make(indexState: String) -> PersonalSourceStatusPresentation {
        let trimmed = indexState.trimmingCharacters(in: .whitespacesAndNewlines)
        let normalized = trimmed.isEmpty ? "EXCLUDED" : trimmed
        if normalized == "INDEXED" {
            return PersonalSourceStatusPresentation(
                iconName: "checkmark.circle.fill",
                labelText: normalized,
                isIndexed: true,
                accessibilityDescription: "Indexed"
            )
        }
        return PersonalSourceStatusPresentation(
            iconName: "exclamationmark.triangle.fill",
            labelText: normalized,
            isIndexed: false,
            accessibilityDescription: "Excluded from index, status \(normalized)"
        )
    }
}

struct PersonalSourceStatusBadge: View {
    let indexState: String

    @Environment(\.colorSchemeContrast) private var colorSchemeContrast
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency

    private var presentation: PersonalSourceStatusPresentation {
        PersonalSourceStatusPresentation.make(indexState: indexState)
    }

    private var tintColor: Color {
        presentation.isIndexed ? Color.accentColor : Color.orange
    }

    private var backgroundFill: Color {
        if reduceTransparency {
            return Color(nsColor: .controlBackgroundColor)
        }
        return tintColor.opacity(colorSchemeContrast == .increased ? 0.22 : 0.14)
    }

    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: presentation.iconName)
                .font(.caption2.weight(.semibold))
            Text(presentation.labelText)
                .font(.caption2.weight(.semibold))
                .lineLimit(1)
        }
        .foregroundStyle(presentation.isIndexed ? Color.primary : tintColor)
        .padding(.horizontal, 6)
        .padding(.vertical, 3)
        .background(backgroundFill, in: Capsule())
        .overlay(
            Capsule().strokeBorder(
                tintColor.opacity(colorSchemeContrast == .increased ? 0.9 : 0.55),
                lineWidth: colorSchemeContrast == .increased ? 1.5 : 1
            )
        )
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(presentation.accessibilityDescription)
    }
}
