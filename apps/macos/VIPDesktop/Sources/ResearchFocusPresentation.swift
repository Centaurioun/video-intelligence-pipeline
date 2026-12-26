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

enum ResearchResultProjection {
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
}

struct ResearchSourceCatalogState {
    static let pageSize = 100

    enum Phase: Equatable, Sendable {
        case idle
        case loading
        case loaded
        case generationChanged
        case unavailable
    }

    enum PageOutcome: Equatable, Sendable {
        case accepted
        case generationChanged
        case invalid
    }

    struct PageReply {
        let libraryID: String?
        let generation: String?
        let offset: Int?
        let items: [ManagedLibraryReply.CatalogSource]?
        let total: Int?

        init(
            libraryID: String?,
            generation: String?,
            offset: Int?,
            items: [ManagedLibraryReply.CatalogSource]?,
            total: Int?
        ) {
            self.libraryID = libraryID
            self.generation = generation
            self.offset = offset
            self.items = items
            self.total = total
        }

        init(_ reply: ManagedLibraryReply) {
            self.init(
                libraryID: reply.library_id,
                generation: reply.generation,
                offset: reply.offset,
                items: reply.items,
                total: reply.total
            )
        }
    }

    private(set) var sources: [ManagedLibraryReply.CatalogSource] = []
    private(set) var total: Int?
    private(set) var phase: Phase = .idle

    var nextOffset: Int { sources.count }

    var hasMorePages: Bool {
        guard let total else { return false }
        return sources.count < total
    }

    var canRetry: Bool {
        phase == .unavailable || phase == .generationChanged
    }

    var unresolvedSourceStatus: String {
        switch phase {
        case .generationChanged:
            return "Source catalog generation changed; refresh the library."
        case .unavailable:
            if let total, !sources.isEmpty {
                return "Source catalog unavailable after loading \(sources.count) of \(total) sources."
            }
            return "Source catalog unavailable."
        case .idle, .loading:
            if let total, total > 0 {
                return "Loading source catalog (\(sources.count) of \(total) sources)…"
            }
            return "Loading source catalog…"
        case .loaded:
            guard let total, total > 0 else {
                return "No indexed source context is available."
            }
            if sources.count < total {
                return "Selected source not yet loaded (\(sources.count) of \(total) sources loaded)."
            }
            return "Selected source is not present in the current catalog."
        }
    }

    func sourceContext(for hit: ManagedLibraryReply.Hit?) -> ManagedLibraryReply.CatalogSource? {
        guard let hit else { return nil }
        return ResearchResultProjection.sourceContext(in: sources, for: hit)
    }

    func shouldLoadNextPage(for selectedHit: ManagedLibraryReply.Hit?) -> Bool {
        guard phase != .unavailable, phase != .generationChanged else { return false }
        guard let total else { return true }
        guard let selectedHit, sources.count < total else { return false }
        return sourceContext(for: selectedHit) == nil
    }

    mutating func reset() {
        sources = []
        total = nil
        phase = .idle
    }

    mutating func beginLoading() {
        phase = .loading
    }

    mutating func prepareForRetry() {
        if phase == .generationChanged {
            sources = []
            total = nil
        }
        phase = .loading
    }

    mutating func markUnavailable() {
        phase = .unavailable
    }

    @discardableResult
    mutating func applyPage(
        _ reply: PageReply,
        expectedOffset: Int,
        context: PersonalSourceRequestContext
    ) -> PageOutcome {
        guard reply.libraryID == context.libraryID else {
            phase = .unavailable
            return .invalid
        }
        guard context.acceptsCatalogGeneration(reply.generation) else {
            phase = .generationChanged
            return .generationChanged
        }
        guard let validated = validatedPage(reply, expectedOffset: expectedOffset) else {
            phase = .unavailable
            return .invalid
        }
        sources.append(contentsOf: validated.items)
        total = validated.total
        phase = .loaded
        return .accepted
    }

    private func validatedPage(
        _ reply: PageReply,
        expectedOffset: Int
    ) -> (items: [ManagedLibraryReply.CatalogSource], total: Int)? {
        guard expectedOffset >= 0,
              expectedOffset == sources.count,
              reply.offset == expectedOffset,
              let page = reply.items,
              let count = reply.total,
              page.count <= Self.pageSize else {
            return nil
        }
        let (endOffset, overflow) = expectedOffset.addingReportingOverflow(page.count)
        guard !overflow, count >= endOffset else { return nil }
        guard count == expectedOffset || !page.isEmpty else { return nil }
        if let existingTotal = total, existingTotal != count { return nil }
        return (page, count)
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
