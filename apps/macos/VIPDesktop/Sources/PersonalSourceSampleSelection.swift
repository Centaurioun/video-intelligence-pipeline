struct PersonalSourceSampleSelection {
    private struct Identity: Equatable {
        let libraryID: String
        let generation: String
        let occurrenceID: String
        let sourceRevisionID: String
        let windowFingerprint: String
    }

    private var selected: Identity?
    var windowFingerprint: String? { selected?.windowFingerprint }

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
}
