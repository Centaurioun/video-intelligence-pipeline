import AppKit
import SwiftUI

// MARK: - Persistent Header Bar (Wide 78pt / Compact 72pt)

struct VIPShellHeaderConfiguration: Equatable, Sendable {
    let widthClass: VIPShellWidthClass
    let statusLabel: String
    let statusTone: VIPStatusPillTone
    let isEvidenceOpen: Bool
}

struct VIPShellHeaderBar<Tabs: View, ContextMeta: View>: View {
    let configuration: VIPShellHeaderConfiguration
    let onToggleEvidence: () -> Void
    private let tabs: Tabs
    private let contextMeta: ContextMeta

    init(
        configuration: VIPShellHeaderConfiguration,
        onToggleEvidence: @escaping () -> Void,
        @ViewBuilder tabs: () -> Tabs,
        @ViewBuilder contextMeta: () -> ContextMeta
    ) {
        self.configuration = configuration
        self.onToggleEvidence = onToggleEvidence
        self.tabs = tabs()
        self.contextMeta = contextMeta()
    }

    private var widthClass: VIPShellWidthClass { configuration.widthClass }

    var body: some View {
        HStack(spacing: CGFloat(widthClass.panelGap)) {
            Text(widthClass.brandTitle)
                .font(widthClass.brandTypography.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
                .lineLimit(1)
            HStack(spacing: CGFloat(VIPSpacingTokens.componentGap)) {
                tabs
            }
            Spacer(minLength: CGFloat(VIPSpacingTokens.componentGap))
            contextMeta
            VIPNavigationTab(
                title: widthClass == .wide ? "Evidence" : "Evid.",
                isActive: configuration.isEvidenceOpen,
                action: onToggleEvidence
            )
            VIPStatusPill(label: configuration.statusLabel, tone: configuration.statusTone)
        }
        .padding(.horizontal, CGFloat(widthClass.panelGap))
        .padding(.vertical, CGFloat(VIPSpacingTokens.componentGap))
        .frame(maxWidth: .infinity, minHeight: CGFloat(widthClass.headerHeight))
        .background(VIPThemeColors.surfacePanel.color)
    }
}

struct VIPEvidenceInfoCardSemantics: Equatable, Sendable {
    let title: String
    let subtitle: String
    let isInteractive: Bool
    let combinesAccessibilityChildren: Bool
    let exposesButtonTrait: Bool

    var accessibilitySummary: String {
        "\(title). \(subtitle)"
    }

    static func readOnly(title: String, subtitle: String) -> VIPEvidenceInfoCardSemantics {
        VIPEvidenceInfoCardSemantics(
            title: title,
            subtitle: subtitle,
            isInteractive: false,
            combinesAccessibilityChildren: true,
            exposesButtonTrait: false
        )
    }
}

struct VIPEvidenceInfoCard: View {
    let title: String
    let subtitle: String

    private var style: VIPProposalListItemStyle {
        VIPProposalListItemStyle.resolve(isSelected: false)
    }

    var semantics: VIPEvidenceInfoCardSemantics {
        .readOnly(title: title, subtitle: subtitle)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: CGFloat(style.verticalSpacing)) {
            Text(title)
                .font(style.titleTypography.font)
                .foregroundStyle(style.titleColor.color)
                .lineLimit(2)
            Text(subtitle)
                .font(style.subtitleTypography.font)
                .foregroundStyle(style.subtitleColor.color)
                .lineLimit(3)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.vertical, CGFloat(style.verticalPadding))
        .padding(.horizontal, CGFloat(style.horizontalPadding))
        .background(
            RoundedRectangle(cornerRadius: CGFloat(style.cornerRadius))
                .fill(style.background.color)
        )
        .accessibilityElement(children: .combine)
    }
}

struct VIPEvidenceDrawerPanel: View {
    let environmentLabel: String
    let statusSummary: String
    let activeSelectionLabel: String
    let onClose: () -> Void

    nonisolated static func infoCardSemantics(
        environmentLabel: String,
        activeSelectionLabel: String,
        statusSummary: String
    ) -> [VIPEvidenceInfoCardSemantics] {
        [
            .readOnly(title: "Environment Provenance", subtitle: environmentLabel),
            .readOnly(title: "Active Selection Continuity", subtitle: activeSelectionLabel),
            .readOnly(title: "Process & Authority State", subtitle: statusSummary),
        ]
    }

