import Foundation

extension DiscoveryModel {
    func searchPersonalLocal(using suppliedClient: PersonalLocalDiscoveryClient? = nil) async {
        guard validatePersonalSearch() else { return }
        let submittedQuery = personalLocalQuery
        let submittedTopK = personalLocalTopK
        let submittedInputGeneration = personalLocalInputGeneration
        let presentationID = UUID()
        let contextID = startupContextID
        let modeContextID = discoverModeContextID
        let settings = startupSettings
        beginPersonalPresentation(presentationID)
        defer { finishPersonalPresentation(presentationID) }

        func searchStillCurrent() -> Bool {
            guard !Task.isCancelled, activePersonalLocalPresentationID == presentationID,
                  startupContextID == contextID, startupSettings == settings,
                  discoverModeContextID == modeContextID, personalLocalQuery == submittedQuery,
                  personalLocalTopK == submittedTopK, discoverSearchMode == .personalLocal else {
                restorePersonalLocalStatusAfterInvalidatedSearch(
                    presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                    inputGeneration: submittedInputGeneration
                )
                return false
            }
            return true
        }

        do {
            let response = try await (suppliedClient ?? personalLocalDiscoveryClient)
                .searchPersonalLocalLibrary(query: submittedQuery, topK: submittedTopK)
            guard searchStillCurrent() else { return }
            guard ["OK", "NO_MATCH"].contains(response.status) else {
                reportSearchFailure(response)
                return
            }
            guard let identity = SearchResponseIdentity(response, query: submittedQuery) else {
                reportSnapshotMismatch()
                return
            }
            let acceptedMediaSnapshot = personalSnapshot(
                identity, query: submittedQuery, topK: submittedTopK, hitCount: response.hits.count
            )
            // Acknowledgement establishes the exact hit set used by collection saves. It is
            // independent from optional visual presentation and never implies availability.
            if suppliedClient == nil {
                guard let acceptedMediaSnapshot else {
                    reportSnapshotMismatch()
                    return
                }
                let acknowledgement = await acknowledgePersonalLocalSnapshot(
                    acceptedMediaSnapshot, settings: settings, contextID: contextID
                )
                let current = searchStillCurrent()
                guard current, acknowledgement == .accepted else {
                    // The bridge has one ACK slot. Keep historical hits on screen, but retire
                    // their rights if this request replaced the slot or may have done so.
                    if acknowledgement != .rejected, activePersonalLocalPresentationID == presentationID,
                       startupContextID == contextID {
                        revokePersonalSnapshotRights()
                    }
                    if current {
                        personalLocalStatus = "Showing previous accepted results. Search acknowledgement failed."
                    }
                    return
                }
                acknowledgedPersonalLocalAcceptance = acceptedMediaSnapshot
                livePersonalLocalMediaAcceptance = mediaPresentationStartupConfiguration == nil ? nil : acceptedMediaSnapshot
                mediaRequestGeneration &+= 1
            } else {
                revokePersonalSnapshotRights()
            }
            replacePersonalSelection(with: acceptedMediaSnapshot)
            guard searchStillCurrent() else { return }
            await presentPersonalResults(response, acceptance: acceptedMediaSnapshot, settings: settings, contextID: contextID)
        } catch {
            guard searchStillCurrent() else { return }
            let message = "Personal Local search failed: \(error.localizedDescription)"
            personalLocalStatus = personalLocalHits.isEmpty ? message : "Showing previous accepted results. \(message)"
        }
    }

    private func revokePersonalSnapshotRights() {
        livePersonalLocalMediaAcceptance = nil
        acknowledgedPersonalLocalAcceptance = nil
        mediaRequestGeneration &+= 1
    }

    private func validatePersonalSearch() -> Bool {
        guard discoverSearchMode == .personalLocal, !isWorking else { return false }
        if personalLocalLibrarySearchStartupConfiguration == nil {
            personalLocalStatus = "Personal Local capability is unavailable."
        } else if personalLocalQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            personalLocalStatus = "Enter a search query."
        } else if !(1...100).contains(personalLocalTopK) {
            personalLocalStatus = "Result limit must be between 1 and 100."
        } else {
            return true
        }
        personalLocalHits = []
        revokePersonalSnapshotRights()
        replacePersonalSelection(with: nil)
        previewStatus = "Original playback not requested."
        return false
    }

    private func reportSnapshotMismatch() {
        personalLocalStatus = personalLocalHits.isEmpty
            ? "Personal Local response did not match the submitted query or snapshot."
            : "Showing previous accepted results. The new response did not match the submitted query or snapshot."
    }

    private func personalSnapshot(
        _ identity: SearchResponseIdentity, query: String, topK: Int, hitCount: Int
    ) -> PersonalLocalSearchAcceptance? {
        guard let configuration = personalLocalLibrarySearchStartupConfiguration else { return nil }
        return PersonalLocalSearchAcceptance(
            query: query, queryID: identity.id, snapshotSHA256: identity.snapshot,
            compatibilitySHA256: identity.compatibility, querySHA256: identity.digest,
            topK: topK, hitCount: hitCount,
            requestID: acceptedRequestID(contextID: startupContextID, digest: identity.digest),
            startupContextID: startupContextID, configuration: configuration
        )
    }

    private func presentPersonalResults(
        _ response: PersonalLocalSearchResponse, acceptance acceptedMediaSnapshot: PersonalLocalSearchAcceptance?,
        settings: BridgeStartupSettings, contextID: UUID
    ) async {
        guard response.status == "OK" else {
            personalLocalHits = []
            personalLocalMediaStatus = "No matching moments have visual samples."
            personalLocalStatus = "No matching moments were found."
            return
        }
        personalLocalHits = response.hits
        personalLocalStatus = "Found \(response.hits.count) source-attributed result(s)."
        if let acceptedMediaSnapshot, mediaPresentationStartupConfiguration != nil {
            await requestVisibleMedia(for: response.hits, acceptance: acceptedMediaSnapshot,
                                      settings: settings, contextID: contextID)
        }
    }

    private func beginPersonalPresentation(_ presentationID: UUID) {
        activePersonalLocalPresentationID = presentationID
        personalLocalStatus = personalLocalHits.isEmpty
            ? "Searching Personal Local index…"
            : "Searching Personal Local index… · showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query")"
        isWorking = true
    }

    private func finishPersonalPresentation(_ presentationID: UUID) {
        if activePersonalLocalPresentationID == presentationID {
            activePersonalLocalPresentationID = nil
            isWorking = false
        }
    }
}
