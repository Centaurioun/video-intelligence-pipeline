import SwiftUI

// MARK: - Status Pill (Figma Nodes 11:41 info & 11:44 warning)

enum VIPStatusPillTone: String, Equatable, Hashable, Sendable {
    case info
    case warning
}

struct VIPStatusPillStyle: Equatable, Sendable {
    let tone: VIPStatusPillTone
    let background: VIPColorToken
    let foreground: VIPColorToken
    let cornerRadius: Double
    let verticalPadding: Double
    let horizontalPadding: Double
    let minHeight: Double
    let dotDiameter: Double
    let spacing: Double
    let typography: VIPTypographyToken

    static func resolve(tone: VIPStatusPillTone) -> VIPStatusPillStyle {
        let isWarning = tone == .warning
        return VIPStatusPillStyle(
            tone: tone,
            background: isWarning ? VIPThemeColors.warningSurface : VIPThemeColors.accentSurface,
            foreground: isWarning ? VIPThemeColors.warningForeground : VIPThemeColors.accentForeground,
            cornerRadius: VIPSpacingTokens.controlCornerRadius,
            verticalPadding: 8,
            horizontalPadding: 12,
            minHeight: 29,
            dotDiameter: 7,
            spacing: VIPSpacingTokens.componentGap,
            typography: VIPTypographyScale.statusPill
        )
    }
}

struct VIPStatusPill: View {
    let label: String
    let tone: VIPStatusPillTone

    private var style: VIPStatusPillStyle {
        VIPStatusPillStyle.resolve(tone: tone)
    }

    var body: some View {
        HStack(spacing: CGFloat(style.spacing)) {
            Circle()
                .fill(style.foreground.color)
                .frame(width: CGFloat(style.dotDiameter), height: CGFloat(style.dotDiameter))
                .accessibilityHidden(true)
            Text(label)
                .font(style.typography.font)
                .foregroundStyle(style.foreground.color)
                .lineLimit(1)
        }
        .padding(.vertical, CGFloat(style.verticalPadding))
        .padding(.horizontal, CGFloat(style.horizontalPadding))
        .frame(minHeight: CGFloat(style.minHeight))
        .background(
            RoundedRectangle(cornerRadius: CGFloat(style.cornerRadius))
                .fill(style.background.color)
        )
        .accessibilityElement(children: .combine)
    }
}

// MARK: - Navigation Tab (Figma Nodes 11:47 active & 11:49 inactive)

struct VIPNavigationTabStyle: Equatable, Sendable {
    let isActive: Bool
    let background: VIPColorToken
    let foreground: VIPColorToken
    let cornerRadius: Double
    let verticalPadding: Double
    let horizontalPadding: Double
    let minHeight: Double
    let typography: VIPTypographyToken

    static func resolve(isActive: Bool) -> VIPNavigationTabStyle {
        VIPNavigationTabStyle(
            isActive: isActive,
            background: isActive ? VIPThemeColors.accentSurface : VIPThemeColors.surfacePanel,
            foreground: isActive ? VIPThemeColors.accentForeground : VIPThemeColors.secondaryText,
            cornerRadius: VIPSpacingTokens.controlCornerRadius,
            verticalPadding: 10,
            horizontalPadding: 15,
            minHeight: 35,
            typography: VIPTypographyScale.navTab
        )
    }
}

struct VIPNavigationTab: View {
    let title: String
    let isActive: Bool
    var isDisabled: Bool = false
    let action: () -> Void
    @FocusState private var focusedControl: Bool?

    private var style: VIPNavigationTabStyle {
        VIPNavigationTabStyle.resolve(isActive: isActive)
    }

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(style.typography.font)
                .foregroundStyle(style.foreground.color)
                .lineLimit(1)
                .padding(.vertical, CGFloat(style.verticalPadding))
                .padding(.horizontal, CGFloat(style.horizontalPadding))
                .frame(minHeight: CGFloat(style.minHeight))
                .contentShape(RoundedRectangle(cornerRadius: CGFloat(style.cornerRadius)))
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isActive,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: CGFloat(style.cornerRadius),
            badgeStyle: .none,
            unselectedFill: VIPThemeColors.surfacePanel.color,
            selectedFill: VIPThemeColors.accentSurface.color
        )
        .disabled(isDisabled)
        .accessibilityLabel(title)
        .accessibilityAddTraits(isActive ? .isSelected : [])
    }
}

// MARK: - Candidate Result Card (Figma Nodes 11:51 selected & 11:55 default)

struct VIPCandidateResultCardStyle: Equatable, Sendable {
    let isSelected: Bool
    let background: VIPColorToken
    let titleColor: VIPColorToken
    let descriptionColor: VIPColorToken
    let metadataColor: VIPColorToken
    let cornerRadius: Double
    let verticalPadding: Double
    let horizontalPadding: Double
    let verticalSpacing: Double
    let titleTypography: VIPTypographyToken
    let descriptionTypography: VIPTypographyToken
    let metadataTypography: VIPTypographyToken

