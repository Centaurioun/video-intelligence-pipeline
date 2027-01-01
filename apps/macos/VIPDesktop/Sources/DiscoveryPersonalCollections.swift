import Foundation

extension DiscoveryModel {
    func createPersonalCollection(title: String) async throws -> BridgeCollection {
        let trimmed = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            let error = BridgeError.invalidArguments
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        guard let (operationID, contextID, settings) = beginCollectionOperation() else {
            let error = BridgeError.staleOperation
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        defer { finishCollectionOperation(operationID) }
        do {
            let data = try await Task.detached { [bridge] in
                try await bridge.performOnIOWorker {
                    try bridge.run(settings: settings, operation: "collection_create", arguments: ["title": trimmed])
                }
            }.value
            guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else {
                throw BridgeError.staleOperation
            }
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            let item = try validatedCollection(envelope)
            personalCollectionError = nil
            if !collections.contains(where: { $0.collection_id == item.collection_id }) {
                collections.append(item)
            }
            selectedCollection = item
            renameCollectionTitle = item.title
            savedSelections = []
            savedWindowReferences = []
            collectionSeekStatus = [:]
            return item
        } catch {
            if ownsCollectionOperation(operationID, contextID: contextID, settings: settings) {
                personalCollectionError = personalLibraryErrorMessage(error)
            }
            throw error
        }
    }

    private func applyPersonalSave(
        _ result: BridgeResult?, to collectionID: String, refreshed: [BridgeSavedWindowReference]?
    ) -> BridgeCollection {
        let item = result?.collection ?? collections.first(where: { $0.collection_id == collectionID })
            ?? BridgeCollection(collection_id: collectionID, title: collectionID, created_at: "", updated_at: "")
        let wasUnselected = selectedCollection == nil
        guard wasUnselected || selectedCollection?.collection_id == collectionID else { return item }
        if wasUnselected {
            selectedCollection = item
            renameCollectionTitle = item.title
            savedSelections = []
            savedWindowReferences = []
            collectionSeekStatus = [:]
        } else if let returned = result?.collection {
            selectedCollection = returned
        }
        if let refreshed {
            savedWindowReferences = refreshed
        } else if let added = result?.reference, added.collection_id == collectionID,
                  !savedWindowReferences.contains(where: { $0.selection_id == added.selection_id }) {
            savedWindowReferences.append(added)
        }
        return item
    }

    func savePersonalHitToCollection(collectionID: String, libraryID: String,
                                     generationID: String, hit: ManagedLibraryReply.Hit,
                                     query: String = "", rank: Int = 1,
                                     evidenceClass: String = "MATCHED") async throws -> BridgeCollection {
        let trimmedQuery = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !collectionID.isEmpty, !libraryID.isEmpty, !generationID.isEmpty,
              !trimmedQuery.isEmpty, rank > 0, AssertionEvidenceClass.isValid(evidenceClass) else {
            let error = BridgeError.invalidArguments
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        guard let (operationID, contextID, settings) = beginCollectionOperation() else {
            let error = BridgeError.staleOperation
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        defer { finishCollectionOperation(operationID) }
        let hitPayload: [String: Any] = [
            "library_id": libraryID,
            "generation": generationID,
            "occurrence_id": hit.occurrence_id,
            "window_fingerprint": hit.window_fingerprint,
            "score": hit.score,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
            "query": trimmedQuery,
            "rank": rank,
            "evidence_class": evidenceClass,
        ]
        let box = BridgeRequestArgumentsBox([
            "collection_id": collectionID,
            "hit": hitPayload,
        ])
        do {
            let data = try await Task.detached { [bridge] in
                try await bridge.performOnIOWorker {
                    try bridge.run(settings: settings, operation: BridgeOperation.collection_add_window.rawValue,
                                   arguments: box.arguments)
                }
            }.value
            guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else {
                throw BridgeError.staleOperation
            }
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            try validateSave(envelope, collectionID: collectionID)
            let refreshed = try? await fetchWindowReferences(collectionID: collectionID, settings: settings)
            guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else {
                throw BridgeError.staleOperation
            }
            personalCollectionError = nil
            return applyPersonalSave(envelope.result, to: collectionID, refreshed: refreshed)
        } catch {
            if ownsCollectionOperation(operationID, contextID: contextID, settings: settings) {
                personalCollectionError = personalLibraryErrorMessage(error)
            }
            throw error
        }
    }

    private func validatedCollection(_ envelope: BridgeEnvelope) throws -> BridgeCollection {
        guard envelope.status == "OK", let item = envelope.result?.collection,
              !item.collection_id.isEmpty,
              !item.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            if ["ERROR", "UNAVAILABLE"].contains(envelope.status) {
                throw BridgeError.operationFailure(envelope.error_code ?? envelope.result?.error_code ?? envelope.status)
            }
            throw BridgeError.invalidPayload
        }
        return item
    }

    private func validateSave(_ envelope: BridgeEnvelope, collectionID: String) throws {
        guard envelope.status == "OK" else {
            throw BridgeError.operationFailure(envelope.error_code ?? envelope.result?.error_code ?? envelope.status)
        }
        if let returned = envelope.result?.collection, returned.collection_id != collectionID {
            throw BridgeError.invalidPayload
        }
    }
}