    var body: some View {
        let infoCards = Self.infoCardSemantics(
            environmentLabel: environmentLabel,
            activeSelectionLabel: activeSelectionLabel,
            statusSummary: statusSummary
        )
        VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
            HStack {
                Text("Evidence & Receipts")
                    .font(VIPTypographyScale.brandCompact.font)
                    .foregroundStyle(VIPThemeColors.primaryText.color)
                Spacer()
                VIPNavigationTab(title: "Close", isActive: false, action: onClose)
                    .keyboardShortcut(.cancelAction)
            }
            VIPStatusPill(label: "EXPORT: FALSE", tone: .info)
            ForEach(infoCards, id: \.title) { card in
                VIPEvidenceInfoCard(title: card.title, subtitle: card.subtitle)
            }
            Text("Progress is never fabricated. Review state does not equal HUMAN_ACCEPTED.")
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.secondaryText.color)
            Spacer(minLength: 0)
        }
        .padding(CGFloat(VIPSpacingTokens.panelGapWide))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(VIPThemeColors.surfacePanel.color)
    }
}

// MARK: - Persistent Status Footer (Wide 54pt / Compact 48pt)

struct VIPShellStatusFooter: View {
    let widthClass: VIPShellWidthClass
    let footer: VIPShellFooterState
    var isWorking: Bool = false

    var body: some View {
        HStack(spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
            if isWorking {
                ProgressView()
                    .controlSize(.small)
            }
            Text(footer.provenanceLabel)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.secondaryText.color)
                .lineLimit(1)
            Text("·")
                .foregroundStyle(VIPThemeColors.secondaryText.color)
                .accessibilityHidden(true)
            Text(footer.continuityLabel)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
                .lineLimit(1)
                .truncationMode(.tail)
            Spacer(minLength: CGFloat(VIPSpacingTokens.componentGap))
            VIPStatusPill(label: footer.exportLockLabel, tone: footer.tone)
        }
        .padding(.horizontal, CGFloat(widthClass.panelGap))
        .padding(.vertical, CGFloat(VIPSpacingTokens.componentGap))
        .frame(maxWidth: .infinity, minHeight: CGFloat(widthClass.footerHeight))
        .background(VIPThemeColors.surfacePanel.color)
    }
}

// MARK: - Source Focus 3-Pane Layout (Figma Frame 78:765)

struct VIPFocusLayoutContainer<LeftRail: View, Reviewer: View, ContinuityRail: View>: View {
    private let leftRail: LeftRail
    private let reviewer: Reviewer
    private let continuityRail: ContinuityRail

    init(
        @ViewBuilder leftRail: () -> LeftRail,
        @ViewBuilder reviewer: () -> Reviewer,
        @ViewBuilder continuityRail: () -> ContinuityRail
    ) {
        self.leftRail = leftRail()
        self.reviewer = reviewer()
        self.continuityRail = continuityRail()
    }

    var body: some View {
        GeometryReader { proxy in
            let widthClass = VIPShellWidthClass.classify(width: Double(proxy.size.width))
            let gap = widthClass.panelGap
            let usable = max(0, Double(proxy.size.width) - gap * 4)
            let layout = VIPFocusGeometry.make(availableWidth: usable)
            HStack(alignment: .top, spacing: CGFloat(gap)) {
                leftRail
                    .frame(width: CGFloat(layout.minimizedNavWidth))
                    .frame(maxHeight: .infinity, alignment: .top)
                    .background(VIPThemeColors.surfacePanel.color, in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius)))
                reviewer
                    .frame(width: CGFloat(layout.reviewerWidth))
                    .frame(maxHeight: .infinity, alignment: .topLeading)
                    .background(VIPThemeColors.surfacePanel.color, in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius)))
                continuityRail
                    .frame(width: CGFloat(layout.continuityRailWidth))
                    .frame(maxHeight: .infinity, alignment: .topLeading)
                    .background(VIPThemeColors.surfacePanel.color, in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius)))
            }
            .padding(CGFloat(gap))
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .background(VIPThemeColors.canvasBackground.color)
        }
    }
}

// MARK: - Reels / Proposal Comparison View (Figma Frames 78:836 & 78:1032)

struct VIPReelsCompareView: View {
    let querySummary: String
    let proposals: [VIPProposalVariant]
    @Binding var reviewState: VIPProposalReviewState

    var body: some View {
        GeometryReader { proxy in
            let widthClass = VIPShellWidthClass.classify(width: Double(proxy.size.width))
            let gap = widthClass.panelGap
            let usable = max(0, Double(proxy.size.width) - gap * 4)
            let layout = VIPReelsCompareGeometry.make(availableWidth: usable)
            HStack(alignment: .top, spacing: CGFloat(gap)) {
                proposalRail
                    .frame(width: CGFloat(layout.proposalRailWidth))
                    .frame(maxHeight: .infinity, alignment: .topLeading)
                variantColumn(proposals.first, fallbackTitle: "Variant V1", width: layout.variantColumnWidth)
                variantColumn(proposals.dropFirst().first, fallbackTitle: "Variant V2", width: layout.variantColumnWidth)
            }
            .padding(CGFloat(gap))
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .background(VIPThemeColors.canvasBackground.color)
        }
    }

