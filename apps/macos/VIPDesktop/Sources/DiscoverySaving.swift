import Foundation

extension DiscoveryModel {
    func canSaveCurrentCandidate(_ candidate: BridgeCandidate) -> Bool {
        let isPointCandidate = candidate.candidate_type == "POINT"
            || (retrievalMode == .hybrid && candidate.location_kind == "POINT")
        guard isPointCandidate,
              activeRepresentationKind == "POINT",
              resultOrigin != nil,
              let candidateRef = candidate.candidate_ref,
              !candidateRef.isEmpty,
              selectedCandidate?.id == candidate.id else { return false }
        if activeRepresentationIsExplicit && activeRepresentationKind != "POINT" { return false }
        return true
    }

    func actualPilotWindowHitIdentity(_ hit: BridgeVideoHit,
                                      snapshot: BridgeMediaAcceptSnapshot) -> [String: Any]? {
        guard hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id, !occurrenceID.isEmpty,
              let sourceRevisionID = hit.source_revision_id, !sourceRevisionID.isEmpty,
              !snapshot.query_id.isEmpty,
              isValidSHA256(snapshot.query_sha256),
              isValidSHA256(snapshot.snapshot_sha256),
              isValidSHA256(snapshot.compatibility_sha256),
              !hit.generation_id.isEmpty, !hit.revision_id.isEmpty,
              isValidSHA256(hit.window_fingerprint),
              isValidSHA256(hit.source_sha256),
              hit.vector_row_id >= 0, hit.expected_ordinal >= 0,
              hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive,
              hit.timebase_num > 0, hit.timebase_den > 0 else {
            return nil
        }
        return [
            "query_id": snapshot.query_id,
            "query_sha256": snapshot.query_sha256,
            "snapshot_sha256": snapshot.snapshot_sha256,
            "compatibility_sha256": snapshot.compatibility_sha256,
            "generation_id": hit.generation_id,
            "revision_id": hit.revision_id,
            "row_id": hit.vector_row_id,
            "expected_ordinal": hit.expected_ordinal,
            "window_fingerprint": hit.window_fingerprint,
            "occurrence_id": occurrenceID,
            "source_revision_id": sourceRevisionID,
            "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        ]
    }

    func canSaveActualPilotVideoHit(_ hit: BridgeVideoHit) -> Bool {
        guard selectedCollection != nil,
              let snapshot = acknowledgedActualPilotSnapshot,
              acknowledgedActualPilotContextID == startupContextID,
              videoHits.contains(hit),
              actualPilotWindowHitIdentity(hit, snapshot: snapshot) != nil,
              !isWorking else { return false }
        return true
    }

    func saveActualPilotVideoHit(_ hit: BridgeVideoHit) {
        guard let collection = selectedCollection,
              canSaveActualPilotVideoHit(hit),
              let snapshot = acknowledgedActualPilotSnapshot,
              let hitIdentity = actualPilotWindowHitIdentity(hit, snapshot: snapshot),
              let operation = beginCollectionOperation() else { return }
        let hitBox = BridgeRequestArgumentsBox(hitIdentity)
        saveWindow(hitBox, to: collection, operation: operation, isCurrent: {
            self.acknowledgedActualPilotSnapshot == snapshot && self.videoHits.contains(hit)
        }) { reference in
            reference.hit_key.matches(hit, snapshot: snapshot)
        }
    }

    func canSavePersonalLocalWindow(_ hit: PersonalLocalSearchHit) -> Bool {
        guard selectedCollection != nil,
              acknowledgedPersonalLocalAcceptance == personalLocalAcceptance,
              let acceptance = acknowledgedPersonalLocalAcceptance,
              acceptance.startupContextID == startupContextID,
              personalLocalHits.contains(hit), !isWorking else { return false }
        return (try? mediaScope(for: hit, acceptance: acceptance)) != nil
    }

    func savePersonalLocalWindow(_ hit: PersonalLocalSearchHit) {
        guard let collection = selectedCollection,
              canSavePersonalLocalWindow(hit),
              let acceptance = acknowledgedPersonalLocalAcceptance,
              let operation = beginCollectionOperation() else { return }
        let hitBox = BridgeRequestArgumentsBox(personalLocalWindowHitIdentity(hit, acceptance: acceptance))
        saveWindow(hitBox, to: collection, operation: operation, isCurrent: {
            self.acknowledgedPersonalLocalAcceptance == acceptance && self.personalLocalHits.contains(hit)
        }) { reference in
            reference.hit_key.matches(hit, acceptance: acceptance)
        }
    }

    func saveCurrentCandidate() {
        guard let collection = selectedCollection,
              let candidate = selectedCandidate,
              canSaveCurrentCandidate(candidate),
              let ref = candidate.candidate_ref,
              !isWorking else { return }
        guard let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_add_candidate", arguments: [
                            "collection_id": collection.collection_id, "candidate_ref": ref,
                        ])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let selection = envelope.result?.selection,
                      selection.collection_id == collection.collection_id else { throw BridgeError.invalidPayload }
                mutationAccepted = true
                guard try await refreshSelectedCollectionEvidence(collection, operationID: operationID,
                                                                   contextID: contextID, settings: settings,
                                                                   requiringSelectionID: selection.selection_id) else { return }
                status = "Native source timing saved to collection."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Selection saved; mutation accepted, refresh unsuccessful."
                    : "Selection could not be saved: \(error.localizedDescription)"
            }
        }
    }

    private func addWindow(_ hit: BridgeRequestArgumentsBox, to collectionID: String, settings: BridgeStartupSettings) async throws -> Data {
        let data = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.collectionAddWindowReference(settings: settings, collectionID: collectionID, hit: hit.arguments)
            }
        }.value
        await pauseCollectionResponseForTesting()
        return data
    }

    private func saveWindow(
        _ hitBox: BridgeRequestArgumentsBox, to collection: BridgeCollection,
        operation: (UUID, UUID, BridgeStartupSettings),
        isCurrent: @escaping () -> Bool,
        matches: @escaping (BridgeSavedWindowReference) -> Bool
    ) {
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await addWindow(hitBox, to: collection.collection_id, settings: settings)
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      isCurrent() else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let reference = envelope.result?.reference,
                      reference.collection_id == collection.collection_id, matches(reference) else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                guard try await refreshSelectedCollectionEvidence(
                    collection, operationID: operationID, contextID: contextID, settings: settings,
                    requiringWindowReferenceID: reference.selection_id
                ) else { return }
                status = "VIDEO_WINDOW saved; collection evidence refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "VIDEO_WINDOW saved; mutation accepted, collection refresh unsuccessful."
                    : "VIDEO_WINDOW could not be saved: \(error.localizedDescription)"
            }
        }
    }
}

