import Foundation

extension DiscoveryModel {
    func openCollection(_ collection: BridgeCollection) {
        guard !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let detailData = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_detail", arguments: ["collection_id": collection.collection_id])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let detail = try JSONDecoder().decode(BridgeEnvelope.self, from: detailData)
                guard detail.status == "OK", let result = detail.result,
                      result.status == "OK",
                      let returnedCollection = result.collection,
                      returnedCollection.collection_id == collection.collection_id,
                      let pointSelections = result.selections,
                      pointSelections.allSatisfy({ $0.collection_id == collection.collection_id }) else {
                    throw BridgeError.invalidPayload
                }
                let windowReferences = try await fetchWindowReferences(collectionID: collection.collection_id, settings: settings)
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                selectedCollection = returnedCollection
                renameCollectionTitle = returnedCollection.title
                savedSelections = pointSelections
                savedWindowReferences = windowReferences
                status = "Saved evidence reopened · historical records · bounded reference page; total coverage not reported."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = error.localizedDescription
            }
        }
    }

    func ownsCollectionOperation(_ operationID: UUID, contextID: UUID,
                                         settings: BridgeStartupSettings) -> Bool {
        activeCollectionOperationID == operationID && startupContextID == contextID && startupSettings == settings
    }

    func beginCollectionOperation() -> (operationID: UUID, contextID: UUID, settings: BridgeStartupSettings)? {
        guard !isWorking else { return nil }
        let operationID = UUID()
        let contextID = startupContextID
        let settings = startupSettings
        activeCollectionOperationID = operationID
        isWorking = true
        return (operationID, contextID, settings)
    }

    func finishCollectionOperation(_ operationID: UUID) {
        guard activeCollectionOperationID == operationID else { return }
        activeCollectionOperationID = nil
        isWorking = false
    }

    func clearCollectionEvidence() {
        savedSelections = []
        savedWindowReferences = []
        collectionSeekStatus = [:]
    }

    func applyCreatedCollection(_ item: BridgeCollection) {
        if !collections.contains(where: { $0.collection_id == item.collection_id }) {
            collections.append(item)
        }
        selectedCollection = item
        renameCollectionTitle = item.title
        clearCollectionEvidence()
    }

    func clearSelectedCollection() {
        guard !isWorking else { return }
        selectedCollection = nil
        renameCollectionTitle = ""
        clearCollectionEvidence()
    }

    func pauseCollectionResponseForTesting() async {
#if DEBUG
        await collectionResponseBarrierForTesting?()
#endif
    }

    func fetchWindowReferences(collectionID: String,
                                       settings: BridgeStartupSettings) async throws -> [BridgeSavedWindowReference] {
        let bridge = self.bridge
        let data = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.collectionListReferences(settings: settings, collectionID: collectionID,
                                                    limit: 50, offset: 0)
            }
        }.value
        let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard envelope.status == "OK", let result = envelope.result,
              result.status == "OK", let references = result.references,
              references.allSatisfy({ $0.collection_id == collectionID }) else {
            throw BridgeError.invalidPayload
        }
        return references
    }

    private func refreshCollections(operationID: UUID, contextID: UUID, settings: BridgeStartupSettings,
                                    requiring requiredCollection: BridgeCollection? = nil) async throws -> Bool {
        let bridge = self.bridge
        let data = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "collection_list", arguments: ["limit": 100, "offset": 0])
            }
        }.value
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard envelope.status == "OK", let result = envelope.result,
              result.status == "OK", let responseCollections = result.collections else {
            throw BridgeError.invalidPayload
        }
        if let requiredCollection {
            guard let listed = responseCollections.first(where: { $0.collection_id == requiredCollection.collection_id }),
                  listed.title == requiredCollection.title else { throw BridgeError.invalidPayload }
        }
        collections = responseCollections
        return true
    }

    func refreshSelectedCollectionEvidence(_ collection: BridgeCollection,
                                                  operationID: UUID,
                                                  contextID: UUID,
                                                  settings: BridgeStartupSettings,
                                                  requiringSelectionID: String? = nil,
                                                  requiringWindowReferenceID: String? = nil,
                                                  excludingSelectionID: String? = nil) async throws -> Bool {
        let bridge = self.bridge
        let detailData = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "collection_detail",
                               arguments: ["collection_id": collection.collection_id])
            }
        }.value
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        let detail = try JSONDecoder().decode(BridgeEnvelope.self, from: detailData)
        guard detail.status == "OK", let result = detail.result, result.status == "OK",
              let returnedCollection = result.collection,
              returnedCollection.collection_id == collection.collection_id,
              let pointSelections = result.selections,
              pointSelections.allSatisfy({ $0.collection_id == collection.collection_id }),
              requiringSelectionID.map({ id in pointSelections.contains(where: { $0.selection_id == id }) }) ?? true,
              excludingSelectionID.map({ id in !pointSelections.contains(where: { $0.selection_id == id }) }) ?? true else {
            throw BridgeError.invalidPayload
        }
        let windowReferences = try await fetchWindowReferences(collectionID: collection.collection_id, settings: settings)
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        guard windowReferences.allSatisfy({ $0.collection_id == collection.collection_id }) else {
            throw BridgeError.invalidPayload
        }
        guard requiringWindowReferenceID.map({ id in windowReferences.contains(where: { $0.selection_id == id }) }) ?? true else {
            throw BridgeError.invalidPayload
        }
        selectedCollection = returnedCollection
        renameCollectionTitle = returnedCollection.title
        savedSelections = pointSelections
        savedWindowReferences = windowReferences
        return true
    }

    func createCollection() {
        submitCollectionTitle(newCollectionTitle, collectionID: nil)
    }

    func renameCollection() {
        guard let selectedCollection else { return }
        submitCollectionTitle(renameCollectionTitle, collectionID: selectedCollection.collection_id)
    }

    private func submitCollectionTitle(_ title: String, collectionID: String?) {
        guard let (operationID, contextID, settings) = beginCollectionOperation() else { return }
        let verb = collectionID == nil ? "created" : "renamed"
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        var arguments = ["title": title]
                        arguments["collection_id"] = collectionID
                        return try bridge.run(settings: settings,
                                              operation: collectionID == nil ? "collection_create" : "collection_rename",
                                              arguments: arguments)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let item = envelope.result?.collection,
                      !item.collection_id.isEmpty, collectionID == nil || collectionID == item.collection_id,
                      !item.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                if collectionID == nil {
                    applyCreatedCollection(item)
                    newCollectionTitle = ""
                } else {
                    selectedCollection = item
                    renameCollectionTitle = item.title
                }
                guard try await refreshCollections(operationID: operationID, contextID: contextID,
                                                   settings: settings, requiring: item) else { return }
                status = "Collection \(verb); collection list refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let failure = collectionID == nil ? "Collection could not be created" : "Collection rename failed"
                status = mutationAccepted
                    ? "Collection \(verb); mutation accepted, refresh unsuccessful."
                    : "\(failure): \(error.localizedDescription)"
            }
        }
    }
}
