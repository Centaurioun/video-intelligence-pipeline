import Foundation
import SwiftUI
import CoreGraphics

struct LibraryPageFilter: Equatable {
    var text = ""
    var sourceAvailability: String?
    var indexEvidenceState: String?
    var contactSheetAvailability: String?

    func matches(_ source: BridgeSource) -> Bool {
        let query = text.trimmingCharacters(in: .whitespacesAndNewlines)
        let textMatches = query.isEmpty || [source.occurrence_id, Optional(source.revision_id)]
            .compactMap { $0 }.contains { $0.localizedCaseInsensitiveContains(query) }
        return textMatches
            && (sourceAvailability == nil || source.source_availability == sourceAvailability)
            && (indexEvidenceState == nil || source.index_evidence_state == indexEvidenceState)
            && (contactSheetAvailability == nil || source.preview_availability == contactSheetAvailability)
    }

    var isEmpty: Bool { text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty && sourceAvailability == nil && indexEvidenceState == nil && contactSheetAvailability == nil }
}

struct LibraryCatalogFilterState: Equatable {
    var draft = LibraryPageFilter()
    var applied = LibraryPageFilter()

    var canClear: Bool { !draft.isEmpty || !applied.isEmpty }
}

struct LibraryPreviewMetadata: Equatable {
    let kind: String
    let streamIndex: Int
    let layout: String
    let requestedOffsets: [Double]
    let timingBasis: String

    static func accepted(envelopeStatus: String?, resultStatus: String?, availability: String?, requestedKind: String, responseKind: String?, streamIndex: Int?, layout: String?, frameCount: Int?, offsets: [Double]?, timingBasis: String?) -> LibraryPreviewMetadata? {
        guard let streamIndex, let layout, let frameCount, let offsets, let timingBasis,
              envelopeStatus == "OK", resultStatus == "OK", availability == "AVAILABLE",
              responseKind == requestedKind,
              (requestedKind == "CONTACT_SHEET" || requestedKind == "FILMSTRIP"),
              (layout == "3x2" || layout == "6x1"), frameCount == 6, offsets.count == 6,
              (requestedKind != "CONTACT_SHEET" || layout == "3x2"),
              (requestedKind != "FILMSTRIP" || layout == "6x1"),
              offsets.allSatisfy({ $0.isFinite && $0 >= 0 }),
              timingBasis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" else { return nil }
        return LibraryPreviewMetadata(kind: requestedKind, streamIndex: streamIndex, layout: layout, requestedOffsets: offsets, timingBasis: timingBasis)
    }
}

struct LibrarySourcePresentationIdentity: Equatable, Hashable {
    let occurrenceID: String?
    let occurrenceIdentityState: String?
    let revisionID: String
    let sourceSHA256: String
    let streamIndex: Int
}

struct LibrarySourceSamplePresentationIdentity: Hashable {
    let source: LibrarySourcePresentationIdentity
    let sampleID: String
}

enum LibrarySourceSampleGroups {
    static let maximumVisibleSamples = 8

    // Projects one chronological group without expanding beyond the mounted item bound.
    static func visibleRange(sampleCount: Int, groupIndex: Int) -> Range<Int> {
        let count = max(0, sampleCount)
        let groups = max(1, (count + maximumVisibleSamples - 1) / maximumVisibleSamples)
        let boundedGroup = min(max(0, groupIndex), groups - 1)
        let start = min(count, boundedGroup * maximumVisibleSamples)
        return start..<min(count, start + maximumVisibleSamples)
    }

    static func project(
        samples: [MediaSample], sourceIdentity: LibrarySourcePresentationIdentity, groupIndex: Int
    ) -> [LibrarySourceSampleTile] {
        let range = visibleRange(sampleCount: samples.count, groupIndex: groupIndex)
        return range.map { index in
            LibrarySourceSampleTile(
                identity: LibrarySourceSamplePresentationIdentity(source: sourceIdentity, sampleID: samples[index].sampleID),
                globalIndex: index,
                sample: samples[index]
            )
        }
    }
}

struct LibrarySourceSampleTile: Identifiable, Equatable {
    let identity: LibrarySourceSamplePresentationIdentity
    let globalIndex: Int
    let sample: MediaSample
    var id: LibrarySourceSamplePresentationIdentity { identity }
}

struct LibrarySourceMediaDisplayPresentation {
    let image: CGImage
    let identity: LibrarySourceSamplePresentationIdentity?
    let sample: MediaSample?
    let isHover: Bool
}

struct LibraryPreviewRequest: Equatable {
    let requestID: UUID
    let sourceIdentity: LibrarySourcePresentationIdentity
    let startupContextID: UUID
    let kind: String
}

struct LibraryPreviewPresentation<Preview> {
    static var initialStatus: String { "Select a source to inspect its cached preview." }

    private(set) var selectedIdentity: LibrarySourcePresentationIdentity?
    private(set) var activeRequest: LibraryPreviewRequest?
    private(set) var preview: Preview?
    private(set) var previewStatus = LibraryPreviewPresentation<Preview>.initialStatus
    private(set) var metadata: LibraryPreviewMetadata?

