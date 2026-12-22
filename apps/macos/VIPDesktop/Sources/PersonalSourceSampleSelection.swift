import Foundation

struct PersonalSourceSampleSelection {
    struct Identity: Equatable {
        let libraryID: String
        let generation: String
        let occurrenceID: String
        let sourceRevisionID: String
        let windowFingerprint: String
    }

    private var selected: Identity?
    var windowFingerprint: String? { selected?.windowFingerprint }
    var identity: Identity? { selected }

    mutating func select(libraryID: String, generation: String, occurrenceID: String,
                         sourceRevisionID: String, windowFingerprint: String) {
        selected = Identity(libraryID: libraryID, generation: generation,
                            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID,
                            windowFingerprint: windowFingerprint)
    }

    mutating func selectSource(libraryID: String, generation: String, occurrenceID: String, sourceRevisionID: String) {
        guard selected?.libraryID != libraryID || selected?.generation != generation
            || selected?.occurrenceID != occurrenceID || selected?.sourceRevisionID != sourceRevisionID else { return }
        selected = nil
    }

    mutating func reset() { selected = nil }

    func contains(libraryID: String, generation: String, occurrenceID: String,
                  sourceRevisionID: String, windowFingerprint: String) -> Bool {
        selected == Identity(libraryID: libraryID, generation: generation,
                             occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID,
                             windowFingerprint: windowFingerprint)
    }

    func needsWindowPage(libraryID: String, generation: String, occurrenceID: String,
                         sourceRevisionID: String, loadedWindowFingerprints: Set<String>,
                         loadedCount: Int, totalCount: Int) -> Bool {
        guard let selected, selected.libraryID == libraryID, selected.generation == generation,
              selected.occurrenceID == occurrenceID, selected.sourceRevisionID == sourceRevisionID,
              loadedCount >= 0, totalCount >= loadedCount else { return false }
        return loadedCount < totalCount && !loadedWindowFingerprints.contains(selected.windowFingerprint)
    }
}

struct PersonalSourceRequestContext: Equatable {
    let requestID: UUID
    let libraryID: String
    let generation: String
    let occurrenceID: String?
    let sourceRevisionID: String?

    func isCurrent(_ current: Self?, taskCancelled: Bool) -> Bool {
        !taskCancelled && self == current
    }

    func acceptsCatalogGeneration(_ responseGeneration: String?) -> Bool {
        responseGeneration == generation
    }
}
