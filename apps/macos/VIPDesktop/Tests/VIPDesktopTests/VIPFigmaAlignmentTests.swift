import SwiftUI
import XCTest
@testable import VIPDesktop

final class VIPFigmaAlignmentTests: XCTestCase {
    func testDesignTokensMatchApprovedFigmaV14Values() {
        XCTAssertEqual(VIPDesignTokens.figmaFileKey, "u5VhqlWLxFtkC5CTK7bm50")
        XCTAssertEqual(VIPDesignTokens.figmaCanvasNodeID, "78:664")

        XCTAssertEqual(VIPThemeColors.canvasBackground.hex, "#0C1320")
        XCTAssertEqual(VIPThemeColors.surfacePanel.hex, "#151E2E")
        XCTAssertEqual(VIPThemeColors.elevatedCard.hex, "#243448")
        XCTAssertEqual(VIPThemeColors.primaryText.hex, "#F1F5FA")
        XCTAssertEqual(VIPThemeColors.secondaryText.hex, "#A6B7C9")
        XCTAssertEqual(VIPThemeColors.accentForeground.hex, "#66D9D1")
        XCTAssertEqual(VIPThemeColors.accentSurface.hex, "#173E45")
        XCTAssertEqual(VIPThemeColors.warningForeground.hex, "#F2C16E")
        XCTAssertEqual(VIPThemeColors.warningSurface.hex, "#4B3826")

        XCTAssertEqual(VIPSpacingTokens.componentGap, 8)
        XCTAssertEqual(VIPSpacingTokens.panelGapCompact, 12)
        XCTAssertEqual(VIPSpacingTokens.panelGapWide, 18)
        XCTAssertEqual(VIPSpacingTokens.controlCornerRadius, 10)
        XCTAssertEqual(VIPSpacingTokens.panelCornerRadius, 12)

        XCTAssertEqual(VIPTypographyScale.brandWide.size, 19)
        XCTAssertEqual(VIPTypographyScale.brandWide.weight, .semibold)
        XCTAssertEqual(VIPTypographyScale.brandCompact.size, 18)
        XCTAssertEqual(VIPTypographyScale.brandCompact.weight, .semibold)
        XCTAssertEqual(VIPTypographyScale.navTab.size, 12)
        XCTAssertEqual(VIPTypographyScale.navTab.weight, .medium)
        XCTAssertEqual(VIPTypographyScale.statusPill.size, 11)
        XCTAssertEqual(VIPTypographyScale.cardTitle.size, 13)
        XCTAssertEqual(VIPTypographyScale.cardDescription.size, 12)
        XCTAssertEqual(VIPTypographyScale.cardMetadata.size, 11)
    }

    func testSharedComponentStylesMatchFigmaNodes1141Through1159() {
        let infoPill = VIPStatusPillStyle.resolve(tone: .info)
        XCTAssertEqual(infoPill.background, VIPThemeColors.accentSurface)
        XCTAssertEqual(infoPill.foreground, VIPThemeColors.accentForeground)
        XCTAssertEqual(infoPill.cornerRadius, 10)
        XCTAssertEqual(infoPill.verticalPadding, 8)
        XCTAssertEqual(infoPill.horizontalPadding, 12)
        XCTAssertEqual(infoPill.minHeight, 29)
        XCTAssertEqual(infoPill.dotDiameter, 7)
        XCTAssertEqual(infoPill.spacing, 8)

        let warningPill = VIPStatusPillStyle.resolve(tone: .warning)
        XCTAssertEqual(warningPill.background, VIPThemeColors.warningSurface)
        XCTAssertEqual(warningPill.foreground, VIPThemeColors.warningForeground)
        XCTAssertEqual(warningPill.minHeight, 29)

        let activeTab = VIPNavigationTabStyle.resolve(isActive: true)
        XCTAssertEqual(activeTab.background, VIPThemeColors.accentSurface)
        XCTAssertEqual(activeTab.foreground, VIPThemeColors.accentForeground)
        XCTAssertEqual(activeTab.verticalPadding, 10)
        XCTAssertEqual(activeTab.horizontalPadding, 15)
        XCTAssertEqual(activeTab.minHeight, 35)
        XCTAssertEqual(activeTab.cornerRadius, 10)

        let inactiveTab = VIPNavigationTabStyle.resolve(isActive: false)
        XCTAssertEqual(inactiveTab.background, VIPThemeColors.surfacePanel)
        XCTAssertEqual(inactiveTab.foreground, VIPThemeColors.secondaryText)

        let selectedCard = VIPCandidateResultCardStyle.resolve(isSelected: true)
        XCTAssertEqual(selectedCard.background, VIPThemeColors.accentSurface)
        XCTAssertEqual(selectedCard.titleColor, VIPThemeColors.accentForeground)
        XCTAssertEqual(selectedCard.descriptionColor, VIPThemeColors.primaryText)
        XCTAssertEqual(selectedCard.metadataColor, VIPThemeColors.secondaryText)
        XCTAssertEqual(selectedCard.verticalPadding, 13)
        XCTAssertEqual(selectedCard.horizontalPadding, 14)

        let defaultCard = VIPCandidateResultCardStyle.resolve(isSelected: false)
        XCTAssertEqual(defaultCard.background, VIPThemeColors.elevatedCard)
        XCTAssertEqual(defaultCard.titleColor, VIPThemeColors.primaryText)

        let proposalItem = VIPProposalListItemStyle.resolve()
        XCTAssertEqual(proposalItem.background, VIPThemeColors.elevatedCard)
        XCTAssertEqual(proposalItem.titleColor, VIPThemeColors.primaryText)
        XCTAssertEqual(proposalItem.subtitleColor, VIPThemeColors.secondaryText)
        XCTAssertEqual(proposalItem.verticalPadding, 12)
        XCTAssertEqual(proposalItem.horizontalPadding, 13)
        XCTAssertEqual(proposalItem.verticalSpacing, 8)
    }

