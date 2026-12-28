import Foundation

extension DiscoveryModel {
    func removeSelection(_ selection: BridgeSavedSelection) {
        guard let collection = selectedCollection, !isWorking,
              selection.collection_id == collection.collection_id,
              savedSelections.contains(where: {
                  $0.selection_id == selection.selection_id && $0.collection_id == collection.collection_id
              }) else { return }
        guard let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_remove_selection", arguments: [
                            "collection_id": collection.collection_id, "selection_id": selection.selection_id,
                        ])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", envelope.result?.status == "OK" else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                savedSelections.removeAll { $0.selection_id == selection.selection_id && $0.collection_id == collection.collection_id }
                guard try await refreshSelectedCollectionEvidence(collection, operationID: operationID,
                                                                   contextID: contextID, settings: settings,
                                                                   excludingSelectionID: selection.selection_id) else { return }
                status = "Point selection removed; collection evidence refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Point selection removed; mutation accepted, refresh unsuccessful."
                    : "Point selection removal failed: \(error.localizedDescription)"
            }
        }
    }

    func removeWindowReference(_ reference: BridgeSavedWindowReference) {
        guard let collection = selectedCollection,
              reference.collection_id == collection.collection_id,
              savedWindowReferences.contains(where: {
                  $0.selection_id == reference.selection_id && $0.collection_id == collection.collection_id
              }),
              !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionRemoveWindow(settings: settings,
                                                         collectionID: collection.collection_id,
                                                         selectionID: reference.selection_id)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", envelope.result?.status == "OK" else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                savedWindowReferences.removeAll {
                    $0.selection_id == reference.selection_id && $0.collection_id == collection.collection_id
                }
                status = "Saved WINDOW reference removed; refreshing collection evidence…"
                let refreshedReferences = try await fetchWindowReferences(
                    collectionID: collection.collection_id, settings: settings
                )
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                guard !refreshedReferences.contains(where: { $0.selection_id == reference.selection_id }) else {
                    throw BridgeError.invalidPayload
                }
                savedWindowReferences = refreshedReferences
                status = "Historical saved WINDOW reference removed · bounded reference page; total coverage not reported."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "WINDOW reference removed; mutation accepted, refresh unsuccessful."
                    : "WINDOW reference removal failed: \(error.localizedDescription)"
            }
        }
    }
}
