import AppKit
import SwiftUI

enum PersonalSelectionIndicatorStyle: Equatable, Sendable {
    case cornerBadge
    case trailingCheckmark
}

enum PersonalSelectableSurfaceStyle: Sendable {
    static func borderLineWidth(isSelected: Bool, isFocused: Bool, increaseContrast: Bool) -> CGFloat {
        if isSelected {
            return increaseContrast ? 3 : 2
        }
        return increaseContrast ? 1.5 : 1
    }

    static func focusRingLineWidth(isFocused: Bool, increaseContrast: Bool) -> CGFloat {
        guard isFocused else { return 0 }
        return increaseContrast ? 3.5 : 2.5
    }
}

enum PersonalKeyboardScrubberNavigation: Sendable {
    static func delta(for direction: MoveCommandDirection) -> Int? {
        switch direction {
        case .left:
            return -1
        case .right:
            return 1
        default:
            return nil
        }
    }

    static func nextIndex(current: Int?, direction: MoveCommandDirection, count: Int) -> Int? {
        guard let delta = delta(for: direction) else { return nil }
        return ResearchFocusPresentation.steppedSampleIndex(current: current ?? 0, delta: delta, count: count)
    }
}

struct PersonalSourceStatusPresentation: Equatable, Sendable {
    let symbolName: String
    let label: String
    let accessibilityDescription: String
    let isIndexed: Bool

    static func describe(indexState: String) -> PersonalSourceStatusPresentation {
        let trimmed = indexState.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed == "INDEXED" {
            return PersonalSourceStatusPresentation(
                symbolName: "checkmark.circle.fill",
                label: "INDEXED",
                accessibilityDescription: "Indexed",
                isIndexed: true
            )
        }
        let resolvedLabel = trimmed.isEmpty ? "EXCLUDED" : trimmed
        return PersonalSourceStatusPresentation(
            symbolName: "exclamationmark.triangle.fill",
            label: resolvedLabel,
            accessibilityDescription: "\(resolvedLabel), excluded from index",
            isIndexed: false
        )
    }
}

struct PersonalSourceStatusBadge: View {
    let indexState: String

    @Environment(\.colorSchemeContrast) private var colorSchemeContrast
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency

    private var presentation: PersonalSourceStatusPresentation {
        PersonalSourceStatusPresentation.describe(indexState: indexState)
    }

    private var borderOpacity: Double {
        colorSchemeContrast == .increased ? 0.9 : 0.45
    }

    private var fillColor: Color {
        if reduceTransparency {
            return Color(nsColor: .controlBackgroundColor)
        }
        return presentation.isIndexed ? Color.accentColor.opacity(0.14) : Color.secondary.opacity(0.14)
    }

    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: presentation.symbolName)
                .font(.caption2.weight(.semibold))
                .accessibilityHidden(true)
            Text(presentation.label)
                .font(.caption2.weight(.semibold))
                .lineLimit(1)
        }
        .foregroundStyle(presentation.isIndexed ? Color.accentColor : Color.primary)
        .padding(.horizontal, 7)
        .padding(.vertical, 3)
        .background(fillColor, in: Capsule())
        .overlay(
            Capsule()
                .stroke(
                    presentation.isIndexed
                        ? Color.accentColor.opacity(borderOpacity)
                        : Color.secondary.opacity(borderOpacity),
                    lineWidth: colorSchemeContrast == .increased ? 1.5 : 1
                )
        )
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(presentation.accessibilityDescription)
    }
}

struct PersonalSelectableSurfaceModifier<FocusValue: Hashable>: ViewModifier {
    let isSelected: Bool
    let focus: FocusState<FocusValue?>.Binding
    let focusValue: FocusValue
    let cornerRadius: CGFloat
    let baseFill: Color
    let selectedFill: Color
    let indicatorStyle: PersonalSelectionIndicatorStyle

    @Environment(\.colorSchemeContrast) private var colorSchemeContrast
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency

    private var isFocused: Bool {
        focus.wrappedValue == focusValue
    }

    private var increaseContrast: Bool {
        colorSchemeContrast == .increased
    }

    private var shape: RoundedRectangle {
        RoundedRectangle(cornerRadius: cornerRadius)
    }

    private var borderColor: Color {
        if isSelected {
            return Color.accentColor
        }
        return Color.secondary.opacity(increaseContrast ? 0.65 : 0.28)
    }

    private var badgeFillColor: Color {
        reduceTransparency ? Color(nsColor: .windowBackgroundColor) : Color(nsColor: .controlBackgroundColor)
    }