private extension HitKey {
    func matches(_ hit: BridgeVideoHit, snapshot: BridgeMediaAcceptSnapshot) -> Bool {
        guard queryID == snapshot.query_id,
              querySHA256 == snapshot.query_sha256,
              snapshotSHA256 == snapshot.snapshot_sha256,
              compatibilitySHA256 == snapshot.compatibility_sha256,
              occurrenceID == hit.occurrence_id,
              sourceRevisionID == hit.source_revision_id,
              streamIndex == Int64(hit.stream_index),
              startPTS == Int64(hit.start_pts),
              endPTSExclusive == Int64(hit.end_pts_exclusive),
              timebaseNum == Int64(hit.timebase_num),
              timebaseDen == Int64(hit.timebase_den) else { return false }
        return true
    }
}

private extension HitKey {
    func matches(_ hit: PersonalLocalSearchHit, acceptance: PersonalLocalSearchAcceptance) -> Bool {
        guard queryID == acceptance.queryID,
              querySHA256 == acceptance.querySHA256,
              snapshotSHA256 == acceptance.snapshotSHA256,
              compatibilitySHA256 == acceptance.compatibilitySHA256,
              occurrenceID == hit.occurrence_id,
              sourceRevisionID == hit.source_revision_id,
              startPTS == Int64(hit.start_pts),
              endPTSExclusive == Int64(hit.end_pts_exclusive) else { return false }
        return true
    }
}
