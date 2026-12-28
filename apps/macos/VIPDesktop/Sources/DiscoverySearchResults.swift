import Foundation

extension DiscoveryModel {
    func ownsPlayer(for owner: PlaybackPresentationOwner) -> Bool {
        owner.owns(playerPresentationOwner)
    }

    func applySearchResponse(
        _ response: BridgeEnvelope,
        forMode mode: RetrievalMode,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) {
        guard retrievalMode == mode, startupSettings == settings else { return }
        let completedEmptyOutcome = response.status == "NO_MATCH"
            && (response.result?.status == "NO_MATCH" || response.result?.status == "ABSTAIN")
        if response.status != "OK" && !completedEmptyOutcome {
            applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                forMode: mode
            )
            return
        }
        applySuccessfulSearchResponse(
            response,
            forMode: mode,
            settings: settings,
            acknowledgedActualPilotSnapshot: acknowledgedActualPilotSnapshot
        )
    }

    private func applySuccessfulSearchResponse(
        _ response: BridgeEnvelope,
        forMode mode: RetrievalMode,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) {
        selectedCandidate = nil
        selectedVideoHit = nil
        self.acknowledgedActualPilotSnapshot = nil
        self.acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        hybridTerminology = mode == .hybrid ? response.result?.terminology : nil
        hybridLexicalState = mode == .hybrid ? response.result?.lexical_state : nil
        activeRepresentationKind = response.result?.representation_kind ?? (mode == .video ? "VIDEO_WINDOW" : "POINT")
        activeRepresentationIsExplicit = response.result?.representation_kind != nil
        if mode == .video {
            candidates = []
            let rawHits = response.result?.hits ?? []
            videoHits = rawHits.map {
                $0.withProvenanceDefaults(
                    generationID: response.result?.generation_id,
                    revisionID: response.result?.revision_id,
                    videoSpaceID: response.result?.video_space_id
                )
            }
            if let snapshot = acknowledgedActualPilotSnapshot, response.status == "OK" {
                self.acknowledgedActualPilotSnapshot = snapshot
                self.acknowledgedActualPilotContextID = startupContextID
            }
            let sessionLabel = settings.personalLocalRetrievalConfiguration != nil
                ? "personal local retrieval session"
                : (settings.actualPilotRetrievalConfiguration != nil
                ? "actual-pilot retrieval session"
                : (settings.localV2Selected ? "local V2 session" : "local synthetic runtime")
                )
            status = "\(videoHits.count) VIDEO_WINDOW hits · \(sessionLabel)"
            let generation = videoHitPreviewGeneration
            let hitsForPreview = videoHits
            let contextID = startupContextID
            if !hitsForPreview.isEmpty {
                Task {
                    await loadVisibleVideoHitPreviews(
                        for: hitsForPreview,
                        generation: generation,
                        settings: settings,
                        contextID: contextID
                    )
                }
            }
        } else {
            videoHits = []
            candidates = response.result?.candidates ?? []
            status = "\(candidates.count) results · \(mode.rawValue.lowercased()) · local synthetic runtime"
        }
    }

    @discardableResult
    func applySearchResponse(
        _ response: BridgeEnvelope,
        submission: DiscoverySubmission,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              startupSettings == settings else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        let completedEmptyOutcome = response.status == "NO_MATCH"
            && (response.result?.status == "NO_MATCH" || response.result?.status == "ABSTAIN")
        guard response.status == "OK" || completedEmptyOutcome else {
            return applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                submission: submission
            )
        }
        guard discoveryQueryPresentation.accept(
            token: submission.id,
            mode: retrievalMode,
            contextID: startupContextID
        ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        applySuccessfulSearchResponse(
            response,
            forMode: submission.mode,
            settings: settings,
            acknowledgedActualPilotSnapshot: acknowledgedActualPilotSnapshot
        )
        resultOrigin = .submittedQuery(submission)
        completeDiscoveryOperation(submission.id)
        return true
    }

    func applySearchFailure(message: String, forMode mode: RetrievalMode) {
        guard retrievalMode == mode else { return }
        clearPresentationAndSelection()
        status = message
    }

    @discardableResult
    func applySearchFailure(message: String, submission: DiscoverySubmission) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              discoveryQueryPresentation.fail(
                token: submission.id,
                mode: retrievalMode,
                contextID: startupContextID
              ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }
        clearPresentationAndSelection()
        status = message
        completeDiscoveryOperation(submission.id)
        return true
    }
}
