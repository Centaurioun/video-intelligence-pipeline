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

enum ResearchSourceContextStatus: Equatable {
    case loading
    case loaded
    case generationMismatch
    case unavailable
    case notFound

    var message: String {
        switch self {
        case .loading:
            "Loading source context…"
        case .loaded, .notFound:
            "Source context not found in the current library generation."
        case .generationMismatch:
            "Source catalog generation changed; refresh the library or retry."
        case .unavailable:
            "Source catalog unavailable."
        }
    }

    var allowsRetry: Bool {
        switch self {
        case .generationMismatch, .unavailable, .notFound:
            true
        case .loading, .loaded:
            false
        }
    }
}

struct ResearchSourceContextState: Equatable {
    private(set) var libraryID = ""
    private(set) var generation = ""
    private(set) var cachedSources: [String: ManagedLibraryReply.CatalogSource] = [:]
    private(set) var status: ResearchSourceContextStatus = .loading
    private(set) var activeRequest: PersonalSourceRequestContext?

    @discardableResult
    mutating func synchronizeScope(libraryID: String, generation: String) -> Bool {
        guard self.libraryID != libraryID || self.generation != generation else { return false }
        self.libraryID = libraryID
        self.generation = generation
        cachedSources = [:]
        activeRequest = nil
        status = .loading
        return true
    }

    func cachedSource(for hit: ManagedLibraryReply.Hit) -> ManagedLibraryReply.CatalogSource? {
        guard let source = cachedSources[hit.occurrence_id] else { return nil }
        return ResearchResultProjection.sourceContext(in: [source], for: hit)
    }

    func displayedStatus(for hit: ManagedLibraryReply.Hit?) -> ResearchSourceContextStatus {
        guard let hit else { return status }
        if cachedSource(for: hit) != nil { return .loaded }
        return status == .loaded ? .notFound : status
    }

    mutating func beginLookup(libraryID: String, generation: String,
                              hit: ManagedLibraryReply.Hit) -> PersonalSourceRequestContext? {
        synchronizeScope(libraryID: libraryID, generation: generation)
        guard !libraryID.isEmpty, !generation.isEmpty, !hit.occurrence_id.isEmpty else {
            activeRequest = nil
            status = .unavailable
            return nil
        }
        if cachedSource(for: hit) != nil {
            activeRequest = nil
            status = .loaded
            return nil
        }
        let context = PersonalSourceRequestContext(
            requestID: UUID(),
            libraryID: libraryID,
            generation: generation,
            occurrenceID: hit.occurrence_id,
            sourceRevisionID: hit.source_revision_id
        )
        activeRequest = context
        status = .loading
        return context
    }

    mutating func applyReply(_ reply: ManagedLibraryReply, for hit: ManagedLibraryReply.Hit,
                             context: PersonalSourceRequestContext, taskCancelled: Bool) {
        guard context.isCurrent(activeRequest, taskCancelled: taskCancelled) else { return }
        activeRequest = nil
        guard reply.library_id == context.libraryID else {
            status = .unavailable
            return
        }
        guard context.acceptsCatalogGeneration(reply.generation) else {
            cachedSources = [:]
            status = .generationMismatch
            return
        }
        guard reply.offset == 0, let page = reply.items, page.count <= 1 else {
            status = .unavailable
            return
        }
        if let total = reply.total, total < page.count {
            status = .unavailable
            return
        }
        if page.contains(where: { $0.occurrence_id != hit.occurrence_id }) {
            status = .unavailable
            return
        }
        guard let matched = ResearchResultProjection.sourceContext(in: page, for: hit) else {
            status = .notFound
            return
        }
        cachedSources[hit.occurrence_id] = matched
        status = .loaded
    }

    mutating func applyFailure(context: PersonalSourceRequestContext, taskCancelled: Bool) {
        guard context.isCurrent(activeRequest, taskCancelled: taskCancelled) else { return }
        activeRequest = nil
        status = .unavailable
    }

    mutating func invalidateRequests() {
        activeRequest = nil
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