    func testResponsiveShellWidthClassificationAndChromeDimensions() {
        let wide = VIPShellWidthClass.classify(width: 1440)
        XCTAssertEqual(wide, .wide)
        XCTAssertEqual(wide.brandTitle, "VIP / EDITORIAL")
        XCTAssertEqual(wide.headerHeight, 78)
        XCTAssertEqual(wide.footerHeight, 54)
        XCTAssertEqual(VIPEditorialMode.focus.tabTitle(for: wide), "Source Focus")
        XCTAssertEqual(VIPEditorialMode.reelsCompare.tabTitle(for: wide), "Reels / Compare")

        let compact = VIPShellWidthClass.classify(width: 1280)
        XCTAssertEqual(compact, .compact)
        XCTAssertEqual(compact.brandTitle, "VIP")
        XCTAssertEqual(compact.headerHeight, 72)
        XCTAssertEqual(compact.footerHeight, 48)
        XCTAssertEqual(VIPEditorialMode.focus.tabTitle(for: compact), "Focus")
        XCTAssertEqual(VIPEditorialMode.reelsCompare.tabTitle(for: compact), "Reels")

        XCTAssertEqual(VIPShellWidthClass.classify(width: .nan), .compact)
        XCTAssertEqual(VIPShellWidthClass.classify(width: .infinity), .compact)
    }

    func testScreenGeometriesMatchFigmaV14ProportionsAndFailClosedOnInvalidWidths() {
        let wideDiscover = VIPDiscoverGeometry.make(availableWidth: 1368)
        XCTAssertTrue(wideDiscover.isThreePane)
        XCTAssertEqual(wideDiscover.resultsRailWidth, 284, accuracy: 0.01)
        XCTAssertEqual(wideDiscover.previewPaneWidth, 762, accuracy: 0.01)
        XCTAssertEqual(wideDiscover.inspectorPaneWidth, 322, accuracy: 0.01)

        let compactDiscover = VIPDiscoverGeometry.make(availableWidth: 1226)
        XCTAssertFalse(compactDiscover.isThreePane)
        XCTAssertEqual(compactDiscover.resultsRailWidth, 254, accuracy: 0.01)
        XCTAssertEqual(compactDiscover.previewPaneWidth, 972, accuracy: 0.01)
        XCTAssertEqual(compactDiscover.inspectorPaneWidth, 0, accuracy: 0.01)

        let focus = VIPFocusGeometry.make(availableWidth: 1368)
        XCTAssertEqual(focus.minimizedNavWidth, 70, accuracy: 0.01)
        XCTAssertEqual(focus.reviewerWidth, 990, accuracy: 0.01)
        XCTAssertEqual(focus.continuityRailWidth, 308, accuracy: 0.01)

        let reels = VIPReelsCompareGeometry.make(availableWidth: 1368)
        XCTAssertEqual(reels.proposalRailWidth, 238, accuracy: 0.01)
        XCTAssertEqual(reels.variantColumnWidth, 565, accuracy: 0.01)

        let drawer = VIPEvidenceDrawerGeometry.make(availableWidth: 1369)
        XCTAssertEqual(drawer.dimmedContextWidth, 914, accuracy: 0.01)
        XCTAssertEqual(drawer.drawerWidth, 455, accuracy: 0.01)

        let blocked = VIPBlockedStateGeometry.make(availableWidth: 1372)
        XCTAssertEqual(blocked.explanationWidth, 940, accuracy: 0.01)
        XCTAssertEqual(blocked.provenanceWidth, 432, accuracy: 0.01)

        XCTAssertEqual(VIPDiscoverGeometry.make(availableWidth: 0).resultsRailWidth, 0)
        XCTAssertEqual(VIPFocusGeometry.make(availableWidth: .nan).reviewerWidth, 0)
        XCTAssertEqual(VIPReelsCompareGeometry.make(availableWidth: -50).variantColumnWidth, 0)
    }