    private var proposalRail: some View {
        VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
            Text("Proposal Review")
                .font(VIPTypographyScale.cardTitle.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
            Text(querySummary.isEmpty ? "Active search context preserved" : querySummary)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.secondaryText.color)
                .lineLimit(3)
            ForEach(proposals) { proposal in
                VIPProposalListItem(
                    title: proposal.title,
                    subtitle: proposal.subtitle,
                    isSelected: reviewState.selectedVariantID == proposal.id,
                    action: { reviewState.selectForReview(proposal.id) }
                )
            }
            Spacer(minLength: 0)
            VIPStatusPill(label: reviewState.exportLockBadge, tone: .warning)
        }
        .padding(CGFloat(VIPSpacingTokens.panelGapCompact))
        .background(
            VIPThemeColors.surfacePanel.color,
            in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius))
        )
    }

    @ViewBuilder
    private func variantColumn(_ variant: VIPProposalVariant?, fallbackTitle: String, width: Double) -> some View {
        let isSelected = variant != nil && reviewState.selectedVariantID == variant?.id
        VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
            HStack {
                Text(variant?.title ?? fallbackTitle)
                    .font(VIPTypographyScale.cardTitle.font)
                    .foregroundStyle(isSelected ? VIPThemeColors.accentForeground.color : VIPThemeColors.primaryText.color)
                Spacer()
                if isSelected {
                    VIPStatusPill(label: "SELECTED FOR REVIEW", tone: .info)
                }
            }
            if let variant {
                Text(variant.subtitle)
                    .font(VIPTypographyScale.cardDescription.font)
                    .foregroundStyle(VIPThemeColors.primaryText.color)
                Text(variant.timingSummary)
                    .font(VIPTypographyScale.cardMetadata.font)
                    .foregroundStyle(VIPThemeColors.secondaryText.color)
                Text(variant.evidenceSummary)
                    .font(VIPTypographyScale.cardMetadata.font)
                    .foregroundStyle(VIPThemeColors.secondaryText.color)
                VIPNavigationTab(
                    title: isSelected ? "Reviewing Variant" : "Inspect Variant",
                    isActive: isSelected,
                    action: { reviewState.selectForReview(variant.id) }
                )
            } else {
                Text("No candidate variant observed for comparison.")
                    .font(VIPTypographyScale.cardMetadata.font)
                    .foregroundStyle(VIPThemeColors.secondaryText.color)
            }
            Spacer(minLength: 0)
            Text(reviewState.decisionStatusLabel)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.warningForeground.color)
        }
        .padding(CGFloat(VIPSpacingTokens.panelGapCompact))
        .frame(width: CGFloat(width))
        .frame(maxHeight: .infinity, alignment: .topLeading)
        .background(
            (isSelected ? VIPThemeColors.accentSurface : VIPThemeColors.surfacePanel).color,
            in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius))
        )
    }
}

// MARK: - Evidence Drawer Overlay (Figma Frame 78:924)

struct VIPEvidenceDrawerOverlay<Content: View, Drawer: View>: View {
    let isOpen: Bool
    let onDismiss: () -> Void
    private let content: Content
    private let drawer: Drawer

    @FocusState private var isDismissScrimFocused: Bool
    @Environment(\.colorSchemeContrast) private var colorSchemeContrast
    @Environment(\.accessibilityReduceTransparency) private var reduceTransparency

    init(
        isOpen: Bool,
        onDismiss: @escaping () -> Void,
        @ViewBuilder content: () -> Content,
        @ViewBuilder drawer: () -> Drawer
    ) {
        self.isOpen = isOpen
        self.onDismiss = onDismiss
        self.content = content()
        self.drawer = drawer()
    }

    private var dismissScrimFocusRingWidth: CGFloat {
        PersonalSelectableSurfaceStyle.resolve(
            .init(
                isSelected: false,
                isFocused: isDismissScrimFocused,
                increasedContrast: colorSchemeContrast == .increased,
                reduceTransparency: reduceTransparency,
                badgeStyle: .none
            )
        ).focusRingWidth
    }

