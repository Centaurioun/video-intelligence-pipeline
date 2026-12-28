import Foundation

/// Responsive width classification aligned with Figma v1.4 (`1440x900` wide vs `1280x800` compact).
enum VIPShellWidthClass: String, Equatable, Hashable, Sendable {
    case wide
    case compact

    static let compactBreakpoint: Double = 1280

    static func classify(width: Double) -> VIPShellWidthClass {
        guard width.isFinite, width > compactBreakpoint else { return .compact }
        return .wide
    }

    var brandTitle: String {
        self == .wide ? "VIP / EDITORIAL" : "VIP"
    }

    var brandTypography: VIPTypographyToken {
        self == .wide ? VIPTypographyScale.brandWide : VIPTypographyScale.brandCompact
    }

    var headerHeight: Double {
        self == .wide ? 78 : 72
    }

    var footerHeight: Double {
        self == .wide ? 54 : 48
    }

    var panelGap: Double {
        self == .wide ? VIPSpacingTokens.panelGapWide : VIPSpacingTokens.panelGapCompact
    }
}

/// Primary editorial shell modes in Figma v1.4 (`78:665`, `78:765`, `78:836`).
enum VIPEditorialMode: String, CaseIterable, Identifiable, Equatable, Hashable, Sendable {
    case discover
    case focus
    case reelsCompare

    var id: String { rawValue }

    func tabTitle(for widthClass: VIPShellWidthClass) -> String {
        switch self {
        case .discover: return "Discover"
        case .focus: return widthClass == .wide ? "Source Focus" : "Focus"
        case .reelsCompare: return widthClass == .wide ? "Reels / Compare" : "Reels"
        }
    }
}

private func scaledWidths(availableWidth: Double, reference: [Double]) -> [Double] {
    guard availableWidth.isFinite, availableWidth > 0 else {
        return Array(repeating: 0, count: reference.count)
    }
    let total = reference.reduce(0, +)
    guard total > 0 else {
        return Array(repeating: 0, count: reference.count)
    }
    return reference.map { availableWidth * ($0 / total) }
}

/// Discover pane geometry: wide 3-pane (`78:665`) vs compact 2-pane (`78:986`).
struct VIPDiscoverGeometry: Equatable, Sendable {
    let widthClass: VIPShellWidthClass
    let resultsRailWidth: Double
    let previewPaneWidth: Double
    let inspectorPaneWidth: Double

    var isThreePane: Bool { widthClass == .wide }

    static func make(availableWidth: Double) -> VIPDiscoverGeometry {
        let widthClass = VIPShellWidthClass.classify(width: availableWidth)
        if widthClass == .wide {
            let widths = scaledWidths(availableWidth: availableWidth, reference: [284, 762, 322])
            return VIPDiscoverGeometry(
                widthClass: .wide,
                resultsRailWidth: widths[0],
                previewPaneWidth: widths[1],
                inspectorPaneWidth: widths[2]
            )
        }
        let widths = scaledWidths(availableWidth: availableWidth, reference: [254, 972])
        return VIPDiscoverGeometry(
            widthClass: .compact,
            resultsRailWidth: widths[0],
            previewPaneWidth: widths[1],
            inspectorPaneWidth: 0
        )
    }
}

/// Source Focus 3-pane geometry (`78:765`): minimized rail (~70), reviewer (~990), continuity (~308).
struct VIPFocusGeometry: Equatable, Sendable {
    let minimizedNavWidth: Double
    let reviewerWidth: Double
    let continuityRailWidth: Double

    static func make(availableWidth: Double) -> VIPFocusGeometry {
        let widths = scaledWidths(availableWidth: availableWidth, reference: [70, 990, 308])
        return VIPFocusGeometry(
            minimizedNavWidth: widths[0],
            reviewerWidth: widths[1],
            continuityRailWidth: widths[2]
        )
    }
}

/// Reels / Proposal Comparison geometry (`78:836` & `78:1032`): left rail (~238) + equal V1/V2 (~565 each).
struct VIPReelsCompareGeometry: Equatable, Sendable {
    let proposalRailWidth: Double
    let variantColumnWidth: Double

    static func make(availableWidth: Double) -> VIPReelsCompareGeometry {
        let widths = scaledWidths(availableWidth: availableWidth, reference: [238, 565, 565])
        return VIPReelsCompareGeometry(
            proposalRailWidth: widths[0],
            variantColumnWidth: widths[1]
        )
    }
}

/// Evidence Drawer Open geometry (`78:924`): dimmed Discover context (~914) + right drawer (~455).
struct VIPEvidenceDrawerGeometry: Equatable, Sendable {
    let dimmedContextWidth: Double
    let drawerWidth: Double
    let contextDimmingOpacity: Double

