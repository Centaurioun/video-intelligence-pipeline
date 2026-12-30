import Foundation

enum DiscoverScope: Equatable, Hashable, Sendable {
    case allVideos
    case portableReader(String)
    case localLibrary(String)

    var pickerSelection: String {
        switch self {
        case .allVideos:
            return ""
        case .portableReader(let id), .localLibrary(let id):
            return id
        }
    }

    var portableReaderID: String? {
        guard case .portableReader(let id) = self else { return nil }
        return id
    }

    var localLibraryID: String? {
        guard case .localLibrary(let id) = self else { return nil }
        return id
    }

    var usesAllVideosView: Bool {
        switch self {
        case .allVideos, .portableReader:
            return true
        case .localLibrary:
            return false
        }
    }

    var isLocalLibrary: Bool {
        if case .localLibrary = self { return true }
        return false
    }

    var scopeToken: String {
        switch self {
        case .allVideos:
            return ""
        case .portableReader(let id), .localLibrary(let id):
            return id
        }
    }

    static func resolve(
        pickerKey: String,
        portableReaderIDs: Set<String>
    ) -> DiscoverScope {
        guard !pickerKey.isEmpty else { return .allVideos }
        if portableReaderIDs.contains(pickerKey) {
            return .portableReader(pickerKey)
        }
        return .localLibrary(pickerKey)
    }

    func reconciled(portableReaderIDs: Set<String>) -> DiscoverScope {
        guard case .portableReader(let id) = self,
              !portableReaderIDs.contains(id) else {
            return self
        }
        return .allVideos
    }
}

enum DiscoverScopePolicy {
    static func showsAllVideosView(
        isDiscover: Bool,
        scope: DiscoverScope,
        hasLocalLibraries: Bool,
        hasPortableReaders: Bool
    ) -> Bool {
        isDiscover && scope.usesAllVideosView && (hasLocalLibraries || hasPortableReaders)
    }

    static func showsBrowseControls(
        isDiscover: Bool,
        isLibrary: Bool,
        hasLocalLibraries: Bool,
        hasPortableReaders: Bool
    ) -> Bool {
        if isDiscover {
            return hasLocalLibraries || hasPortableReaders
        }
        if isLibrary {
            return hasLocalLibraries
        }
        return false
    }

    static func showsCollectionDrawer(
        isDiscover: Bool,
        scope: DiscoverScope,
        hasLocalHits: Bool
    ) -> Bool {
        isDiscover && scope.isLocalLibrary && hasLocalHits
    }

    static func canSaveToCollection(
        isDiscover: Bool,
        scope: DiscoverScope,
        selectedLibraryID: String
    ) -> Bool {
        isDiscover && !selectedLibraryID.isEmpty && scope == .localLibrary(selectedLibraryID)
    }

    static func showsStatusBar(
        isDiscover: Bool,
        isLibrary: Bool,
        isIndex: Bool,
        scope: DiscoverScope
    ) -> Bool {
        if isDiscover {
            return scope.isLocalLibrary
        }
        return isLibrary || isIndex
    }

    static func allVideosLibraries(
        scope: DiscoverScope,
        libraries: [ManagedLibraryReply.Item]
    ) -> [ManagedLibraryReply.Item] {
        scope == .allVideos ? libraries : []
    }

    static func allVideosPortableReaders(
        scope: DiscoverScope,
        readers: [ManagedLibraryReply.Item]
    ) -> [ManagedLibraryReply.Item] {
        switch scope {
        case .allVideos:
            return readers
        case .portableReader(let id):
            return readers.filter { $0.id == id }
        case .localLibrary:
            return []
        }
    }

    static func shouldClearLocalDiscoveryResults(entering scope: DiscoverScope) -> Bool {
        scope.usesAllVideosView
    }

    static func pickerSelection(
        isDiscover: Bool,
        scope: DiscoverScope,
        localSelection: String
    ) -> String {
        isDiscover ? scope.pickerSelection : localSelection
    }
}

struct DiscoverMatchHandoffCoordinator {
    struct DetailSnapshot: Equatable, Sendable {
        let selectedLibraryID: String
        let detailLibraryID: String?
        let detailGeneration: String?
    }

    struct PendingInspection {
        let match: AllVideosMatch
        let refreshedStatus: Bool
    }

    enum Action: Equatable, Sendable {
        case selectLibrary(String)
        case refreshStatus(String)
        case accept(libraryID: String, generation: String, hitID: String)
        case reportIndexChanged(String)
        case ignore
    }

    static let indexChangedMessage = "The index changed. Search again to see current results."

    private(set) var pending: PendingInspection?

    mutating func cancel() {
        pending = nil
    }

    mutating func beginInspection(
        _ match: AllVideosMatch,
        snapshot: DetailSnapshot
    ) -> Action {
        if snapshot.selectedLibraryID != match.library.id {
            pending = PendingInspection(match: match, refreshedStatus: true)
            return .selectLibrary(match.library.id)
        }
        if snapshot.detailLibraryID == match.library.id,
           snapshot.detailGeneration == match.generation {
            pending = nil
            return .accept(
                libraryID: match.library.id,
                generation: match.generation,
                hitID: match.hit.id
            )
        }
        pending = PendingInspection(match: match, refreshedStatus: true)
        return .refreshStatus(match.library.id)
    }

    mutating func completeStatusRefresh(
        succeeded: Bool,
        isDiscover: Bool,
        scope: DiscoverScope,
        snapshot: DetailSnapshot
    ) -> (match: AllVideosMatch?, action: Action) {
        guard let current = pending else { return (nil, .ignore) }
        pending = nil
        let match = current.match
        guard succeeded,
              isDiscover,
              scope == .localLibrary(match.library.id),
              snapshot.selectedLibraryID == match.library.id else {
            return (nil, .ignore)
        }
        if snapshot.detailLibraryID == match.library.id,
           snapshot.detailGeneration == match.generation {
            return (
                match,
                .accept(
                    libraryID: match.library.id,
                    generation: match.generation,
                    hitID: match.hit.id
                )
            )
        }
        return (match, .reportIndexChanged(Self.indexChangedMessage))
    }
}
