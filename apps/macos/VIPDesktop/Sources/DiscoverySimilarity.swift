import Foundation

extension DiscoveryModel {
    struct SimilarityRequest {
        let requestID: UUID
        let contextID: UUID
        let settings: BridgeStartupSettings
        let retrievalMode: RetrievalMode
    }

    func beginSimilarityOperation() -> SimilarityRequest? {
        guard !isWorking, selectedCandidate?.candidate_ref != nil else { return nil }
        let requestID = UUID()
        activeDiscoveryOperationID = requestID
        activeSimilarityRequestID = requestID
        isWorking = true
        return SimilarityRequest(requestID: requestID, contextID: startupContextID,
                                 settings: startupSettings, retrievalMode: retrievalMode)
    }

    @discardableResult
    func applySimilarityResponse(
        _ response: BridgeEnvelope,
        mode: String,
        request: SimilarityRequest
    ) -> Bool {
        let requestID = request.requestID
        let contextID = request.contextID
        let settings = request.settings
        let retrievalMode = request.retrievalMode
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = response.status == "OK" ? response.result?.candidates ?? [] : []
        activeRepresentationIsExplicit = !candidates.isEmpty && candidates.allSatisfy { $0.candidate_type == "POINT" }
        activeRepresentationKind = activeRepresentationIsExplicit ? "POINT" : "UNKNOWN"
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        acknowledgedActualPilotSnapshot = nil
        acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        hybridTerminology = nil
        hybridLexicalState = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = response.status == "OK"
            ? "\(candidates.count) similar results · \(mode.lowercased())"
            : response.result?.error_code ?? response.error_code ?? response.status
        resultOrigin = response.status == "OK" ? .similarity(mode: mode) : nil
        completeDiscoveryOperation(requestID)
        return true
    }

    @discardableResult
    func applySimilarityFailure(
        message: String,
        request: SimilarityRequest
    ) -> Bool {
        let requestID = request.requestID
        let contextID = request.contextID
        let settings = request.settings
        let retrievalMode = request.retrievalMode
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        acknowledgedActualPilotSnapshot = nil
        acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        activeRepresentationKind = "UNKNOWN"
        activeRepresentationIsExplicit = false
        resultOrigin = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = message
        completeDiscoveryOperation(requestID)
        return true
    }

    var resultOriginLabel: String? {
        guard !candidates.isEmpty || !videoHits.isEmpty else { return nil }
        return switch resultOrigin {
        case .submittedQuery(let submission): "Submitted query: \(submission.query)"
        case .similarity(let mode): "Result origin: similar \(mode)"
        case nil: "Result origin: Not observed"
        }
    }

    func similar(mode: String) {
        guard let ref = selectedCandidate?.candidate_ref, !ref.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty,
              let request = beginSimilarityOperation() else { return }
        ensureBridgeAccessLease()
        let settings = request.settings
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "similarity", arguments: [
                            "candidate_ref": ref, "mode": mode, "top_k": 20,
                        ])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                _ = applySimilarityResponse(
                    response, mode: mode, request: request
                )
            } catch {
                _ = applySimilarityFailure(
                    message: error.localizedDescription, request: request
                )
            }
        }
    }
}
