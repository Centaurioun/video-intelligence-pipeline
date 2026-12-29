import Foundation

extension DiscoveryModel {
    func beginSearchSubmission() -> DiscoverySubmission? {
        guard !isWorking else { return nil }
        guard let submission = discoveryQueryPresentation.begin(
            query: query,
            mode: retrievalMode,
            contextID: startupContextID
        ) else { return nil }
        activeDiscoveryOperationID = submission.id
        activeSearchSubmissionID = submission.id
        activeSimilarityRequestID = nil
        isWorking = true
        status = "Searching the local index…"
        return submission
    }

    nonisolated private static func runSearch(
        _ submission: DiscoverySubmission, settings: BridgeStartupSettings, bridge: PythonBridge
    ) throws -> Data {
        let operation: String
        var arguments: [String: Any] = ["query": submission.query, "top_k": 20]
        switch submission.mode {
        case .dense: operation = "search"
        case .hybrid:
            operation = "search_hybrid"
            arguments["per_query_top_k"] = 10
        case .video:
            operation = videoSearchOperation(settings)
        }
        return try bridge.run(settings: settings, operation: operation, arguments: arguments)
    }

    nonisolated private static func videoSearchOperation(_ settings: BridgeStartupSettings) -> String {
        if settings.actualPilotRetrievalConfiguration != nil || settings.personalLocalRetrievalConfiguration != nil {
            return "search_actual_pilot_video"
        }
        return settings.localV2Selected ? "search_video_v2" : "search_video"
    }

    func search() {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty, !isWorking else { return }
        ensureBridgeAccessLease()
        let settings = startupSettings
        guard let submission = beginSearchSubmission() else { return }
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        selectedCandidate = nil
        selectedVideoHit = nil
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try Self.runSearch(submission, settings: settings, bridge: bridge)
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                var acknowledgedSnapshot: BridgeMediaAcceptSnapshot? = nil
                if submission.mode == .video,
                   settings.actualPilotRetrievalConfiguration != nil,
                   response.status == "OK",
                   let snapshot = response.result?.resolvedMediaAcceptSnapshot {
                    if await acknowledgeActualPilotSnapshot(
                        snapshot,
                        settings: settings,
                        contextID: submission.contextID
                    ) {
                        acknowledgedSnapshot = snapshot
                    }
                }
                _ = applySearchResponse(
                    response,
                    submission: submission,
                    settings: settings,
                    acknowledgedActualPilotSnapshot: acknowledgedSnapshot
                )
            } catch {
                _ = applySearchFailure(message: error.localizedDescription, submission: submission)
            }
        }
    }

#if DEBUG
    @MainActor static var selectResponseBarrierForTesting: ((String) async -> Void)?
#endif

    private struct SelectionOperationContext {
        let operationID: UUID
        let contextID: UUID
        let settings: BridgeStartupSettings
        let mode: RetrievalMode
        let searchMode: DiscoverSearchMode
        let section: WorkspaceSection
        let hadCandidates: Bool
    }

    @discardableResult
    func select(_ candidate: BridgeCandidate) -> Task<Void, Never>? {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return nil }
        guard let ref = candidate.candidate_ref, !ref.isEmpty else {
            applyDirectSelection(candidate)
            return nil
        }
        guard !manifestPath.isEmpty, !indexRoot.isEmpty else { return nil }
        ensureBridgeAccessLease()
        let selectionContext = beginSelectionOperation()
        return Task {
            defer { completeDiscoveryOperation(selectionContext.operationID) }
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: selectionContext.settings, operation: "candidate_detail", arguments: ["candidate_ref": ref])
                    }
                }.value
#if DEBUG
                await Self.selectResponseBarrierForTesting?(ref)
#endif
                guard isCurrentSelectionOperation(selectionContext) else { return }
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                clearPlayer()
                previewStatus = "Preview not requested."
                selectedCandidate = response.result?.candidate?.mergingHybridMetadata(from: candidate)
                if selectedCandidate == nil { status = response.result?.error_code ?? "Candidate detail unavailable." }
            } catch {
                guard isCurrentSelectionOperation(selectionContext) else { return }
                status = error.localizedDescription
            }
        }
    }

    private func applyDirectSelection(_ candidate: BridgeCandidate) {
        clearPlayer()
        if candidate.hasVerifiedSourceIdentity {
            previewStatus = "Preview not requested."
            cachedPreviewStatus = "Cached contact sheet not requested."
        } else {
            previewStatus = "Unavailable without session candidate reference."
            cachedPreviewStatus = "Cached contact sheet unavailable for hybrid point results."
        }
        cachedPreviewImage = nil
        selectedCandidate = candidate
    }

    private func beginSelectionOperation() -> SelectionOperationContext {
        let context = SelectionOperationContext(
            operationID: UUID(),
            contextID: startupContextID,
            settings: startupSettings,
            mode: retrievalMode,
            searchMode: discoverSearchMode,
            section: section,
            hadCandidates: !candidates.isEmpty
        )
        activeDiscoveryOperationID = context.operationID
        isWorking = true
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        return context
    }

    private func isCurrentSelectionOperation(_ context: SelectionOperationContext) -> Bool {
        guard !Task.isCancelled,
              activeDiscoveryOperationID == context.operationID,
              startupContextID == context.contextID,
              startupSettings == context.settings else {
            return false
        }
        return retrievalMode == context.mode
            && discoverSearchMode == context.searchMode
            && section == context.section
            && (!context.hadCandidates || !candidates.isEmpty)
    }
}