    mutating func select(_ identity: LibrarySourcePresentationIdentity?) {
        guard selectedIdentity != identity else { return }
        selectedIdentity = identity
        activeRequest = nil
        preview = nil
        metadata = nil
        previewStatus = Self.initialStatus
    }

    mutating func beginRequest(
        for identity: LibrarySourcePresentationIdentity,
        startupContextID: UUID,
        kind: String = "CONTACT_SHEET"
    ) -> LibraryPreviewRequest {
        select(identity)
        let request = LibraryPreviewRequest(
            requestID: UUID(), sourceIdentity: identity, startupContextID: startupContextID, kind: kind
        )
        activeRequest = request
        return request
    }

    mutating func invalidateForStartupContextChange() {
        selectedIdentity = nil
        activeRequest = nil
        preview = nil
        metadata = nil
        previewStatus = Self.initialStatus
    }

    mutating func applyResponse(
        _ request: LibraryPreviewRequest,
        selectedIdentity: LibrarySourcePresentationIdentity?,
        startupContextID: UUID,
        responseKind: String?,
        responseStreamIndex: Int?,
        metadata: LibraryPreviewMetadata? = nil,
        preview: Preview?,
        status: String
    ) -> Bool {
        guard activeRequest == request,
              selectedIdentity == request.sourceIdentity,
              self.selectedIdentity == request.sourceIdentity,
              startupContextID == request.startupContextID else { return false }
        activeRequest = nil
        let isAdmissible = responseKind == request.kind
            && responseStreamIndex == request.sourceIdentity.streamIndex
            && preview != nil
            && metadata?.kind == request.kind
            && metadata?.streamIndex == request.sourceIdentity.streamIndex
        self.preview = isAdmissible ? preview : nil
        self.metadata = isAdmissible ? metadata : nil
        previewStatus = isAdmissible ? status : "Cached preview unavailable for this revision."
        return true
    }

    mutating func setPreview(_ preview: Preview?, status: String) {
        self.preview = preview
        if preview == nil { metadata = nil }
        previewStatus = status
    }

    mutating func setPreview(_ preview: Preview?, metadata: LibraryPreviewMetadata?, status: String) {
        self.preview = preview
        self.metadata = preview == nil ? nil : metadata
        previewStatus = status
    }

    mutating func markLoading(kind: String) {
        preview = nil
        metadata = nil
        previewStatus = "Loading cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet")…"
    }
}

enum PlaybackPresentationOwner: Equatable {
    case library(LibrarySourcePresentationIdentity)
    case candidate(String)

    func owns(_ requestedOwner: PlaybackPresentationOwner?) -> Bool {
        self == requestedOwner
    }
}

enum WorkspaceInteractionPolicy {
    static func canChangeIdentity(isWorking: Bool) -> Bool { !isWorking }
}

/// Formats source-native PTS, rational timebase, and stream integers as plain ungrouped ASCII digits
/// so SwiftUI `LocalizedStringKey` interpolation never inserts locale grouping separators.
enum SourceTimingFormatting {
    static func pointSummary<P: BinaryInteger, N: BinaryInteger, D: BinaryInteger, S: BinaryInteger>(
        pts: P, timebaseNumerator: N, timebaseDenominator: D, streamIndex: S
    ) -> String {
        "PTS \(pts) · timebase \(timebaseNumerator)/\(timebaseDenominator) · stream \(streamIndex)"
    }

    static func windowSummary<A: BinaryInteger, B: BinaryInteger, N: BinaryInteger, D: BinaryInteger>(
        startPTS: A, endPTSExclusive: B, timebaseNumerator: N, timebaseDenominator: D, evidenceClass: String?
    ) -> String {
        let timing = "PTS \(startPTS)..<\(endPTSExclusive) · timebase \(timebaseNumerator)/\(timebaseDenominator)"
        return evidenceClass.map { timing + " · " + $0 } ?? timing
    }

    static func sampleTiming<P: BinaryInteger, N: BinaryInteger, D: BinaryInteger>(
        pts: P, timebaseNumerator: N, timebaseDenominator: D, includeTimebaseLabel: Bool = true
    ) -> String {
        includeTimebaseLabel
            ? "PTS \(pts) · timebase \(timebaseNumerator)/\(timebaseDenominator)"
            : "PTS \(pts) · \(timebaseNumerator)/\(timebaseDenominator)"
    }

    static func seekInProgress<P: BinaryInteger, N: BinaryInteger, D: BinaryInteger>(
        pts: P, timebaseNumerator: N, timebaseDenominator: D
    ) -> String {
        "Playback authorized · seeking to source PTS \(pts) at timebase \(timebaseNumerator)/\(timebaseDenominator)…"
    }

    static func seekCompleted<P: BinaryInteger, N: BinaryInteger, D: BinaryInteger>(
        pts: P, timebaseNumerator: N, timebaseDenominator: D
    ) -> String {
        "Source seek completed · PTS \(pts) · timebase \(timebaseNumerator)/\(timebaseDenominator)."
    }
}

enum WorkspaceLayout: String, CaseIterable, Codable, Identifiable {
    case gallery = "Gallery"
    case discovery = "Discovery"
    case research = "Research"

