import Foundation

extension DiscoveryModel {
    func loadIndexManager() {
        guard !isWorking else { return }
        let requestID = UUID()
        let contextID = startupContextID
        activeIndexManagerRequestID = requestID
        indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
        indexSummary = "Checking index status…"
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer {
                if activeIndexManagerRequestID == requestID {
                    activeIndexManagerRequestID = nil
                    isWorking = false
                }
            }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "index_manager", arguments: [:])
                    }
                }.value
                #if DEBUG
                await indexManagerResponseBarrierForTesting?()
                #endif
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard activeIndexManagerRequestID == requestID,
                      contextID == startupContextID, settings == startupSettings else { return }
                guard envelope.status == "OK", let result = envelope.result, result.status == "OK",
                      let evidenceState = result.index_evidence_state, !evidenceState.isEmpty,
                      let sourceCount = result.source_count, sourceCount >= 0,
                      let activationState = result.activation_state, !activationState.isEmpty,
                      let capability = result.mutation_capability,
                      ["AUTHORIZED_SYNTHETIC_RECOVERY", "UNAVAILABLE", "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"].contains(capability),
                      let preview = result.reconciliation_preview else {
                    throw BridgeError.invalidPayload
                }
                indexMutationCapability = capability
                indexSummary = "Index \(evidenceState) · \(sourceCount) sources · activation \(activationState) · mutations \(capability)"
                status = "Read-only reconciliation preview: \(preview.count) operations."
            } catch {
                guard activeIndexManagerRequestID == requestID,
                      contextID == startupContextID, settings == startupSettings else { return }
                indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
                indexSummary = "Index status unavailable or invalid: \(error.localizedDescription)"
                status = "Index status failed or unavailable; prior reconciliation preview is no longer current."
            }
        }
    }

    func reconcileIndex() {
        guard indexReconciliationAuthorizedAtStartup,
              indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY", !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            var shouldRefresh = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "index_manager_reconcile", arguments: [:])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                status = response.status == "OK" ? "Authorized synthetic reconciliation completed." : (response.result?.error_code ?? response.error_code ?? "Synthetic reconciliation unavailable.")
                shouldRefresh = response.status == "OK"
            } catch { status = error.localizedDescription }
            isWorking = false
            if shouldRefresh { loadIndexManager() }
        }
    }
}
