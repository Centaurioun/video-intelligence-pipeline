import Foundation

struct PersonalDiscoveryState {
    struct SearchToken: Equatable {
        let library: String
        let query: String
        let revision: Int
    }

    private(set) var library = ""
    private(set) var query = ""
    private(set) var expandTerms = false
    private(set) var terms: ManagedLibraryReply.Terms?
    private(set) var generation: String?
    private(set) var hits: [ManagedLibraryReply.Hit] = []
    private var revision = 0
    private(set) var selectedHit: String?
    private(set) var pinnedHitID: String?

    var selectedHitItem: ManagedLibraryReply.Hit? {
        guard let selectedHit else { return nil }
        return hits.first { $0.id == selectedHit }
    }

    var pinnedHitItem: ManagedLibraryReply.Hit? {
        guard let pinnedHitID else { return nil }
        return hits.first { $0.id == pinnedHitID }
    }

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

    mutating func setExpandTerms(_ enabled: Bool) {
        guard enabled != expandTerms else { return }
        expandTerms = enabled
        invalidate()
    }

    private(set) var playbackContext = UUID()

    mutating func invalidatePlayback() {
        playbackContext = UUID()
    }

    mutating func clearResults() {
        invalidate()
    }

    private mutating func invalidate() {
        invalidatePlayback()
        revision += 1
        generation = nil
        terms = nil
        hits = []
        selectedHit = nil
        pinnedHitID = nil
    }

    mutating func discardObsoleteResults(library: String, generation: String?) -> Bool {
        guard self.library == library, let displayed = self.generation, displayed != generation else {
            return false
        }
        invalidate()
        return true
    }

    mutating func beginSearch() -> SearchToken {
        invalidate()
        return SearchToken(library: library, query: query, revision: revision)
    }

    mutating func accept(_ token: SearchToken, generation: String, hits: [ManagedLibraryReply.Hit],
                         terms: ManagedLibraryReply.Terms? = nil) -> Bool {
        guard token.library == library, token.query == query, token.revision == revision,
              !generation.isEmpty else { return false }
        self.generation = generation
        self.terms = terms
        self.hits = hits
        selectedHit = hits.first?.id
        pinnedHitID = nil
        return true
    }

    func isCurrentPlayback(library: String, generation: String, hit: String) -> Bool {
        self.library == library && self.generation == generation && selectedHit == hit &&
            hits.contains(where: { $0.id == hit })
    }

    mutating func selectHit(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        if selectedHit != id { invalidatePlayback() }
        selectedHit = id
    }

    mutating func pinHit(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        pinnedHitID = id
    }

    mutating func clearPinnedHit() {
        pinnedHitID = nil
    }
}

func personalLibraryErrorMessage(_ error: Error) -> String {
    guard let bridge = error as? BridgeError else {
        return "Library unavailable. Check folder access and refresh before trying again."
    }
    switch bridge {
    case .operationFailure("MODEL_WARMING"):
        return "The local search model is still warming up. Wait a moment and try again."
    case .operationFailure("OWNER_ACCESS_DENIED"):
        return "This app cannot access the local model service. Check the runtime configuration. Your video folder permissions are separate."
    case .operationFailure("OWNER_START_FAILED"), .operationFailure("OWNER_UNAVAILABLE"):
        return "The local model service failed to start. Check the model runtime or close any conflicting VIP client, then refresh and try again."
    case .operationFailure(let code):
        let safe = !code.isEmpty && code.count <= 64 &&
            code.unicodeScalars.allSatisfy { CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_").contains($0) }
        return "Local operation failed (\(safe ? code : "OPERATION_FAILED")). Refresh the library and try again."
    case .processExited, .notRunning:
        return "Local bridge stopped. Refresh the library to reconnect."
    case .invalidPayload, .invalidEnvelope, .responseMismatch:
        return "The local bridge returned an invalid response. Refresh the library before trying again."
    case .transportUncertain(let detail) where detail == "pipe_read_timeout":
        return "The local bridge timed out waiting for a response. If the model is still warming up or indexing, wait a moment and try again."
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

func personalPlaybackErrorMessage(_ error: Error) -> String {
    switch error {
    case BridgeError.operationFailure("STALE_PLAYBACK_GENERATION"):
        return "The index changed. Refresh the library and search again."
    case BridgeError.operationFailure("STALE_PLAYBACK_SOURCE"):
        return "The source file changed. Check the original file and refresh the library."
    case BridgeError.operationFailure("LIBRARY_OFFLINE"):
        return "The source folder is offline. Reconnect it or use Relink folder in Library."
    case BridgeError.operationFailure("PLAYBACK_NOT_FOUND"):
        return "This moment is no longer available. Refresh the library and search again."
    default:
        if PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(error) {
            return "Folder access is required to play this media. Use Relink folder to restore access."
        }
        return "Could not verify or play this source. Refresh the library and search again."
    }
}
