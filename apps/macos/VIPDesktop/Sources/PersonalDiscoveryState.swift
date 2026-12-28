import Foundation

enum ComparisonSlot: String, Equatable, CaseIterable, Identifiable, Sendable {
    case primary
    case secondary

    var id: Self { self }

    var displayLabel: String {
        switch self {
        case .primary: "Slot A"
        case .secondary: "Slot B"
        }
    }

    var shortLabel: String {
        switch self {
        case .primary: "A"
        case .secondary: "B"
        }
    }

    var toggled: ComparisonSlot {
        self == .primary ? .secondary : .primary
    }
}

struct ComparisonPair: Equatable, Sendable {
    var primaryHitID: String?
    var secondaryHitID: String?
    var activeSlot: ComparisonSlot = .primary

    var activeHitID: String? {
        hitID(for: activeSlot)
    }

    var isComplete: Bool {
        primaryHitID != nil && secondaryHitID != nil
    }

    var hasAnyHit: Bool {
        primaryHitID != nil || secondaryHitID != nil
    }

    func hitID(for slot: ComparisonSlot) -> String? {
        switch slot {
        case .primary: primaryHitID
        case .secondary: secondaryHitID
        }
    }

    func slot(for hitID: String) -> ComparisonSlot? {
        if primaryHitID == hitID { return .primary }
        if secondaryHitID == hitID { return .secondary }
        return nil
    }

    mutating func assign(_ hitID: String, to slot: ComparisonSlot) {
        switch slot {
        case .primary: primaryHitID = hitID
        case .secondary: secondaryHitID = hitID
        }
        activeSlot = slot
    }

    mutating func toggleActiveSlot() {
        activeSlot = activeSlot.toggled
    }

    mutating func swapSlots() {
        let previousPrimary = primaryHitID
        primaryHitID = secondaryHitID
        secondaryHitID = previousPrimary
    }

    mutating func clearSlot(_ slot: ComparisonSlot) {
        switch slot {
        case .primary: primaryHitID = nil
        case .secondary: secondaryHitID = nil
        }
    }

    mutating func clear() {
        primaryHitID = nil
        secondaryHitID = nil
        activeSlot = .primary
    }
}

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
    private(set) var comparison = ComparisonPair()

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

    private(set) var playbackContext = UUID()

    mutating func invalidatePlayback() {
        playbackContext = UUID()
    }

    private mutating func invalidate() {
        invalidatePlayback()
        revision += 1
        generation = nil
        hits = []
        selectedHit = nil
        comparison.clear()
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

    mutating func selectHit(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        if selectedHit != id { invalidatePlayback() }
        selectedHit = id
    }

    mutating func assignComparison(_ id: String, to slot: ComparisonSlot) {
        guard hits.contains(where: { $0.id == id }) else { return }
        comparison.assign(id, to: slot)
        selectHit(id)
    }

    mutating func assignComparisonAuto(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        let target: ComparisonSlot
        if comparison.primaryHitID == nil || comparison.primaryHitID == id {
            target = .primary
        } else if comparison.secondaryHitID == nil {
            target = .secondary
        } else {
            target = comparison.activeSlot
        }
        assignComparison(id, to: target)
    }

    mutating func setActiveComparisonSlot(_ slot: ComparisonSlot) {
        comparison.activeSlot = slot
        if let activeID = comparison.activeHitID {
            selectHit(activeID)
        }
    }

    mutating func toggleActiveComparisonSlot() {
        setActiveComparisonSlot(comparison.activeSlot.toggled)
    }

    mutating func swapComparisonSlots() {
        comparison.swapSlots()
        if let activeID = comparison.activeHitID {
            selectHit(activeID)
        }
    }

    mutating func clearComparisonSlot(_ slot: ComparisonSlot) {
        comparison.clearSlot(slot)
    }

    mutating func clearComparison() {
        comparison.clear()
    }

    func comparisonHit(for slot: ComparisonSlot) -> ManagedLibraryReply.Hit? {
        guard let id = comparison.hitID(for: slot) else { return nil }
        return hits.first(where: { $0.id == id })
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
        return "Could not verify or play this source. Refresh the library and search again."
    }
}
