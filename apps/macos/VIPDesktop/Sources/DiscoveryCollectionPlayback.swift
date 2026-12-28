import Foundation

extension DiscoveryModel {
    static func collectionSeekResolutionError(from envelope: BridgeEnvelope) -> String? {
        let statuses = [envelope.status, envelope.result?.status]
        let detail = envelope.result?.error_code ?? envelope.error_code
        if statuses.contains("UNAVAILABLE") {
            let code = detail ?? "SOURCE_SEEK_UNAVAILABLE"
            return unavailableSeekMessage(code)
        }
        if statuses.contains("ERROR") {
            let code = detail.flatMap { $0.isEmpty ? nil : $0 } ?? "ERROR"
            return "Bridge error (\(code))."
        }
        guard let code = envelope.error_code, !code.isEmpty else { return nil }
        return "Bridge error (\(code))."
    }

    private static func unavailableSeekMessage(_ code: String) -> String {
        if ["SOURCE_SEEK_UNAVAILABLE", "SOURCE_UNAVAILABLE"].contains(code) {
            return "Source is unavailable or could not be verified (\(code))."
        }
        return "Source seek unavailable (\(code))."
    }

    func resolveSavedSeekAction(_ selection: BridgeSavedSelection) -> () -> Void {
        { [weak self] in self?.resolveSeek(selection) }
    }

    func resolveSavedSeekAction(_ reference: BridgeSavedWindowReference) -> () -> Void {
        { [weak self] in self?.resolveSeek(reference) }
    }

    func resolveSeek(_ selection: BridgeSavedSelection) {
        resolveSavedTarget(.point(selection))
    }

    func resolveSeek(_ reference: BridgeSavedWindowReference) {
        resolveSavedTarget(.window(reference))
    }

    private func resolveSavedTarget(_ target: SavedSeekTarget) {
        guard selectedCollection?.collection_id == target.collectionID,
              target.isPresent(in: savedSelections, windows: savedWindowReferences),
              let (operationID, contextID, settings) = beginCollectionOperation() else { return }
        clearPlayer()
        collectionSeekStatus[target.selectionID] = "Resolving saved \(target.label) timing…"
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionSeekRequest(settings: settings, collectionID: target.collectionID, selectionID: target.selectionID)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      selectedCollection?.collection_id == target.collectionID,
                      target.isPresent(in: savedSelections, windows: savedWindowReferences) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let reason = Self.collectionSeekResolutionError(from: envelope) {
                    clearPlayer()
                    collectionSeekStatus[target.selectionID] = "Saved \(target.label) timing could not be resolved: \(reason)"
                    return
                }
                guard envelope.status == "OK", let result = envelope.result, result.status == "OK",
                      result.resolution_state == "AUTHORIZED_AT_RESOLUTION_TIME", let seek = result.seek_request,
                      target.matches(seek),
                      result.source_locator == nil else { throw BridgeError.invalidPayload }
                collectionSeekStatus[target.selectionID] = target.resolvedMessage
                try await performCollectionSeekPlayback(
                    selectionID: target.selectionID, collectionID: target.collectionID,
                    occurrenceID: seek.occurrence_id, sourceRevisionID: seek.source_revision_id,
                    pts: seek.target_pts, timebaseNumerator: seek.timebase_num,
                    timebaseDenominator: seek.timebase_den, operationID: operationID,
                    contextID: contextID, settings: settings
                )
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                clearPlayer()
                let status = collectionSeekStatus[target.selectionID] ?? ""
                collectionSeekStatus[target.selectionID] = status.contains("requesting fresh playback authorization")
                    ? "Fresh playback authorization refused: \(error.localizedDescription)"
                    : "Saved \(target.label) timing could not be resolved: \(error.localizedDescription)"
            }
        }
    }

    @MainActor
    private func performCollectionSeekPlayback(
        selectionID: String, collectionID: String, occurrenceID: String, sourceRevisionID: String,
        pts: Int, timebaseNumerator: Int, timebaseDenominator: Int,
        operationID: UUID, contextID: UUID, settings: BridgeStartupSettings
    ) async throws {
        guard let presentationTime = sourcePTSAsCMTime(pts: pts, timebaseNumerator: timebaseNumerator,
                                                      timebaseDenominator: timebaseDenominator) else {
            throw BridgeError.invalidPayload
        }
        collectionSeekStatus[selectionID] = "Source timing validated · requesting fresh playback authorization…"
        let exchange = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.sourceIdentityPlayback(occurrenceID: occurrenceID,
                                                  sourceRevisionID: sourceRevisionID,
                                                  settings: settings)
            }
        }.value
        let playback = try decodePersonalLocalPlaybackResponse(
            from: exchange.data, expectedRequestID: exchange.requestID,
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID
        )
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
              selectedCollection?.collection_id == collectionID,
              containsSelection(selectionID, in: collectionID), let locator = playback.source_locator else { throw BridgeError.operationFailure("PLAYBACK_REFUSED") }

        collectionSeekStatus[selectionID] = "Playback authorized · validating source track segments…"
        let assetURL = URL(fileURLWithPath: locator)
        let playbackLease = acquirePlaybackLease(for: assetURL)
        let target = try await mappedTarget(presentationTime, url: assetURL)
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
              selectedCollection?.collection_id == collectionID,
              containsSelection(selectionID, in: collectionID) else { return }

        let player = makePlaybackPlayer(assetURL)
        let owner = PlaybackPresentationOwner.candidate("collection:\(collectionID):\(selectionID)")
        bindPlayer(player, to: owner, accessLease: playbackLease)
        collectionSeekStatus[selectionID] = SourceTimingFormatting.seekInProgress(
            pts: pts, timebaseNumerator: timebaseNumerator, timebaseDenominator: timebaseDenominator
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = ownsCollectionOperation(operationID, contextID: contextID, settings: settings)
            && selectedCollection?.collection_id == collectionID
            && playerPresentationOwner == owner
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            playback: (player, isCurrent),
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: pts, timebaseNumerator: timebaseNumerator, timebaseDenominator: timebaseDenominator
            ),
            publishStatus: { self.collectionSeekStatus[selectionID] = $0 }
        )
    }

    private func containsSelection(_ selectionID: String, in collectionID: String) -> Bool {
        savedSelections.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID })
            || savedWindowReferences.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID })
    }
}