    func testModeContinuityAndVariantSelectionNeverEqualsHumanApproval() {
        var session = VIPShellSessionState(
            mode: .discover,
            evidenceDrawerOpen: false,
            activeSearchQuery: "dancer turning near window",
            selectedCandidateID: "cand-42"
        )

        session.switchMode(to: .focus)
        XCTAssertEqual(session.activeSearchQuery, "dancer turning near window")
        XCTAssertEqual(session.selectedCandidateID, "cand-42")

        session.switchMode(to: .reelsCompare)
        session.proposalReview.selectForReview("V1")
        XCTAssertFalse(session.proposalReview.isHumanApproved)
        XCTAssertTrue(session.proposalReview.exportLocked)
        XCTAssertEqual(session.proposalReview.exportLockBadge, "EXPORT: FALSE")
        XCTAssertTrue(session.proposalReview.decisionStatusLabel.contains("review != HUMAN_ACCEPTED"))

        session.toggleEvidenceDrawer()
        XCTAssertTrue(session.evidenceDrawerOpen)
        XCTAssertEqual(session.selectedCandidateID, "cand-42")

        let footer = session.footerState(environmentProvenance: "LOCAL · REELS", processStatus: "Ready")
        XCTAssertEqual(footer.exportLockLabel, "EXPORT: FALSE")
        XCTAssertTrue(footer.isExportLocked)
        XCTAssertTrue(footer.continuityLabel.contains("review != HUMAN_ACCEPTED"))
    }

    func testBlockedAndInsufficientDiversityConditionsPreserveHonestWarningAndExportLock() {
        let blocked = VIPHonestWorkspaceCondition.sourceAccessBlocked(
            reason: "Security-scoped bookmark expired.",
            provenanceSummary: "Original source unverified",
            canReauthorize: true
        )
        XCTAssertEqual(blocked.statusPillTone, .warning)
        XCTAssertEqual(blocked.statusPillLabel, "SOURCE ACCESS BLOCKED")
        XCTAssertTrue(blocked.exportLocked)

        let insufficient = VIPHonestWorkspaceCondition.insufficientDiversity(
            availableCount: 1,
            requiredCount: 3,
            explanation: "Only one verified source matched."
        )
        XCTAssertEqual(insufficient.statusPillTone, .warning)
        XCTAssertEqual(insufficient.statusPillLabel, "INSUFFICIENT DIVERSITY (1/3)")
        XCTAssertTrue(insufficient.exportLocked)

        let session = VIPShellSessionState(condition: insufficient)
        let footer = session.footerState(environmentProvenance: "LOCAL · DISCOVER", processStatus: "Idle")
        XCTAssertEqual(footer.tone, .warning)
        XCTAssertEqual(footer.exportLockLabel, "EXPORT: FALSE")
        XCTAssertTrue(footer.isExportLocked)
    }

    func testTypographyTokensMapToDynamicTypeTextStylesWhilePreservingFigmaScale() {
        let expectedMappings: [(VIPTypographyToken, VIPTextStyle, Font.TextStyle, Double, VIPFontWeight)] = [
            (VIPTypographyScale.brandWide, .title3, .title3, 19, .semibold),
            (VIPTypographyScale.brandCompact, .title3, .title3, 18, .semibold),
            (VIPTypographyScale.navTab, .subheadline, .subheadline, 12, .medium),
            (VIPTypographyScale.statusPill, .footnote, .footnote, 11, .medium),
            (VIPTypographyScale.cardTitle, .callout, .callout, 13, .medium),
            (VIPTypographyScale.cardDescription, .subheadline, .subheadline, 12, .medium),
            (VIPTypographyScale.cardMetadata, .caption, .caption, 11, .medium),
        ]

        for (token, expectedStyle, expectedSwiftUIStyle, expectedSize, expectedWeight) in expectedMappings {
            XCTAssertEqual(token.textStyle, expectedStyle)
            XCTAssertEqual(token.swiftUITextStyle, expectedSwiftUIStyle)
            XCTAssertEqual(token.size, expectedSize)
            XCTAssertEqual(token.weight, expectedWeight)
        }
    }
}
