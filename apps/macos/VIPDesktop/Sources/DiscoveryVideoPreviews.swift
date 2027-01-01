import Foundation
import AppKit
import AVKit

extension DiscoveryModel {
    enum SnapshotAcknowledgement {
        case accepted, rejected, uncertain
    }

    func acknowledgeActualPilotSnapshot(_ snapshot: BridgeMediaAcceptSnapshot,
                                                settings: BridgeStartupSettings,
                                                contextID: UUID) async -> Bool {
        await acknowledgeSnapshot(snapshot, settings: settings, contextID: contextID) == .accepted
    }

    func acknowledgeSnapshot(
        _ snapshot: BridgeMediaAcceptSnapshot, settings: BridgeStartupSettings, contextID: UUID,
        expectedCount: Int? = nil
    ) async -> SnapshotAcknowledgement {
        guard contextID == startupContextID, settings == startupSettings else { return .rejected }
        do {
            let envelope = try await mediaExchange("media_accept_snapshot", arguments: [
                "query_id": snapshot.query_id,
                "query_sha256": snapshot.query_sha256,
                "snapshot_sha256": snapshot.snapshot_sha256,
                "compatibility_sha256": snapshot.compatibility_sha256,
            ], settings: settings, as: MediaAckPayload.self)
            // Only a correlated refusal with no acceptance fields proves the old slot survived.
            if ["ERROR", "UNAVAILABLE"].contains(envelope.status),
               envelope.result?.query_id == nil, envelope.result?.accepted_hit_count == nil {
                return .rejected
            }
            guard envelope.status == "OK",
                  envelope.result?.status == "OK",
                  envelope.result?.query_id == snapshot.query_id,
                  let acceptedCount = envelope.result?.accepted_hit_count,
                  acceptedCount >= 0, expectedCount == nil || expectedCount == acceptedCount,
                  contextID == startupContextID,
                  settings == startupSettings else { return .uncertain }
            return .accepted
        } catch {
            return .uncertain
        }
    }

    func videoHitPreviewKey(for hit: BridgeVideoHit) -> String? {
        guard hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id, !occurrenceID.isEmpty,
              let sourceRevisionID = hit.source_revision_id, !sourceRevisionID.isEmpty else {
            return nil
        }
        return "\(occurrenceID)|\(sourceRevisionID)"
    }

    func videoHitPreviewImage(for hit: BridgeVideoHit) -> NSImage? {
        guard let key = videoHitPreviewKey(for: hit) else { return nil }
        return videoHitPreviews[key]
    }

    func videoHitPreviewStatus(for hit: BridgeVideoHit) -> String {
        guard let key = videoHitPreviewKey(for: hit) else {
            return "VIDEO_WINDOW preview unavailable"
        }
        return videoHitPreviewStatuses[key] ?? "VIDEO_WINDOW preview unavailable"
    }

    @discardableResult
    func applyVideoHitPreviewResponse(
        data: Data,
        for hit: BridgeVideoHit,
        requestedKind: String
    ) -> Bool {
        guard let key = videoHitPreviewKey(for: hit) else { return false }
        do {
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            let result = envelope.result
            let metadata = LibraryPreviewMetadata.accepted(
                envelopeStatus: envelope.status,
                resultStatus: result?.status,
                availability: result?.availability,
                requestedKind: requestedKind,
                responseKind: result?.preview_kind,
                streamIndex: result?.stream_index,
                layout: result?.layout,
                frameCount: result?.frame_count,
                offsets: result?.requested_sample_offsets_seconds,
                timingBasis: result?.timing_basis
            )
            let revisionMatches = result?.source_revision_id == nil || result?.source_revision_id == hit.source_revision_id
            if let metadata,
               metadata.streamIndex == hit.stream_index,
               revisionMatches,
               let decodedImage = CachedPreviewByteAdmission.decodedImage(result?.preview_bytes_base64) {
                videoHitPreviews[key] = decodedImage
                videoHitPreviewStatuses[key] = "Cached \(requestedKind == "FILMSTRIP" ? "filmstrip" : "contact sheet") · six requested offsets · not native PTS."
                return true
            }
        } catch {}
        videoHitPreviews[key] = nil
        videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
        return false
    }

    func loadVideoHitPreview(for hit: BridgeVideoHit, kind: String = "CONTACT_SHEET", userInitiated: Bool = true) {
        guard let key = videoHitPreviewKey(for: hit),
              let occurrenceID = hit.occurrence_id,
              !manifestPath.isEmpty, !indexRoot.isEmpty else {
            markPreviewUnavailable(hit)
            return
        }
        guard canStartPreview(userInitiated: userInitiated) else { return }
        let generation = videoHitPreviewGeneration
        let settings = startupSettings
        let contextID = startupContextID
        setPreviewBusy(true, userInitiated: userInitiated)
        videoHitPreviewStatuses[key] = "Loading cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet")…"
        Task {
            defer { setPreviewBusy(false, userInitiated: userInitiated) }
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID,
                            "preview_kind": kind,
                        ])
                    }
                }.value
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                _ = applyVideoHitPreviewResponse(data: data, for: hit, requestedKind: kind)
            } catch {
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                videoHitPreviews[key] = nil
                videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
            }
        }
    }

    func loadVisibleVideoHitPreviews(
        for hits: [BridgeVideoHit],
        generation: UInt64,
        settings: BridgeStartupSettings,
        contextID: UUID
    ) async {
        guard !settings.manifestPath.isEmpty, !settings.indexRoot.isEmpty else { return }
        var seenKeys = Set<String>()
        for hit in hits {
            guard generation == videoHitPreviewGeneration,
                  contextID == startupContextID,
                  settings == startupSettings else { return }
            guard let key = videoHitPreviewKey(for: hit),
                  let occurrenceID = hit.occurrence_id,
                  seenKeys.insert(key).inserted else { continue }
            do {
                let data = try await Task.detached(priority: .utility) { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID,
                            "preview_kind": "CONTACT_SHEET",
                        ])
                    }
                }.value
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                _ = applyVideoHitPreviewResponse(data: data, for: hit, requestedKind: "CONTACT_SHEET")
            } catch {
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                videoHitPreviews[key] = nil
                videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
            }
        }
    }

    func selectVideoHit(_ hit: BridgeVideoHit) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectedVideoHit = hit
        clearPlayer()
        previewStatus = "Preview not requested."
        if videoHitPreviewImage(for: hit) == nil && hit.canRequestOriginalPlayback {
            loadVideoHitPreview(for: hit, kind: "CONTACT_SHEET", userInitiated: false)
        }
    }

    func mappedTarget(_ time: CMTime, url: URL, requirePlayable: Bool = false) async throws -> CMTime {
        let mapper = SourcePlaybackMapper(loadSegments: loadPlaybackTrackSegments)
        return try await mapper.target(time, url: url, requirePlayable: requirePlayable)
    }

    private func markPreviewUnavailable(_ hit: BridgeVideoHit) {
        if let key = videoHitPreviewKey(for: hit) {
            videoHitPreviews[key] = nil
            videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
        }
    }

    private func canStartPreview(userInitiated: Bool) -> Bool {
        !userInitiated || !isWorking
    }

    private func setPreviewBusy(_ busy: Bool, userInitiated: Bool) {
        if userInitiated { isWorking = busy }
    }
}