    var body: some View {
        GeometryReader { proxy in
            let layout = VIPEvidenceDrawerGeometry.make(availableWidth: Double(proxy.size.width))
            ZStack(alignment: .trailing) {
                content
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .opacity(isOpen ? (1.0 - layout.contextDimmingOpacity) : 1.0)
                    .allowsHitTesting(!isOpen)
                    .accessibilityHidden(isOpen)
                if isOpen {
                    HStack(spacing: 0) {
                        Button(action: onDismiss) {
                            Color.clear
                                .frame(width: CGFloat(layout.dimmedContextWidth))
                                .frame(maxHeight: .infinity)
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .focused($isDismissScrimFocused)
                        .overlay {
                            if dismissScrimFocusRingWidth > 0 {
                                Rectangle()
                                    .strokeBorder(
                                        Color(nsColor: .keyboardFocusIndicatorColor),
                                        lineWidth: dismissScrimFocusRingWidth
                                    )
                                    .allowsHitTesting(false)
                            }
                        }
                        .accessibilityLabel("Dismiss evidence drawer")
                        drawer
                            .frame(width: CGFloat(layout.drawerWidth))
                            .frame(maxHeight: .infinity, alignment: .topLeading)
                            .background(VIPThemeColors.surfacePanel.color)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
        }
    }
}

// MARK: - Source Access Blocked View (Figma Frame 78:1120)

struct VIPSourceAccessBlockedView: View {
    let reason: String
    let provenanceSummary: String
    let canReauthorize: Bool
    var onReauthorize: (() -> Void)? = nil

    var body: some View {
        GeometryReader { proxy in
            let widthClass = VIPShellWidthClass.classify(width: Double(proxy.size.width))
            let gap = widthClass.panelGap
            let usable = max(0, Double(proxy.size.width) - gap * 3)
            let layout = VIPBlockedStateGeometry.make(availableWidth: usable)
            HStack(alignment: .top, spacing: CGFloat(gap)) {
                VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
                    VIPStatusPill(label: "SOURCE ACCESS BLOCKED", tone: .warning)
                    Text("Source media access is unavailable")
                        .font(VIPTypographyScale.brandCompact.font)
                        .foregroundStyle(VIPThemeColors.primaryText.color)
                    Text(reason)
                        .font(VIPTypographyScale.cardDescription.font)
                        .foregroundStyle(VIPThemeColors.secondaryText.color)
                    if canReauthorize, let onReauthorize {
                        VIPNavigationTab(title: "Reauthorize Source Folder…", isActive: true, action: onReauthorize)
                    }
                    Spacer(minLength: 0)
                }
                .padding(CGFloat(VIPSpacingTokens.panelGapWide))
                .frame(width: CGFloat(layout.explanationWidth))
                .frame(maxHeight: .infinity, alignment: .topLeading)
                .background(
                    VIPThemeColors.surfacePanel.color,
                    in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius))
                )

                VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
                    Text("Provenance & Trust Status")
                        .font(VIPTypographyScale.cardTitle.font)
                        .foregroundStyle(VIPThemeColors.warningForeground.color)
                    Text(provenanceSummary)
                        .font(VIPTypographyScale.cardMetadata.font)
                        .foregroundStyle(VIPThemeColors.secondaryText.color)
                    VIPStatusPill(label: "EXPORT: FALSE", tone: .warning)
                    Spacer(minLength: 0)
                }
                .padding(CGFloat(VIPSpacingTokens.panelGapWide))
                .frame(width: CGFloat(layout.provenanceWidth))
                .frame(maxHeight: .infinity, alignment: .topLeading)
                .background(
                    VIPThemeColors.warningSurface.color,
                    in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius))
                )
            }
            .padding(CGFloat(gap))
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .background(VIPThemeColors.canvasBackground.color)
        }
    }
}

// MARK: - Insufficient Diversity Refusal View (Figma Frame 78:1159)

struct VIPInsufficientDiversityRefusalView: View {
    let availableCount: Int
    let requiredCount: Int
    let explanation: String

    private var clampedAvailable: Int { max(0, availableCount) }
    private var clampedRequired: Int { max(1, requiredCount) }

    var body: some View {
        VStack(alignment: .leading, spacing: CGFloat(VIPSpacingTokens.panelGapCompact)) {
            HStack {
                VIPStatusPill(
                    label: "INSUFFICIENT DIVERSITY (\(clampedAvailable)/\(clampedRequired))",
                    tone: .warning
                )
                Spacer()
                VIPStatusPill(label: "EXPORT: FALSE", tone: .warning)
            }
            Text("Comparison withheld: insufficient verified source diversity")
                .font(VIPTypographyScale.brandCompact.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
            Text("Observed \(clampedAvailable) verified source(s); \(clampedRequired) required. Missing candidates are not fabricated.")
                .font(VIPTypographyScale.cardDescription.font)
                .foregroundStyle(VIPThemeColors.warningForeground.color)
            Text(explanation)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.secondaryText.color)
            Text("Human decision pending · review != HUMAN_ACCEPTED")
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.secondaryText.color)
            Spacer(minLength: 0)
        }
        .padding(CGFloat(VIPSpacingTokens.panelGapWide))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(
            VIPThemeColors.surfacePanel.color,
            in: RoundedRectangle(cornerRadius: CGFloat(VIPSpacingTokens.panelCornerRadius))
        )
        .padding(CGFloat(VIPSpacingTokens.panelGapCompact))
        .background(VIPThemeColors.canvasBackground.color)
    }
}
