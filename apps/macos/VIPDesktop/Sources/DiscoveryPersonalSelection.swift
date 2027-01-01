import Foundation
import AppKit

extension DiscoveryModel {
    func selectPersonalLocalHit(_ hit: PersonalLocalSearchHit) {
        guard let currentHit = personalLocalHits.first(where: { $0.id == hit.id }), currentHit == hit else { return }
        guard discoverSearchMode == .personalLocal,
              WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking),
              personalLocalHits.contains(currentHit) else { return }
        selectedPersonalLocalHit = currentHit
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        sourceMediaRequestGeneration &+= 1
        selectedPersonalLocalImageHitID = currentHit.id
        selectedPersonalLocalImageIdentity = nil
        mediaImageCache.select(nil)
        selectedCandidate = nil
        selectedVideoHit = nil
        clearPlayer()
        previewStatus = "Original playback not requested."
        if let acceptance = personalLocalAcceptance,
           livePersonalLocalMediaAcceptance == acceptance,
           mediaPresentationStartupConfiguration != nil {
            let sampleID = personalLocalMediaSamples[currentHit.id]?.first(where: { $0.profile == "SELECTED" })?.sampleID
            personalLocalMediaStatus = "Loading selected visual for the acknowledged result…"
            let settings = startupSettings
            let contextID = startupContextID
            Task { await requestSelectedMedia(for: currentHit, acceptance: acceptance, sampleID: sampleID,
                                               generation: generation, settings: settings, contextID: contextID) }
        } else {
            personalLocalMediaStatus = "Historical result selected; live visual access requires its current acknowledged snapshot."
        }
    }

    func selectPersonalLocalSample(_ index: Int, for hit: PersonalLocalSearchHit) {
        guard selectedPersonalLocalHit == hit,
              let samples = personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
              samples.indices.contains(index), let acceptance = personalLocalAcceptance,
              livePersonalLocalMediaAcceptance == acceptance else { return }
        guard samples[index].mediaState == .ready else {
            personalLocalMediaStatus = "Selected visual sample is unavailable; previous admitted image remains selected."
            return
        }
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        mediaImageCache.select(nil)
        let settings = startupSettings
        let contextID = startupContextID
        personalLocalMediaStatus = "Loading selected sample at PTS \(samples[index].pts)…"
        Task { await requestSelectedMedia(for: hit, acceptance: acceptance, sampleID: samples[index].sampleID,
                                           generation: generation, settings: settings, contextID: contextID,
                                           requestedIndex: index) }
    }

    func mediaScope(for hit: PersonalLocalSearchHit, acceptance: PersonalLocalSearchAcceptance) throws -> MediaScope {
        let keyData = try JSONSerialization.data(withJSONObject: personalLocalWindowHitIdentity(hit, acceptance: acceptance), options: [.sortedKeys])
        return .window(try JSONDecoder().decode(HitKey.self, from: keyData))
    }

    func personalLocalWindowHitIdentity(_ hit: PersonalLocalSearchHit,
                                                acceptance: PersonalLocalSearchAcceptance) -> [String: Any] {
        [
            "query_id": acceptance.queryID, "query_sha256": acceptance.querySHA256,
            "snapshot_sha256": acceptance.snapshotSHA256, "compatibility_sha256": acceptance.compatibilitySHA256,
            "generation_id": hit.generation_id, "revision_id": hit.revision_id,
            "row_id": hit.row_id, "expected_ordinal": hit.expected_ordinal,
            "window_fingerprint": hit.window_fingerprint, "occurrence_id": hit.occurrence_id,
            "source_revision_id": hit.source_revision_id, "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index, "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive, "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        ]
    }

    func acknowledgePersonalLocalSnapshot(
        _ acceptance: PersonalLocalSearchAcceptance, settings: BridgeStartupSettings, contextID: UUID
    ) async -> SnapshotAcknowledgement {
        guard acceptance.requestID?.isEmpty == false else { return .rejected }
        let snapshot = BridgeMediaAcceptSnapshot(
            query_id: acceptance.queryID, query_sha256: acceptance.querySHA256,
            snapshot_sha256: acceptance.snapshotSHA256, compatibility_sha256: acceptance.compatibilitySHA256,
            accepted_hit_count: acceptance.hitCount
        )
        return await acknowledgeSnapshot(snapshot, settings: settings, contextID: contextID,
                                         expectedCount: acceptance.hitCount)
    }

    func manageLibrary(_ operation: BridgeOperation, _ arguments: [String: Any]) async throws -> ManagedLibraryReply {
        let settings = startupSettings
        guard settings.developmentRuntimeOverride || discoveryWorkspace != nil || !settings.workspaceRoot.isEmpty,
              operation.rawValue.hasPrefix("library_") else {
            throw BridgeError.unsupportedOperation
        }
        ensureBridgeAccessLease()
        let bridge = self.bridge
        let box = BridgeRequestArgumentsBox(arguments)
        let exchange = try await Task.detached {
            try await bridge.performOnIOWorker {
                try bridge.runCorrelated(settings: settings, operation: operation.rawValue, arguments: box.arguments)
            }
        }.value
        guard settings == startupSettings else { throw BridgeError.staleOperation }
        return try decodeManagedLibraryReply(exchange.data, requestID: exchange.requestID)
    }

    func fetchPersonalPreviewImage(libraryID: String, generationID: String,
                                   hit: ManagedLibraryReply.Hit, profile: String = "CARD") async -> PersonalPreviewImageResult {
        guard !Task.isCancelled, !libraryID.isEmpty, !generationID.isEmpty else { return .unavailable }
        let settings = startupSettings
        let contextID = startupContextID
        let selectionID = "personal:\(libraryID):\(generationID):\(hit.occurrence_id):\(hit.window_fingerprint)"
        let scope: [String: Any] = [
            "kind": "RETAINED_WINDOW",
            "selection_id": selectionID,
        ]
        do {
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scope, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard !Task.isCancelled, contextID == startupContextID, settings == startupSettings else { return .unavailable }
            guard manifest.status == "OK" else { return .failed("MANIFEST_\(manifest.status)") }
            guard let manifestResult = manifest.result, manifestResult.status == "OK" else {
                return .failed("MANIFEST_INVALID")
            }
            guard let sample = manifestResult.samples.first(where: { $0.profile == profile }) else {
                return .unavailable
            }
            guard sample.mediaState == .ready, let derivativeID = sample.derivativeID else {
                return .unavailable
            }
            let imageResponse = try await mediaExchange("media_image", arguments: [
                "scope": scope, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard !Task.isCancelled, contextID == startupContextID, settings == startupSettings else { return .unavailable }
            guard imageResponse.status == "OK" else { return .failed("IMAGE_\(imageResponse.status)") }
            guard let imageResult = imageResponse.result, imageResult.status == "OK",
                  imageResult.scope == .retainedWindow(selectionID),
                  imageResult.manifest_commitment_sha256 == manifestResult.manifest_commitment_sha256,
                  imageResult.sample.sampleID == sample.sampleID,
                  imageResult.sample.derivativeID == sample.derivativeID,
                  imageResult.sample.mediaState == .ready else {
                return .failed("IMAGE_IDENTITY_MISMATCH")
            }
            guard let data = Data(base64Encoded: imageResult.image_bytes_base64),
                  data.count <= 40_960,
                  let image = NSImage(data: data) else {
                return .failed("IMAGE_DECODE_FAILED")
            }
            let cost = PersonalPreviewCache.decodedCost(image)
            guard cost > 0, cost <= PersonalPreviewCache.maximumIncomingBytes else {
                return .failed("IMAGE_DECODE_LIMIT")
            }
            return .available(image)
        } catch let error as BridgeError {
            switch error {
            case .operationFailure(let code), .transportFailure(let code): return .failed(code)
            case .transportUncertain(let detail): return .failed("TRANSPORT_UNCERTAIN: \(detail)")
            default: return .failed("PREVIEW_REQUEST_FAILED")
            }
        } catch {
            return .failed("PREVIEW_REQUEST_FAILED")
        }
    }
}