    var id: String { rawValue }
}

enum WorkspaceDisplay: String, CaseIterable, Codable, Identifiable {
    case cards = "Cards"
    case list = "List"
    case filmstrip = "Filmstrip"
    case contactSheet = "Contact sheet"

    var id: String { rawValue }
    var title: String { self == .cards ? "Gallery" : rawValue }
}

enum WorkspaceAppearance: String, CaseIterable, Codable, Identifiable {
    case system = "System"
    case light = "Light"
    case dark = "Dark"
    var id: String { rawValue }
    var colorScheme: ColorScheme? {
        switch self { case .system: nil; case .light: .light; case .dark: .dark }
    }
}

enum WorkspaceDensity: String, CaseIterable, Codable, Identifiable {
    case comfortable = "Comfortable"
    case compact = "Compact"
    var id: String { rawValue }
}

struct WorkspacePresentation: Equatable {
    static let minimumWindowWidth = 900.0
    static let minimumWindowHeight = 620.0
    var layout: WorkspaceLayout = .discovery
    var display: WorkspaceDisplay = .cards
    var inspectorOpen = true
    var appearance: WorkspaceAppearance = .system
    var density: WorkspaceDensity = .comfortable

    mutating func applyPreset(_ layout: WorkspaceLayout) {
        self = WorkspacePresentation(
            layout: layout, display: layout == .research ? .filmstrip : .cards,
            inspectorOpen: layout != .gallery, appearance: appearance,
            density: layout == .research ? .compact : .comfortable
        )
    }

    func leadingPaneWidth(availableWidth: Double) -> Double {
        guard availableWidth.isFinite, availableWidth > 0 else { return 0 }
        guard inspectorOpen else { return availableWidth }
        guard availableWidth >= 640 else { return availableWidth / 2 }

        let fraction: Double = switch layout {
        case .gallery: 0.78
        case .discovery: 0.55
        case .research: 0.36
        }
        return min(max(availableWidth * fraction, 320), availableWidth - 320)
    }
}

struct WorkspacePreferenceRecord: Codable, Equatable {
    private enum CodingKeys: String, CodingKey, CaseIterable {
        case version, appearance, layout, display, density, inspectorOpen
    }
    static let currentVersion = 1
    let version: Int
    let appearance: WorkspaceAppearance
    let layout: WorkspaceLayout
    let display: WorkspaceDisplay
    let density: WorkspaceDensity
    let inspectorOpen: Bool

    init(_ presentation: WorkspacePresentation) {
        version = Self.currentVersion
        appearance = presentation.appearance
        layout = presentation.layout
        display = presentation.display
        density = presentation.density
        inspectorOpen = presentation.inspectorOpen
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        guard Set(container.allKeys) == Set(CodingKeys.allCases) else {
            throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath,
                                                     debugDescription: "Unexpected preference fields"))
        }
        version = try container.decode(Int.self, forKey: .version)
        appearance = try container.decode(WorkspaceAppearance.self, forKey: .appearance)
        layout = try container.decode(WorkspaceLayout.self, forKey: .layout)
        display = try container.decode(WorkspaceDisplay.self, forKey: .display)
        density = try container.decode(WorkspaceDensity.self, forKey: .density)
        inspectorOpen = try container.decode(Bool.self, forKey: .inspectorOpen)
    }

    var presentation: WorkspacePresentation {
        WorkspacePresentation(layout: layout, display: display, inspectorOpen: inspectorOpen,
                             appearance: appearance, density: density)
    }
}

final class WorkspacePreferenceStore {
    static let key = "vip.desktop.ui-preferences.v1"
    private let defaults: UserDefaults?
    private var transientData: Data?
    init(defaults: UserDefaults? = nil) { self.defaults = defaults }

    func load() -> WorkspacePresentation {
        guard let data = (defaults?.data(forKey: Self.key) ?? transientData), data.count <= 512,
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              Set(object.keys) == Set(["version", "appearance", "layout", "display", "density", "inspectorOpen"]),
              let record = try? JSONDecoder().decode(WorkspacePreferenceRecord.self, from: data),
              record.version == WorkspacePreferenceRecord.currentVersion else { return WorkspacePresentation() }
        return record.presentation
    }

    func save(_ presentation: WorkspacePresentation) {
        let record = WorkspacePreferenceRecord(presentation)
        guard let data = try? JSONEncoder().encode(record), data.count <= 512 else { return }
        if let defaults { defaults.set(data, forKey: Self.key) }
        else { transientData = data }
    }
}

enum WorkspaceEntryAction: Equatable {
    case none
    case loadLibrary
    case loadCollections
    case loadIndexStatus
}

extension WorkspaceSection {
    var navigationTitle: String {
        switch self {
        case .library: "Library"
        case .search: "Discover"
        case .collections: "Collections"
        case .indexManager: "Index & System"
        case .settings: "Settings"
        }
    }

    var entryAction: WorkspaceEntryAction {
        switch self {
        case .library: .loadLibrary
        case .search, .settings: .none
        case .collections: .loadCollections
        case .indexManager: .loadIndexStatus
        }
    }
}
