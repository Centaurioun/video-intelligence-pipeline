import Foundation

extension DiscoveryModel {
    func handleStartupSettingsChange() {
        bridge.invalidatePresentation()
        leaseHolder.replaceBridgeLease(nil)
        startupContextID = UUID()
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        let active = [activeCollectionOperationID, activeMediaStatusRequestID,
                      activeIndexManagerRequestID, activeLibraryCatalogRequestID]
        if active.contains(where: { $0 != nil }) {
            activeCollectionOperationID = nil
            activeMediaStatusRequestID = nil
            activeIndexManagerRequestID = nil
            activeLibraryCatalogRequestID = nil
            isWorking = false
        }
        resetCollectionAndIndexState()
        resetMediaState()
        resetPersonalSearchState()
        invalidateDiscoveryRequestState()
        activeLibraryRequestID = nil
        activeLibraryCatalogRequestID = nil
        libraryCatalogItems = []
        libraryCatalogPage = .initial
        libraryCatalogDeclaredCount = nil
        libraryCatalogFilteredCount = nil
        libraryCatalogFilterState = LibraryCatalogFilterState()
        libraryCatalogNextOffset = nil
        libraryCatalogScope = .unobserved
        selectedLibraryCatalogKey = nil
        libraryPresentation.invalidateForContextChange()
        libraryPreviewPresentation.invalidateForStartupContextChange()
        clearPresentationAndSelection()
        status = "Startup configuration changed. Current library presentation cleared."
    }

    private func resetCollectionAndIndexState() {
        collections = []
        selectedCollection = nil
        newCollectionTitle = ""
        renameCollectionTitle = ""
        savedSelections = []
        savedWindowReferences = []
        collectionSeekStatus = [:]
        mediaStatusSummary = "Media metadata status has not been checked."
        mediaOperationEligibility = [:]
        mediaStatusPresenceCounts = [:]
        mediaStatusIndexCounts = [:]
        mediaStatusPreviewCounts = [:]
        indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
        indexSummary = "Index status not checked."
    }

    private func resetMediaState() {
        mediaRequestGeneration &+= 1
        sourceMediaRequestGeneration &+= 1
        sourceMediaScopeKeys.removeAll()
        sourceMediaManifestCommitments.removeAll()
        sourceMediaSampleImageIdentities.removeAll()
        sourceMediaNextOffsets.removeAll()
        sourceMediaPendingSelectionIndex.removeAll()
        sourceMediaVisibleGroupIndices = [:]
        sourceMediaVisibleGroupRevisions = [:]
        hoveredSourceSampleIdentity = nil
        sourceMediaImageIdentities.removeAll()
        sourceMediaLoadingMoreIdentity = nil
        personalLocalCardImageIdentities.removeAll()
        selectedPersonalLocalImageIdentity = nil
        selectedPersonalLocalImageHitID = nil
        sourceMediaSamples.removeAll()
        sourceMediaSelectionIndex.removeAll()
        sourceMediaStatus = "Select a source to request an admitted visual."
        mediaImageCache.select(nil)
    }

    private func resetPersonalSearchState() {
        activePersonalLocalSearchID = nil
        personalLocalHits = []
        selectedPersonalLocalHit = nil
        personalLocalAcceptance = nil
        acknowledgedPersonalLocalAcceptance = nil
        livePersonalLocalMediaAcceptance = nil
        personalLocalStatus = personalLocalLibrarySearchStartupConfiguration == nil
            ? "Personal Local capability is unavailable."
            : "Personal Local session is not connected."
        if let configuration = personalLocalLibrarySearchStartupConfiguration {
            personalLocalLibrarySearchCapability = .configured(configuration)
        }
    }
}
