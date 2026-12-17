import Foundation

enum LibraryPageDirection {
    case first
    case previous
    case next
}

struct LibraryCatalogGeometry: Decodable, Equatable {
    let width: Int
    let height: Int
}

struct LibraryCatalogRow: Decodable, Identifiable, Equatable {
    let source_key: SourceKey?
    let label: String
    let presence_state: String
    let identity_state: String
    let index_state: String
    let preview_state: String
    let duration_seconds: Double?
    let time_basis: String?
    let geometry: LibraryCatalogGeometry?
    var rowID: Int = 0
    var id: Int { rowID }

    private enum CodingKeys: String, CodingKey {
        case source_key, label, presence_state, identity_state, index_state, preview_state
        case duration_seconds, time_basis, geometry
    }

    init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        source_key = try values.decodeIfPresent(SourceKey.self, forKey: .source_key)
        label = try values.decode(String.self, forKey: .label)
        presence_state = try values.decode(String.self, forKey: .presence_state)
        identity_state = try values.decode(String.self, forKey: .identity_state)
        index_state = try values.decode(String.self, forKey: .index_state)
        preview_state = try values.decode(String.self, forKey: .preview_state)
        duration_seconds = try values.decodeIfPresent(Double.self, forKey: .duration_seconds)
        time_basis = try values.decodeIfPresent(String.self, forKey: .time_basis)
        geometry = try values.decodeIfPresent(LibraryCatalogGeometry.self, forKey: .geometry)
        rowID = 0
    }

    var isActionable: Bool { identity_state == "VERIFIED" && source_key != nil }
    var displayName: String { label }

    func assignedRowID(_ rowID: Int) -> LibraryCatalogRow {
        var copy = self
        copy.rowID = rowID
        return copy
    }
}

struct LibraryCatalogPayload: Decodable {
    let status: String
    let items: [LibraryCatalogRow]
    let declared_count: Int
    let filtered_count: Int
    let offset: Int
    let limit: Int
    let scope: MediaCatalogScope
    let next_offset: Int?
}

struct BridgeLibraryScope: Decodable, Equatable {
    let basis: String
    let known_entry_count: Int
    let archive_coverage_state: String
}

struct MediaCatalogScope: Decodable, Equatable {
    let basis: String
    let declared_entry_count: Int
    let archive_coverage_state: String
}

enum LibraryScopeDisclosure: Equatable {
    case unobserved
    case currentManifest(knownEntryCount: Int)

    var disclosure: String {
        switch self {
        case .unobserved:
            "Manifest scope unavailable · archive coverage not observed"
        case .currentManifest(let count):
            "CURRENT_MANIFEST: \(count) known entries · archive coverage not observed"
        }
    }

    static func validated(_ scope: BridgeLibraryScope?, total: Int?) -> LibraryScopeDisclosure? {
        guard let scope else { return .unobserved }
        guard scope.basis == "CURRENT_MANIFEST",
              scope.known_entry_count >= 0,
              scope.archive_coverage_state == "NOT_OBSERVED",
              total == scope.known_entry_count else { return nil }
        return .currentManifest(knownEntryCount: scope.known_entry_count)
    }
}

struct LibraryPageState: Equatable {
    let offset: Int
    let total: Int?
    let displayedCount: Int

    static let pageSize = 50
    static let initial = LibraryPageState(offset: 0, total: nil, displayedCount: 0)

    func requestedOffset(_ direction: LibraryPageDirection) -> Int? {
        switch direction {
        case .first:
            return 0
        case .previous:
            guard offset >= Self.pageSize else { return nil }
            return offset - Self.pageSize
        case .next:
            guard let total else { return nil }
            let (nextOffset, overflow) = offset.addingReportingOverflow(Self.pageSize)
            guard !overflow, total > nextOffset else { return nil }
            return nextOffset
        }
    }

