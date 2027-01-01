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

    static let sourceCatalogPageLimit = 100
    static let automaticSourceCatalogPageCap = 5

    static func shouldLoadNextCatalogPage(_ input: ResearchSourceCatalogPaginationInput) -> Bool {
        guard input.pageCap > 0, input.pagesFetched >= 0, input.pagesFetched < input.pageCap else {
            return false
        }
        guard input.state.failure == nil, input.state.loadedCount >= 0 else {
            return false
        }
        if !input.state.hasLoadedFirstPage {
            return input.state.loadedCount == 0
        }
        guard input.hasSelectedHit, !input.hasSelectedSource else {
            return false
        }
        return input.state.loadedCount < input.state.totalCount
    }

    static func validateCatalogPage(
        context: PersonalSourceRequestContext,
        expectedOffset: Int,
        pageLimit: Int,
        reply: ResearchSourceCatalogPageReply
    ) -> ResearchSourceCatalogPageValidation {
        guard context.acceptsCatalogGeneration(reply.generation) else {
            return .generationMismatch
        }
        guard reply.libraryID == context.libraryID,
              reply.offset == expectedOffset,
              let itemCount = reply.itemCount,
              let total = reply.total else {
            return .invalidResponse
        }
        let validCount = itemCount >= 0 && itemCount <= pageLimit
        let validTotal = total >= expectedOffset + itemCount && (total == expectedOffset || itemCount > 0)
        return validCount && validTotal ? .accept(totalCount: total) : .invalidResponse
    }

    static func canLoadMoreCatalogSources(_ state: ResearchSourceCatalogPageState) -> Bool {
        state.hasMoreSources && !state.isLoading && state.failure != .generationChanged
    }

    static func missingSourceCatalogStatus(for state: ResearchSourceCatalogPageState) -> String {
        if let failure = state.failure {
            return failureStatus(for: failure, state: state)
        }
        if state.isLoading || !state.hasLoadedFirstPage {
            return state.hasLoadedFirstPage
                ? "Loading more sources (\(state.loadedCount) of \(state.totalCount) loaded)…"
                : "Loading source catalog…"
        }
        if state.hasMoreSources {
            return "Loaded \(state.loadedCount) of \(state.totalCount) sources; selected source context is not in the loaded pages yet."
        }
        return state.totalCount == 0
            ? "No indexed source context is available."
            : "Source context for the selected moment was not found in \(state.totalCount) catalog sources."
    }

    static func loadMoreCatalogSourcesAccessibilityLabel(loadedCount: Int, totalCount: Int) -> String {
        "Load more sources, \(loadedCount) of \(totalCount) loaded"
    }

    private static func failureStatus(
        for failure: ResearchSourceCatalogFailure,
        state: ResearchSourceCatalogPageState
    ) -> String {
        switch failure {
        case .generationChanged:
            return "Source catalog generation changed; refresh the library."
        case .unavailable:
            return state.hasMoreSources
                ? "Source catalog unavailable after loading \(state.loadedCount) of \(state.totalCount) sources."
                : "Source catalog unavailable."
        }
    }
}

enum ResearchSourceCatalogFailure: Equatable, Sendable {
    case generationChanged
    case unavailable
}

struct ResearchSourceCatalogPageState: Equatable, Sendable {
    var loadedCount: Int = 0
    var totalCount: Int = 0
    var hasLoadedFirstPage: Bool = false
    var isLoading: Bool = false
    var failure: ResearchSourceCatalogFailure? = nil

    var hasMoreSources: Bool {
        hasLoadedFirstPage && loadedCount < totalCount
    }

    var isExhausted: Bool {
        hasLoadedFirstPage && loadedCount >= totalCount
    }
}

struct ResearchSourceCatalogPaginationInput: Equatable, Sendable {
    let state: ResearchSourceCatalogPageState
    let hasSelectedHit: Bool
    let hasSelectedSource: Bool
    let pagesFetched: Int
    var pageCap: Int = ResearchResultProjection.automaticSourceCatalogPageCap
}

struct ResearchSourceCatalogPageReply: Equatable, Sendable {
    let libraryID: String?
    let generation: String?
    let offset: Int?
    let itemCount: Int?
    let total: Int?
}

extension ResearchSourceCatalogPageReply {
    init(_ reply: ManagedLibraryReply) {
        self.init(
            libraryID: reply.library_id,
            generation: reply.generation,
            offset: reply.offset,
            itemCount: reply.items?.count,
            total: reply.total
        )
    }
}

enum ResearchSourceCatalogPageValidation: Equatable, Sendable {
    case accept(totalCount: Int)
    case generationMismatch
    case invalidResponse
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
