import Foundation
import AVKit

extension DiscoveryModel {
    func playLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectLibrarySource(source)
        let identity = source.presentationIdentity
        let owner = PlaybackPresentationOwner.library(identity)
        guard let occurrenceID = verifiedOccurrence(source, owner: owner) else { return }
        guard !source.revision_id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            setPlaybackFailure("A verified source revision identity is required for source playback.", for: owner)
            return
        }
        let sourceRevisionID = source.revision_id
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let exchange = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.sourceIdentityPlayback(
                            occurrenceID: occurrenceID,
                            sourceRevisionID: sourceRevisionID,
                            settings: settings
                        )
                    }
                }.value
                let response = try decodePersonalLocalPlaybackResponse(
                    from: exchange.data,
                    expectedRequestID: exchange.requestID,
                    occurrenceID: occurrenceID,
                    sourceRevisionID: sourceRevisionID
                )
                guard startupContextID == requestContextID,
                      selectedSource?.presentationIdentity == identity else {
                    isWorking = false
                    return
                }
                guard let locator = response.source_locator else {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                    isWorking = false
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: assetURL)
                bindPlayer(AVPlayer(url: assetURL), to: owner, accessLease: playbackLease)
                previewStatus = "Source playback is inspection-only; no exact PTS seek is asserted."
            } catch {
                if startupContextID == requestContextID, selectedSource?.presentationIdentity == identity {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                }
            }
            isWorking = false
        }
    }

    func selectLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard selectedSource?.presentationIdentity != source.presentationIdentity else { return }
        mediaRequestGeneration &+= 1
        sourceMediaRequestGeneration &+= 1
        sourceMediaLoadingMoreIdentity = nil
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        mediaImageCache.select(nil)
        selectedSource = source
        let presentationIdentity = source.presentationIdentity
        if let samples = sourceMediaSamples[presentationIdentity],
           let priorIndex = sourceMediaSelectionIndex[presentationIdentity], samples.indices.contains(priorIndex),
           let identity = sourceMediaSampleImageIdentities[presentationIdentity]?[samples[priorIndex].sampleID],
           mediaImageCache.cachedImage(for: identity) != nil {
            mediaImageCache.select(identity)
            sourceMediaImageIdentities[presentationIdentity] = identity
            sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(samples[priorIndex].pts) · timebase \(samples[priorIndex].timebaseNum)/\(samples[priorIndex].timebaseDen)"
            return
        }
        mediaImageCache.select(sourceMediaImageIdentities[presentationIdentity])
        let priorIndex = sourceMediaSelectionIndex[presentationIdentity] ?? 0
        sourceMediaPendingSelectionIndex[presentationIdentity] = priorIndex
        sourceMediaStatus = "Requesting admitted source visual…"
        if let samples = sourceMediaSamples[presentationIdentity], samples.indices.contains(priorIndex),
           let key = sourceMediaScopeKeys[presentationIdentity],
           let commitment = sourceMediaManifestCommitments[presentationIdentity],
           mediaPresentationStartupConfiguration != nil {
            let generation = sourceMediaRequestGeneration
            let contextID = startupContextID
            let settings = startupSettings
            sourceMediaStatus = "Loading source sample at PTS \(samples[priorIndex].pts)…"
            Task {
                await loadSourceMediaImage(source: source, sample: samples[priorIndex], sampleIndex: priorIndex,
                                           scope: key, manifestCommitment: commitment,
                                           generation: generation, contextID: contextID, settings: settings)
            }
        } else if mediaPresentationStartupConfiguration != nil {
            Task { await requestSourceMedia(for: source) }
        }
    }

    func selectSourceMediaSample(_ index: Int, for source: BridgeSource) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity], samples.indices.contains(index) else {
            sourceMediaStatus = "Selected source sample is unavailable; previous admitted image remains selected."
            return
        }
        guard samples[index].mediaState == .ready else {
            sourceMediaStatus = "Selected source sample is unavailable; previous admitted image remains selected."
            return
        }
        hoveredSourceSampleIdentity = nil
        setSourceMediaVisibleGroup(index / LibrarySourceSampleGroups.maximumVisibleSamples, for: source.presentationIdentity)
        sourceMediaLoadingMoreIdentity = nil
        let presentationIdentity = source.presentationIdentity
        if let identity = sourceMediaSampleImageIdentities[presentationIdentity]?[samples[index].sampleID],
           mediaImageCache.cachedImage(for: identity) != nil {
            sourceMediaRequestGeneration &+= 1
            mediaImageCache.select(identity)
            sourceMediaImageIdentities[presentationIdentity] = identity
            sourceMediaSelectionIndex[presentationIdentity] = index
            sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(samples[index].pts) · timebase \(samples[index].timebaseNum)/\(samples[index].timebaseDen)"
            return
        }
        sourceMediaRequestGeneration &+= 1
        let generation = sourceMediaRequestGeneration
        mediaImageCache.select(nil)
        let contextID = startupContextID
        let settings = startupSettings
        sourceMediaPendingSelectionIndex[presentationIdentity] = index
        sourceMediaStatus = "Loading source sample at PTS \(samples[index].pts)…"
        Task { await loadSourceMediaImage(source: source, sample: samples[index], sampleIndex: index,
                                           scope: sourceMediaScopeKeys[presentationIdentity],
                                           manifestCommitment: sourceMediaManifestCommitments[presentationIdentity],
                                           generation: generation, contextID: contextID, settings: settings) }
    }

    private func verifiedOccurrence(_ source: BridgeSource, owner: PlaybackPresentationOwner) -> String? {
        guard let occurrenceID = source.occurrence_id,
              !occurrenceID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              source.occurrence_identity_state == "VERIFIED" else {
            setPlaybackFailure("A verified occurrence identity is required for source playback.", for: owner)
            return nil
        }
        return occurrenceID
    }
}