    var rangeLabel: String {
        guard displayedCount > 0 else {
            guard let total else { return "0 shown · total unknown" }
            return total == 0 ? "0 sources" : "0 shown of \(total)"
        }
        let first = offset + 1
        let (last, overflow) = offset.addingReportingOverflow(displayedCount)
        guard !overflow else { return "0 shown · total unknown" }
        if let total {
            return "\(first)–\(last) of \(total)"
        }
        return "\(first)–\(last) shown · total unknown"
    }

    func accepting(requestedOffset: Int, returnedOffset: Int?, total: Int?, count: Int) -> LibraryPageState? {
        guard requestedOffset >= 0,
              requestedOffset % Self.pageSize == 0,
              let returnedOffset,
              returnedOffset == requestedOffset,
              returnedOffset >= 0,
              returnedOffset % Self.pageSize == 0,
              count >= 0,
              count <= Self.pageSize,
              total.map({ $0 >= 0 }) ?? true else { return nil }

        guard returnedOffset <= Int.max - Self.pageSize else { return nil }
        if let total {
            guard returnedOffset <= total || (returnedOffset == 0 && total == 0),
                  count <= total - returnedOffset else { return nil }
        }
        return LibraryPageState(offset: returnedOffset, total: total, displayedCount: count)
    }
}

struct LibraryPageSnapshot<Item> {
    let page: LibraryPageState
    let items: [Item]
    let scope: LibraryScopeDisclosure

    init(page: LibraryPageState, items: [Item], scope: LibraryScopeDisclosure = .unobserved) {
        self.page = page
        self.items = items
        self.scope = scope
    }

    static func accepting(
        current: LibraryPageSnapshot<Item>,
        requestID: String,
        activeRequestID: String,
        envelopeStatus: String,
        resultStatus: String,
        requestedOffset: Int,
        returnedOffset: Int?,
        total: Int?,
        scope: BridgeLibraryScope? = nil,
        items: [Item]
    ) -> LibraryPageSnapshot<Item>? {
        guard requestID == activeRequestID,
              envelopeStatus == "OK",
              resultStatus == "OK",
              let scopeDisclosure = LibraryScopeDisclosure.validated(scope, total: total),
              let page = current.page.accepting(
                requestedOffset: requestedOffset,
                returnedOffset: returnedOffset,
                total: total,
                count: items.count
              ) else { return nil }
        return LibraryPageSnapshot(page: page, items: items, scope: scopeDisclosure)
    }
}

struct LibraryPagePresentation<Item, Preview> {
    static var initialPreviewStatus: String { "Select a source to inspect its cached preview." }

    private(set) var snapshot = LibraryPageSnapshot<Item>(page: .initial, items: [])
    private(set) var selectedItem: Item?
    private(set) var preview: Preview?
    private(set) var previewStatus = LibraryPagePresentation<Item, Preview>.initialPreviewStatus

    mutating func applyResponse(
        requestID: String,
        activeRequestID: String,
        envelopeStatus: String,
        resultStatus: String,
        requestedOffset: Int,
        returnedOffset: Int?,
        total: Int?,
        scope: BridgeLibraryScope? = nil,
        items: [Item]
    ) -> Bool {
        guard let accepted = LibraryPageSnapshot.accepting(
            current: snapshot,
            requestID: requestID,
            activeRequestID: activeRequestID,
            envelopeStatus: envelopeStatus,
            resultStatus: resultStatus,
            requestedOffset: requestedOffset,
            returnedOffset: returnedOffset,
            total: total,
            scope: scope,
            items: items
        ) else { return false }
        snapshot = accepted
        selectedItem = nil
        preview = nil
        previewStatus = Self.initialPreviewStatus
        return true
    }

    mutating func invalidateForContextChange() {
        snapshot = LibraryPageSnapshot(page: .initial, items: [])
        selectedItem = nil
        preview = nil
        previewStatus = Self.initialPreviewStatus
    }

    mutating func select(_ item: Item?) {
        selectedItem = item
    }

    mutating func setPreview(_ preview: Preview?, status: String) {
        self.preview = preview
        previewStatus = status
    }
}