    static func make(availableWidth: Double) -> VIPEvidenceDrawerGeometry {
        let widths = scaledWidths(availableWidth: availableWidth, reference: [914, 455])
        return VIPEvidenceDrawerGeometry(
            dimmedContextWidth: widths[0],
            drawerWidth: widths[1],
            contextDimmingOpacity: 0.38
        )
    }
}

/// Source Access Blocked geometry (`78:1120`): explanation (~940) + provenance & trust (~432).
struct VIPBlockedStateGeometry: Equatable, Sendable {
    let explanationWidth: Double
    let provenanceWidth: Double

    static func make(availableWidth: Double) -> VIPBlockedStateGeometry {
        let widths = scaledWidths(availableWidth: availableWidth, reference: [940, 432])
        return VIPBlockedStateGeometry(
            explanationWidth: widths[0],
            provenanceWidth: widths[1]
        )
    }
}

/// Proposal variant descriptor for side-by-side comparison (`78:836`, `78:1032`).
struct VIPProposalVariant: Identifiable, Equatable, Sendable {
    let id: String
    let title: String
    let subtitle: String
    let timingSummary: String
    let evidenceSummary: String
}

/// Honest review-vs-approval state for Reels / Proposal Comparison (`78:1032`).
struct VIPProposalReviewState: Equatable, Sendable {
    var selectedVariantID: String?

    /// UI selection highlights a variant for review only; it NEVER equals human acceptance.
    var isHumanApproved: Bool { false }

    /// Export stays explicitly locked while human decision is pending.
    var exportLocked: Bool { true }

    var exportLockBadge: String { "EXPORT: FALSE" }

    var decisionStatusLabel: String {
        if let selectedVariantID {
            return "Reviewing \(selectedVariantID) · review != HUMAN_ACCEPTED · Human decision pending"
        }
        return "No variant selected · Human decision pending"
    }

    mutating func selectForReview(_ variantID: String?) {
        selectedVariantID = variantID
    }
}

/// Honest workspace refusal/blocking conditions (`78:1120`, `78:1159`).
enum VIPHonestWorkspaceCondition: Equatable, Sendable {
    case nominal
    case sourceAccessBlocked(reason: String, provenanceSummary: String, canReauthorize: Bool)
    case insufficientDiversity(availableCount: Int, requiredCount: Int, explanation: String)

    var statusPillTone: VIPStatusPillTone {
        switch self {
        case .nominal: return .info
        case .sourceAccessBlocked, .insufficientDiversity: return .warning
        }
    }

    var statusPillLabel: String {
        switch self {
        case .nominal:
            return "LOCAL · EXPORT LOCKED"
        case .sourceAccessBlocked:
            return "SOURCE ACCESS BLOCKED"
        case .insufficientDiversity(let available, let required, _):
            let clampedAvailable = max(0, available)
            let clampedRequired = max(1, required)
            return "INSUFFICIENT DIVERSITY (\(clampedAvailable)/\(clampedRequired))"
        }
    }

    var exportLocked: Bool { true }
}

/// Persistent status footer projection (`54pt` wide / `48pt` compact).
struct VIPShellFooterState: Equatable, Sendable {
    let provenanceLabel: String
    let continuityLabel: String
    let exportLockLabel: String
    let tone: VIPStatusPillTone

    var isExportLocked: Bool { exportLockLabel == "EXPORT: FALSE" }
}

/// Session state preserving search/candidate continuity across mode switches and drawer toggles.
struct VIPShellSessionState: Equatable, Sendable {
    var mode: VIPEditorialMode = .discover
    var evidenceDrawerOpen: Bool = false
    var activeSearchQuery: String = ""
    var selectedCandidateID: String?
    var proposalReview = VIPProposalReviewState()
    var condition: VIPHonestWorkspaceCondition = .nominal

    mutating func switchMode(to nextMode: VIPEditorialMode) {
        mode = nextMode
    }

    mutating func toggleEvidenceDrawer() {
        evidenceDrawerOpen.toggle()
    }

    func footerState(environmentProvenance: String, processStatus: String) -> VIPShellFooterState {
        let continuity: String
        if mode == .reelsCompare, proposalReview.selectedVariantID != nil {
            continuity = proposalReview.decisionStatusLabel
        } else if let candidateID = selectedCandidateID, !candidateID.isEmpty {
            continuity = "\(processStatus) · selection \(candidateID)"
        } else {
            continuity = processStatus
        }
        return VIPShellFooterState(
            provenanceLabel: environmentProvenance,
            continuityLabel: continuity,
            exportLockLabel: "EXPORT: FALSE",
            tone: condition.statusPillTone
        )
    }
}
