import Foundation

struct PersonalDiscoveryState {
    struct SearchToken: Equatable {
        let library: String
        let query: String
        let revision: Int
    }

    private(set) var library = ""
    private(set) var query = ""
    private(set) var generation: String?
    private(set) var hits: [ManagedLibraryReply.Hit] = []
    private var revision = 0
    private(set) var selectedHit: String?

    mutating func selectLibrary(_ id: String) {
        guard id != library else { return }
        library = id
        invalidate()
    }

    mutating func setQuery(_ text: String) {
        guard text != query else { return }
        query = text
        invalidate()
    }

    private mutating func invalidate() {
        revision += 1
        generation = nil
        hits = []
        selectedHit = nil
    }

    mutating func beginSearch() -> SearchToken {
        invalidate()
        return SearchToken(library: library, query: query, revision: revision)
    }

    mutating func accept(_ token: SearchToken, generation: String, hits: [ManagedLibraryReply.Hit]) -> Bool {
        guard token.library == library, token.query == query, token.revision == revision,
              !generation.isEmpty else { return false }
        self.generation = generation
        self.hits = hits
        selectedHit = hits.first?.id
        return true
    }

    func isCurrentPlayback(library: String, generation: String, hit: String) -> Bool {
        self.library == library && self.generation == generation && selectedHit == hit &&
            hits.contains(where: { $0.id == hit })
    }

    var selectedHitValue: ManagedLibraryReply.Hit? {
        guard let selectedHit else { return nil }
        return hits.first(where: { $0.id == selectedHit })
    }

    mutating func selectHit(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        selectedHit = id
    }
}

func personalLibraryErrorMessage(_ error: Error) -> String {
    guard let bridge = error as? BridgeError else {
        return "Library unavailable. Check folder access and refresh before trying again."
    }
    switch bridge {
    case .operationFailure(let code):
        let safe = !code.isEmpty && code.count <= 64 &&
            code.unicodeScalars.allSatisfy { CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_").contains($0) }
        return "Local operation failed (\(safe ? code : "OPERATION_FAILED")). Refresh the library and try again."
    case .processExited, .notRunning:
        return "Local bridge stopped. Refresh the library to reconnect."
    case .invalidPayload, .invalidEnvelope, .responseMismatch:
        return "The local bridge returned an invalid response. Refresh the library before trying again."
    case .transportUncertain, .lifecycleUnresolved, .drainTimedOut, .childExitTimedOut:
        return "The local bridge state is uncertain. Close and reopen the application before retrying."
    default:
        return "Library request failed. Refresh the library before trying again."
    }
}

struct PersonalStatusObservation {
    private var revision = UUID()

    mutating func beginRequest() -> UUID {
        revision = UUID()
        return revision
    }

    func matches(_ token: UUID, library: String, job: String?, currentLibrary: String, currentJob: String?) -> Bool {
        revision == token && library == currentLibrary && job != nil && job == currentJob
    }
}

struct PersonalStatusPollBackoff: Equatable {
    static let baseIntervalMilliseconds: Int = 650
    static let maxIntervalMilliseconds: Int = 2_500

    struct Snapshot: Equatable {
        let state: String?
        let completed: Int?
        let total: Int?
    }

    private(set) var currentIntervalMilliseconds: Int = baseIntervalMilliseconds
    private(set) var lastSnapshot: Snapshot?

    init(state: String? = nil, completed: Int? = nil, total: Int? = nil) {
        let snapshot = Snapshot(state: state, completed: completed, total: total)
        if snapshot != Snapshot(state: nil, completed: nil, total: nil) {
            lastSnapshot = snapshot
        }
    }

    mutating func reset() {
        currentIntervalMilliseconds = Self.baseIntervalMilliseconds
        lastSnapshot = nil
    }

    @discardableResult
    mutating func nextIntervalMilliseconds(state: String?, completed: Int?, total: Int?) -> Int {
        let snapshot = Snapshot(state: state, completed: completed, total: total)
        defer { lastSnapshot = snapshot }
        guard let previous = lastSnapshot else {
            currentIntervalMilliseconds = Self.baseIntervalMilliseconds
            return currentIntervalMilliseconds
        }
        if previous != snapshot {
            currentIntervalMilliseconds = Self.baseIntervalMilliseconds
        } else {
            currentIntervalMilliseconds = min(
                Self.maxIntervalMilliseconds,
                max(Self.baseIntervalMilliseconds, currentIntervalMilliseconds * 2)
            )
        }
        return currentIntervalMilliseconds
    }
}

enum PersonalLibraryRequestPolicy {
    static func requiresPostRequestRefresh(for operation: BridgeOperation) -> Bool {
        operation != .library_search
    }

    static func isActiveJobState(_ state: String?) -> Bool {
        ["PREPARING", "RUNNING", "QUEUED", "CANCELLING"].contains(state ?? "")
    }
}
