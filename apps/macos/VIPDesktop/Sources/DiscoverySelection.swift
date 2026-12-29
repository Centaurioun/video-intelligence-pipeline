import Foundation

extension DiscoveryModel {
    func clearPresentationAndSelection() {
        candidates = []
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
        activeRepresentationKind = retrievalMode == .video ? "VIDEO_WINDOW" : "POINT"
        activeRepresentationIsExplicit = false
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        resultOrigin = nil
    }

    func invalidateDiscoveryRequestState() {
        discoveryQueryPresentation.invalidate()
        activeSearchSubmissionID = nil
        activeSimilarityRequestID = nil
        resultOrigin = nil
    }

    func completeDiscoveryOperation(_ operationID: UUID) {
        guard activeDiscoveryOperationID == operationID else { return }
        activeDiscoveryOperationID = nil
        if activeSearchSubmissionID == operationID { activeSearchSubmissionID = nil }
        if activeSimilarityRequestID == operationID { activeSimilarityRequestID = nil }
        isWorking = false
    }

    func handleRetrievalModeChange() {
        bridge.invalidatePresentation()
        invalidateDiscoveryRequestState()
        clearPresentationAndSelection()
        status = "Mode changed to \(retrievalMode.rawValue). Run search to query."
    }

    func handleDiscoverSearchModeChange() {
        discoverModeContextID = UUID()
        sourceMediaRequestGeneration &+= 1
        sourceMediaLoadingMoreIdentity = nil
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        bridge.invalidatePresentation()
        invalidateDiscoveryRequestState()
        clearPresentationAndSelection()
        revokePersonalLocalPresentationAcceptance()
        livePersonalLocalMediaAcceptance = nil
        selectedPersonalLocalHit = nil
        personalLocalAcceptance = nil
        acknowledgedPersonalLocalAcceptance = nil
        clearPlayer()
        if discoverSearchMode == .workspace {
            personalLocalHits = []
        } else {
            personalLocalStatus = "Personal Local session is not connected."
        }
    }

    func invalidatePersonalLocalResultsForQueryChange() {
        personalLocalInputGeneration &+= 1
        discoverModeContextID = UUID()
        mediaRequestGeneration &+= 1
        revokePersonalLocalPresentationAcceptance()
        livePersonalLocalMediaAcceptance = nil
        if !isWorking { personalLocalStatus = personalLocalHits.isEmpty
            ? "Run search to query the current text."
            : "Showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query") · submit to replace." }
    }

    private func revokePersonalLocalPresentationAcceptance() {
        activePersonalLocalSearchID = nil
        if let configuration = personalLocalLibrarySearchStartupConfiguration {
            personalLocalLibrarySearchCapability = .configured(configuration)
        }
    }

    func restorePersonalLocalStatusAfterInvalidatedSearch(
        presentationID: UUID, contextID: UUID, submittedQuery: String, inputGeneration: UInt64
    ) {
        guard activePersonalLocalPresentationID == presentationID,
              startupContextID == contextID, discoverSearchMode == .personalLocal else { return }
        if personalLocalHits.isEmpty {
            if Task.isCancelled {
                personalLocalStatus = "Personal Local search was cancelled."
            } else if personalLocalInputGeneration != inputGeneration {
                personalLocalStatus = "Personal Local search context changed before acceptance."
            } else {
                personalLocalStatus = "Personal Local session is not connected."
            }
        } else {
            personalLocalStatus = "Showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query") · submit to replace."
        }
    }

    func acceptedRequestID(contextID: UUID, digest: String) -> String? {
        guard case .operationallyAccepted(_, let requestID, let context, let acceptedDigest) =
                personalLocalLibrarySearchCapability,
              context == contextID, acceptedDigest == digest else { return nil }
        return requestID
    }

    func replacePersonalSelection(with acceptedMediaSnapshot: PersonalLocalSearchAcceptance?) {
        selectedPersonalLocalHit = nil
        clearPlayer()
        personalLocalAcceptance = acceptedMediaSnapshot
        mediaRequestGeneration &+= 1
        personalLocalCardImageIdentities = [:]
        selectedPersonalLocalImageIdentity = nil
        selectedPersonalLocalImageHitID = nil
        personalLocalMediaSamples = [:]
        personalLocalMediaSelectionIndex = [:]
    }

    func reportSearchFailure(_ response: PersonalLocalSearchResponse) {
        let message: String
        switch response.status {
        case "UNAVAILABLE", "ERROR":
            message = response.error_code ?? "Personal Local search is unavailable."
        default:
            message = "Unexpected Personal Local response: \(response.status)."
        }
        personalLocalStatus = personalLocalHits.isEmpty ? message : "Showing previous accepted results. \(message)"
    }
}