    static func resolve(isSelected: Bool) -> VIPCandidateResultCardStyle {
        VIPCandidateResultCardStyle(
            isSelected: isSelected,
            background: isSelected ? VIPThemeColors.accentSurface : VIPThemeColors.elevatedCard,
            titleColor: isSelected ? VIPThemeColors.accentForeground : VIPThemeColors.primaryText,
            descriptionColor: VIPThemeColors.primaryText,
            metadataColor: VIPThemeColors.secondaryText,
            cornerRadius: VIPSpacingTokens.controlCornerRadius,
            verticalPadding: 13,
            horizontalPadding: 14,
            verticalSpacing: VIPSpacingTokens.componentGap,
            titleTypography: VIPTypographyScale.cardTitle,
            descriptionTypography: VIPTypographyScale.cardDescription,
            metadataTypography: VIPTypographyScale.cardMetadata
        )
    }
}

struct VIPCandidateResultCard: View {
    let title: String
    let description: String
    let metadata: String
    let isSelected: Bool
    var isDisabled: Bool = false
    let action: () -> Void
    @FocusState private var focusedControl: Bool?

    private var style: VIPCandidateResultCardStyle {
        VIPCandidateResultCardStyle.resolve(isSelected: isSelected)
    }

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: CGFloat(style.verticalSpacing)) {
                Text(title)
                    .font(style.titleTypography.font)
                    .foregroundStyle(style.titleColor.color)
                    .lineLimit(2)
                Text(description)
                    .font(style.descriptionTypography.font)
                    .foregroundStyle(style.descriptionColor.color)
                    .lineLimit(2)
                Text(metadata)
                    .font(style.metadataTypography.font)
                    .foregroundStyle(style.metadataColor.color)
                    .lineLimit(2)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, CGFloat(style.verticalPadding))
            .padding(.horizontal, CGFloat(style.horizontalPadding))
            .contentShape(RoundedRectangle(cornerRadius: CGFloat(style.cornerRadius)))
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: CGFloat(style.cornerRadius),
            badgeStyle: .topTrailing,
            unselectedFill: VIPThemeColors.elevatedCard.color,
            selectedFill: VIPThemeColors.accentSurface.color
        )
        .disabled(isDisabled)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

// MARK: - Proposal List Item (Figma Node 11:59)

struct VIPProposalListItemStyle: Equatable, Sendable {
    let isSelected: Bool
    let background: VIPColorToken
    let titleColor: VIPColorToken
    let subtitleColor: VIPColorToken
    let cornerRadius: Double
    let verticalPadding: Double
    let horizontalPadding: Double
    let verticalSpacing: Double
    let titleTypography: VIPTypographyToken
    let subtitleTypography: VIPTypographyToken

    static func resolve(isSelected: Bool = false) -> VIPProposalListItemStyle {
        VIPProposalListItemStyle(
            isSelected: isSelected,
            background: isSelected ? VIPThemeColors.accentSurface : VIPThemeColors.elevatedCard,
            titleColor: isSelected ? VIPThemeColors.accentForeground : VIPThemeColors.primaryText,
            subtitleColor: VIPThemeColors.secondaryText,
            cornerRadius: VIPSpacingTokens.controlCornerRadius,
            verticalPadding: 12,
            horizontalPadding: 13,
            verticalSpacing: VIPSpacingTokens.componentGap,
            titleTypography: VIPTypographyScale.cardTitle,
            subtitleTypography: VIPTypographyScale.cardMetadata
        )
    }
}

struct VIPProposalListItem: View {
    let title: String
    let subtitle: String
    var isSelected: Bool = false
    var isDisabled: Bool = false
    let action: () -> Void
    @FocusState private var focusedControl: Bool?

    private var style: VIPProposalListItemStyle {
        VIPProposalListItemStyle.resolve(isSelected: isSelected)
    }

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: CGFloat(style.verticalSpacing)) {
                Text(title)
                    .font(style.titleTypography.font)
                    .foregroundStyle(style.titleColor.color)
                    .lineLimit(2)
                Text(subtitle)
                    .font(style.subtitleTypography.font)
                    .foregroundStyle(style.subtitleColor.color)
                    .lineLimit(2)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.vertical, CGFloat(style.verticalPadding))
            .padding(.horizontal, CGFloat(style.horizontalPadding))
            .contentShape(RoundedRectangle(cornerRadius: CGFloat(style.cornerRadius)))
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: CGFloat(style.cornerRadius),
            badgeStyle: .inlineTrailing,
            unselectedFill: VIPThemeColors.elevatedCard.color,
            selectedFill: VIPThemeColors.accentSurface.color
        )
        .disabled(isDisabled)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}
