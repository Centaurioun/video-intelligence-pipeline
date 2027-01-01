import AVFoundation
import SwiftUI

enum ResearchFocusContent: Equatable {
    case standard
    case selectedDetail
    case noSelection
}

struct ResearchFocusPresentation: Equatable {
    var isRequested = false

    static func steppedSampleIndex(current: Int, delta: Int, count: Int) -> Int? {
        guard count > 0, current >= 0, current < count, delta == -1 || delta == 1 else { return nil }
        return min(count - 1, max(0, current + delta))
    }

    func content(section: WorkspaceSection, layout: WorkspaceLayout, hasSelection: Bool) -> ResearchFocusContent {
        guard isRequested, section == .search, layout == .research else { return .standard }
        return hasSelection ? .selectedDetail : .noSelection
    }
}

enum ResearchFocusScope: String, CaseIterable, Identifiable, Equatable, Sendable {
    case sameOccurrence = "Same source"
    case allRankedHits = "All ranked results"

    var id: Self { self }
}

enum ResearchResultProjection {
    static func focusItems(
        hits: [ManagedLibraryReply.Hit],
        selectedHit: ManagedLibraryReply.Hit?,
        scope: ResearchFocusScope
    ) -> [ManagedLibraryReply.Hit] {
        switch scope {
        case .sameOccurrence:
            guard let selectedHit else { return [] }
            return orderedCandidateLocalSamples(
                hits,
                selectedOccurrenceID: selectedHit.occurrence_id,
                selectedStreamIndex: selectedHit.stream_index
            )
        case .allRankedHits:
            return hits
        }
    }

    static func steppedHit(
        in items: [ManagedLibraryReply.Hit],
        currentHitID: String?,
        delta: Int
    ) -> ManagedLibraryReply.Hit? {
        guard !items.isEmpty,
              let currentHitID,
              let currentIndex = items.firstIndex(where: { $0.id == currentHitID }),
              let nextIndex = ResearchFocusPresentation.steppedSampleIndex(
                  current: currentIndex,
                  delta: delta,
                  count: items.count
              ) else {
            return nil
        }
        return items[nextIndex]
    }

    static func focusAnnouncement(
        for hit: ManagedLibraryReply.Hit,
        index: Int,
        count: Int,
        scope: ResearchFocusScope
    ) -> String {
        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? hit.occurrence_id
        let scopeLabel = scope == .sameOccurrence ? "same source" : "all ranked results"
        return "\(sourceLabel), \(hit.windowTiming), \(index + 1) of \(count) in \(scopeLabel)"
    }

    static func orderedCandidateLocalSamples(_ hits: [ManagedLibraryReply.Hit], selectedOccurrenceID: String,
                                             selectedStreamIndex: Int?) -> [ManagedLibraryReply.Hit] {
        guard let selectedStreamIndex else { return [] }
        let sameStream = candidateLocalHits(hits, selectedOccurrenceID: selectedOccurrenceID,
                                            selectedStreamIndex: selectedStreamIndex)
        let timed = sameStream.compactMap { hit -> (ManagedLibraryReply.Hit, CMTime, CMTime)? in
            guard let start = exactTime(pts: hit.start_pts, numerator: hit.timebase_num, denominator: hit.timebase_den),
                  let end = exactTime(pts: hit.end_pts_exclusive, numerator: hit.timebase_num,
                                      denominator: hit.timebase_den) else { return nil }
            return (hit, start, end)
        }
        guard timed.count == sameStream.count else { return [] }
        return timed.sorted {
            let startOrder = CMTimeCompare($0.1, $1.1)
            if startOrder != 0 { return startOrder < 0 }
            let endOrder = CMTimeCompare($0.2, $1.2)
            if endOrder != 0 { return endOrder < 0 }
            return $0.0.window_fingerprint < $1.0.window_fingerprint
        }.map(\.0)
    }

    static func shouldLoadNextSamplePage(selectedWindowFingerprint: String?, loadedWindowFingerprints: Set<String>,
                                         loadedCount: Int, totalCount: Int) -> Bool {
        guard let selectedWindowFingerprint, !selectedWindowFingerprint.isEmpty,
              loadedCount >= 0, totalCount >= loadedCount else { return false }
        return loadedCount < totalCount && !loadedWindowFingerprints.contains(selectedWindowFingerprint)
    }

    static func candidateLocalHits(_ hits: [ManagedLibraryReply.Hit], selectedOccurrenceID: String,
                                   selectedStreamIndex: Int?) -> [ManagedLibraryReply.Hit] {
        guard let selectedStreamIndex else { return [] }
        return candidateLocalHits(hits, selectedOccurrenceID: selectedOccurrenceID)
            .filter { $0.stream_index == selectedStreamIndex }
    }

    static func candidateLocalHits(_ hits: [ManagedLibraryReply.Hit], selectedOccurrenceID: String) -> [ManagedLibraryReply.Hit] {
        guard !selectedOccurrenceID.isEmpty else { return [] }
        return hits.filter { $0.occurrence_id == selectedOccurrenceID }
    }

    private static func exactTime(pts: Int64, numerator: Int64, denominator: Int64) -> CMTime? {
        guard numerator > 0, denominator > 0, denominator <= Int64(Int32.max) else { return nil }
        let (value, overflow) = pts.multipliedReportingOverflow(by: numerator)
        guard !overflow else { return nil }
        return CMTime(value: value, timescale: Int32(denominator))
    }

    static func sourceContext(in sources: [ManagedLibraryReply.CatalogSource],
                              for hit: ManagedLibraryReply.Hit) -> ManagedLibraryReply.CatalogSource? {
        sources.first { source in
            source.occurrence_id == hit.occurrence_id &&
                (hit.source_revision_id == nil || source.source_revision_id == hit.source_revision_id)
        }
    }

