import Foundation
import AppKit

extension DiscoveryModel {
    func loadSourceMediaImage(source: BridgeSource, sample: MediaSample, sampleIndex: Int,
                                      scope key: SourceKey?,
                                      manifestCommitment: String?,
                                      generation: UInt64, contextID: UUID, settings: BridgeStartupSettings,
                                      publishStatus: Bool = true) async {
        guard let key, generation == sourceMediaRequestGeneration,
              selectedSource?.presentationIdentity == source.presentationIdentity,
              sample.mediaState == .ready, let derivativeID = sample.derivativeID else { return }
        do {
            let scope = MediaScope.source(key)
            let scopeObject = try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope))
            let response = try await mediaExchange("media_image", arguments: [
                "scope": scopeObject, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard response.status == "OK", let manifestCommitment,
                  let bytes = response.result?.admittedBytes(
                      scope: scope, sample: sample, commitment: manifestCommitment
                  ) else {
                sourceMediaStatus = "Admitted source image unavailable; previous admitted image remains selected."
                return
            }
            let identity = MediaImageRequestIdentity(source: key, sample: sample, generation: generation)
            mediaImageCache.select(identity)
            let decoded = await mediaImageCache.image(
                for: identity, descriptor: MediaImageDescriptor(sample: sample), data: bytes
            )
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard decoded != nil else {
                if publishStatus, sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
                    sourceMediaStatus = "Admitted SOURCE image unavailable at PTS \(sample.pts); previous admitted image remains selected."
                }
                return
            }
            publishSourceImage(identity, source: source, indexedSample: (sampleIndex, sample), publishStatus: publishStatus)
        } catch {
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            if publishStatus, sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
                sourceMediaStatus = "Admitted SOURCE image unavailable at PTS \(sample.pts): \(error.localizedDescription)"
            }
        }
    }

    private func publishSourceImage(
        _ identity: MediaImageRequestIdentity, source: BridgeSource,
        indexedSample: (Int, MediaSample), publishStatus: Bool
    ) {
        let (sampleIndex, sample) = indexedSample
        sourceMediaSampleImageIdentities[source.presentationIdentity, default: [:]][sample.sampleID] = identity
        if sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
            mediaImageCache.select(identity)
            sourceMediaImageIdentities[source.presentationIdentity] = identity
            sourceMediaSelectionIndex[source.presentationIdentity] = sampleIndex
            sourceMediaPendingSelectionIndex[source.presentationIdentity] = nil
            if publishStatus {
                sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
            }
        }
    }

    func beginLibraryPreviewRequest(for source: BridgeSource, kind: String = "CONTACT_SHEET") -> LibraryPreviewRequest? {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return nil }
        selectLibrarySource(source)
        return libraryPreviewPresentation.beginRequest(
            for: source.presentationIdentity, startupContextID: startupContextID, kind: kind
        )
    }

    @discardableResult
    func applyLibraryPreviewResponse(
        _ request: LibraryPreviewRequest,
        responseKind: String? = nil,
        responseStreamIndex: Int?,
        metadata: LibraryPreviewMetadata? = nil,
        preview: NSImage?,
        status: String
    ) -> Bool {
        libraryPreviewPresentation.applyResponse(
            request, selectedIdentity: selectedSource?.presentationIdentity,
            startupContextID: startupContextID, responseKind: responseKind,
            responseStreamIndex: responseStreamIndex,
            metadata: metadata, preview: preview, status: status
        )
    }

    func loadLibraryPreview(_ source: BridgeSource, kind: String = "CONTACT_SHEET") {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED" else {
            selectLibrarySource(source)
            libraryPreviewImage = nil
            libraryPreviewStatus = "A verified occurrence identity is required for this preview."
            return
        }
        guard let request = beginLibraryPreviewRequest(for: source, kind: kind) else { return }
        libraryPreviewPresentation.markLoading(kind: kind)
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID, "preview_kind": kind,
                        ])
                    }
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                let result = envelope.result
                let previewStatus: String
                let metadata = LibraryPreviewMetadata.accepted(
                    envelopeStatus: envelope.status, resultStatus: result?.status,
                    availability: result?.availability, requestedKind: kind,
                    responseKind: result?.preview_kind, streamIndex: result?.stream_index, layout: result?.layout,
                    frameCount: result?.frame_count, offsets: result?.requested_sample_offsets_seconds,
                    timingBasis: result?.timing_basis
                )
                if let metadata,
                   let decodedImage = CachedPreviewByteAdmission.decodedImage(result?.preview_bytes_base64) {
                    previewStatus = "Cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet") · six requested offsets · not native PTS."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: metadata, preview: decodedImage, status: previewStatus
                    )
                } else {
                    previewStatus = "Cached preview unavailable for this revision."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: nil, preview: nil, status: previewStatus
                    )
                }
            } catch {
                applyLibraryPreviewResponse(
                    request, responseKind: nil, responseStreamIndex: nil,
                    metadata: nil, preview: nil, status: "Cached preview unavailable for this revision."
                )
            }
            isWorking = false
        }
    }
}