    func body(content: Content) -> some View {
        content
            .background(isSelected ? selectedFill : baseFill, in: shape)
            .overlay(
                shape
                    .stroke(
                        borderColor,
                        lineWidth: PersonalSelectableSurfaceStyle.borderLineWidth(
                            isSelected: isSelected,
                            isFocused: isFocused,
                            increaseContrast: increaseContrast
                        )
                    )
                    .allowsHitTesting(false)
            )
            .overlay(alignment: indicatorStyle == .cornerBadge ? .topTrailing : .trailing) {
                if isSelected {
                    selectionIndicator
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                }
            }
            .overlay(
                shape
                    .stroke(
                        isFocused ? Color.accentColor : Color.clear,
                        lineWidth: PersonalSelectableSurfaceStyle.focusRingLineWidth(
                            isFocused: isFocused,
                            increaseContrast: increaseContrast
                        )
                    )
                    .padding(-2)
                    .allowsHitTesting(false)
            )
            .focusEffectDisabled()
            .focused(focus, equals: Optional(focusValue))
            .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    @ViewBuilder
    private var selectionIndicator: some View {
        switch indicatorStyle {
        case .cornerBadge:
            Image(systemName: "checkmark.circle.fill")
                .font(.caption.weight(.bold))
                .foregroundStyle(Color.accentColor)
                .padding(2)
                .background(badgeFillColor, in: Circle())
                .overlay(
                    Circle()
                        .stroke(Color.accentColor.opacity(increaseContrast ? 1.0 : 0.7), lineWidth: 1)
                )
                .padding(5)
        case .trailingCheckmark:
            Image(systemName: "checkmark")
                .font(.caption2.weight(.bold))
                .foregroundStyle(Color.accentColor)
                .padding(.trailing, 7)
        }
    }
}

extension View {
    func personalSelectableSurface<FocusValue: Hashable>(
        isSelected: Bool,
        focus: FocusState<FocusValue?>.Binding,
        focusValue: FocusValue,
        cornerRadius: CGFloat = 8,
        baseFill: Color = .clear,
        selectedFill: Color = Color.accentColor.opacity(0.14),
        indicatorStyle: PersonalSelectionIndicatorStyle = .cornerBadge
    ) -> some View {
        modifier(
            PersonalSelectableSurfaceModifier(
                isSelected: isSelected,
                focus: focus,
                focusValue: focusValue,
                cornerRadius: cornerRadius,
                baseFill: baseFill,
                selectedFill: selectedFill,
                indicatorStyle: indicatorStyle
            )
        )
    }
}

struct PersonalKeyboardSampleScrubber<Content: View>: View {
    let itemCount: Int
    let selectedIndex: Int?
    let accessibilityLabel: String
    let onFocusChange: (Bool) -> Void
    let onStep: (Int) -> Void
    private let content: Content

    @FocusState private var isScrubberFocused: Bool
    @Environment(\.colorSchemeContrast) private var colorSchemeContrast

    init(
        itemCount: Int,
        selectedIndex: Int?,
        accessibilityLabel: String,
        onFocusChange: @escaping (Bool) -> Void = { _ in },
        onStep: @escaping (Int) -> Void,
        @ViewBuilder content: () -> Content
    ) {
        self.itemCount = itemCount
        self.selectedIndex = selectedIndex
        self.accessibilityLabel = accessibilityLabel
        self.onFocusChange = onFocusChange
        self.onStep = onStep
        self.content = content()
    }

    var body: some View {
        content
            .focusable(itemCount > 0)
            .focused($isScrubberFocused)
            .focusEffectDisabled()
            .overlay(
                RoundedRectangle(cornerRadius: 9)
                    .stroke(
                        isScrubberFocused ? Color.accentColor : Color.clear,
                        lineWidth: PersonalSelectableSurfaceStyle.focusRingLineWidth(
                            isFocused: isScrubberFocused,
                            increaseContrast: colorSchemeContrast == .increased
                        )
                    )
                    .padding(-2)
                    .allowsHitTesting(false)
            )
            .onChange(of: isScrubberFocused) { _, focused in
                onFocusChange(focused)
            }
            .onMoveCommand { direction in
                guard let nextIndex = PersonalKeyboardScrubberNavigation.nextIndex(
                    current: selectedIndex,
                    direction: direction,
                    count: itemCount
                ) else { return }
                onStep(nextIndex)
            }
            .accessibilityElement(children: .contain)
            .accessibilityLabel(accessibilityLabel)
            .accessibilityHint("Use Left and Right arrow keys to scrub samples")
    }
}
