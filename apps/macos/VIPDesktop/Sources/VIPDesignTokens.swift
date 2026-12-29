import SwiftUI

/// Immutable sRGB color token backed by an exact Figma v1.4 hex specification.
struct VIPColorToken: Equatable, Hashable, Sendable {
    let hex: String
    let rgb: UInt32
    let variableID: String

    var red: Double { Double((rgb >> 16) & 0xFF) / 255.0 }
    var green: Double { Double((rgb >> 8) & 0xFF) / 255.0 }
    var blue: Double { Double(rgb & 0xFF) / 255.0 }

    var color: Color {
        Color(.sRGB, red: red, green: green, blue: blue, opacity: 1.0)
    }
}

/// Platform-independent font weight token for deterministic testing and SwiftUI mapping.
enum VIPFontWeight: String, Equatable, Hashable, Sendable {
    case regular
    case medium
    case semibold
    case bold

    var swiftUIWeight: Font.Weight {
        switch self {
        case .regular: return .regular
        case .medium: return .medium
        case .semibold: return .semibold
        case .bold: return .bold
        }
    }
}

/// Platform-independent Dynamic Type text style token for deterministic testing and SwiftUI mapping.
enum VIPTextStyle: String, Equatable, Hashable, Sendable {
    case title3
    case callout
    case subheadline
    case footnote
    case caption

    var swiftUITextStyle: Font.TextStyle {
        switch self {
        case .title3: return .title3
        case .callout: return .callout
        case .subheadline: return .subheadline
        case .footnote: return .footnote
        case .caption: return .caption
        }
    }
}

/// Dynamic-Type-friendly typography token aligned with Figma v1.4 Inter scale mapped to SF Pro.
struct VIPTypographyToken: Equatable, Hashable, Sendable {
    let size: Double
    let weight: VIPFontWeight
    let role: String
    let textStyle: VIPTextStyle

    var swiftUITextStyle: Font.TextStyle {
        textStyle.swiftUITextStyle
    }

    var font: Font {
        .system(swiftUITextStyle, design: .default, weight: weight.swiftUIWeight)
    }
}

/// Verified Figma v1.4 color palette (`u5VhqlWLxFtkC5CTK7bm50`, canvas `78:664`).
enum VIPThemeColors {
    static let canvasBackground = VIPColorToken(
        hex: "#0C1320", rgb: 0x0C1320, variableID: "VariableID:11:20"
    )
    static let surfacePanel = VIPColorToken(
        hex: "#151E2E", rgb: 0x151E2E, variableID: "VariableID:11:21"
    )
    static let elevatedCard = VIPColorToken(
        hex: "#243448", rgb: 0x243448, variableID: "VariableID:11:23"
    )
    static let primaryText = VIPColorToken(
        hex: "#F1F5FA", rgb: 0xF1F5FA, variableID: "VariableID:11:25"
    )
    static let secondaryText = VIPColorToken(
        hex: "#A6B7C9", rgb: 0xA6B7C9, variableID: "VariableID:11:26"
    )
    static let accentForeground = VIPColorToken(
        hex: "#66D9D1", rgb: 0x66D9D1, variableID: "VariableID:11:27"
    )
    static let accentSurface = VIPColorToken(
        hex: "#173E45", rgb: 0x173E45, variableID: "VariableID:11:28"
    )
    static let warningForeground = VIPColorToken(
        hex: "#F2C16E", rgb: 0xF2C16E, variableID: "VariableID:11:29"
    )
    static let warningSurface = VIPColorToken(
        hex: "#4B3826", rgb: 0x4B3826, variableID: "VariableID:11:30"
    )
}

/// Geometry, corner radius, and spacing tokens from Figma v1.4.
enum VIPSpacingTokens {
    /// Internal component spacing (`VariableID:11:37`).
    static let componentGap: Double = 8
    /// Compact workspace panel gap.
    static let panelGapCompact: Double = 12
    /// Wide workspace panel gap.
    static let panelGapWide: Double = 18
    /// Pill, tab, candidate card, and proposal item corner radius (`VariableID:11:39`).
    static let controlCornerRadius: Double = 10
    /// Workspace panel and container card corner radius.
    static let panelCornerRadius: Double = 12
}

/// Typography scale matching Figma v1.4 (`Inter` -> macOS SF Pro / system sans).
enum VIPTypographyScale {
    static let brandWide = VIPTypographyToken(size: 19, weight: .semibold, role: "brandWide", textStyle: .title3)
    static let brandCompact = VIPTypographyToken(size: 18, weight: .semibold, role: "brandCompact", textStyle: .title3)
    static let navTab = VIPTypographyToken(size: 12, weight: .medium, role: "navTab", textStyle: .subheadline)
    static let statusPill = VIPTypographyToken(size: 11, weight: .medium, role: "statusPill", textStyle: .footnote)
    static let cardTitle = VIPTypographyToken(size: 13, weight: .medium, role: "cardTitle", textStyle: .callout)
    static let cardDescription = VIPTypographyToken(size: 12, weight: .medium, role: "cardDescription", textStyle: .subheadline)
    static let cardMetadata = VIPTypographyToken(size: 11, weight: .medium, role: "cardMetadata", textStyle: .caption)
}

/// Top-level Figma v1.4 design token namespace.
enum VIPDesignTokens {
    static let figmaFileKey = "u5VhqlWLxFtkC5CTK7bm50"
    static let figmaCanvasNodeID = "78:664"
}