    static func catalogLookupArguments(
        libraryID: String,
        for hit: ManagedLibraryReply.Hit
    ) -> [String: Any]? {
        guard !libraryID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !hit.occurrence_id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            return nil
        }
        var arguments: [String: Any] = [
            "library_id": libraryID,
            "occurrence_id": hit.occurrence_id,
            "limit": 1,
            "offset": 0,
        ]
        if let revisionID = hit.source_revision_id,
           !revisionID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            arguments["source_revision_id"] = revisionID
        }
        return arguments
    }
}

enum ResearchSourceCatalogStatus: Equatable, Sendable {
    case loading
    case loaded
    case notFound
    case generationChanged
    case unavailable

    var message: String {
        switch self {
        case .loading:
            "Loading source context…"
        case .loaded:
            "Source context loaded."
        case .notFound:
            "Selected source is not present in the published catalog."
        case .generationChanged:
            "Source catalog generation changed; refresh the library."
        case .unavailable:
            "Source catalog unavailable."
        }
    }
}

struct ResearchSourceCatalogCache: Equatable {
    struct SourceIdentity: Equatable, Hashable {
        let occurrenceID: String
        let sourceRevisionID: String?

        init(hit: ManagedLibraryReply.Hit) {
            self.occurrenceID = hit.occurrence_id
            self.sourceRevisionID = hit.source_revision_id
        }
    }

    private(set) var libraryID = ""
    private(set) var generation = ""
    private(set) var sources: [ManagedLibraryReply.CatalogSource] = []
    private(set) var status: ResearchSourceCatalogStatus = .loading
    private(set) var lastLookedUpIdentity: SourceIdentity?

    mutating func bind(libraryID: String, generation: String) -> Bool {
        guard self.libraryID != libraryID || self.generation != generation else { return false }
        self.libraryID = libraryID
        self.generation = generation
        sources = []
        status = .loading
        lastLookedUpIdentity = nil
        return true
    }

    func source(for hit: ManagedLibraryReply.Hit) -> ManagedLibraryReply.CatalogSource? {
        ResearchResultProjection.sourceContext(in: sources, for: hit)
    }

    mutating func beginLookup(for hit: ManagedLibraryReply.Hit) -> Bool {
        let identity = SourceIdentity(hit: hit)
        if source(for: hit) != nil {
            lastLookedUpIdentity = identity
            status = .loaded
            return false
        }
        lastLookedUpIdentity = identity
        status = .loading
        return true
    }

    mutating func applyReply(
        _ reply: ManagedLibraryReply,
        expectedLibraryID: String,
        expectedGeneration: String,
        for hit: ManagedLibraryReply.Hit
    ) {
        guard libraryID == expectedLibraryID, generation == expectedGeneration else { return }
        let identity = SourceIdentity(hit: hit)
        lastLookedUpIdentity = identity
        guard reply.library_id == expectedLibraryID, reply.generation == expectedGeneration else {
            status = .generationChanged
            return
        }
        guard reply.offset == 0, let page = reply.items else {
            status = .unavailable
            return
        }
        guard let matched = ResearchResultProjection.sourceContext(in: page, for: hit) else {
            status = .notFound
            return
        }
        if !sources.contains(where: {
            $0.occurrence_id == matched.occurrence_id &&
                $0.source_revision_id == matched.source_revision_id
        }) {
            sources.append(matched)
        }
        status = .loaded
    }

    mutating func markUnavailable(
        expectedLibraryID: String,
        expectedGeneration: String,
        for hit: ManagedLibraryReply.Hit? = nil
    ) {
        guard libraryID == expectedLibraryID, generation == expectedGeneration else { return }
        if let hit {
            lastLookedUpIdentity = SourceIdentity(hit: hit)
        }
        status = .unavailable
    }

    func statusMessage(for hit: ManagedLibraryReply.Hit?) -> String {
        if let hit, source(for: hit) != nil {
            return ResearchSourceCatalogStatus.loaded.message
        }
        if status == .generationChanged {
            return ResearchSourceCatalogStatus.generationChanged.message
        }
        guard let hit else {
            return status == .loaded ? ResearchSourceCatalogStatus.loading.message : status.message
        }
        if lastLookedUpIdentity == SourceIdentity(hit: hit), status != .loaded {
            return status.message
        }
        return ResearchSourceCatalogStatus.loading.message
    }
}

struct ResearchFocusControl: View {
    @Binding var isRequested: Bool

    var body: some View {
        Button {
            isRequested.toggle()
        } label: {
            Label(
                isRequested ? "Exit Focus" : "Focus",
                systemImage: isRequested ? "arrow.down.right.and.arrow.up.left" : "arrow.up.left.and.arrow.down.right"
            )
        }
        .accessibilityAddTraits(isRequested ? .isSelected : [])
        .help(isRequested ? "Exit Research Focus" : "Focus the selected research result")
    }
}

struct ResearchFocusContainer<Standard: View, Detail: View>: View {
    let content: ResearchFocusContent
    private let standard: Standard
    private let detail: Detail

    init(
        content: ResearchFocusContent,
        @ViewBuilder standard: () -> Standard,
        @ViewBuilder detail: () -> Detail
    ) {
        self.content = content
        self.standard = standard()
        self.detail = detail()
    }

    @ViewBuilder
    var body: some View {
        switch content {
        case .standard:
            standard
        case .selectedDetail:
            detail
        case .noSelection:
            ContentUnavailableView(
                "No selection",
                systemImage: "scope",
                description: Text("Select a research result to focus its details.")
            )
        }
    }
}
