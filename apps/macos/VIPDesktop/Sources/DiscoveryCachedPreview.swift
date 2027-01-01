import Foundation
import AVKit

extension DiscoveryModel {
    func loadCachedPreview(kind: String) {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        let occurrenceID = candidate.occurrence_id
        guard ref != nil || canPreviewByIdentity(candidate) else {
            return
        }
        isWorking = true
        cachedPreviewStatus = "Loading the cached \(kind.lowercased().replacingOccurrences(of: "_", with: " "))…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        if let ref {
                            return try bridge.run(settings: settings, operation: "cached_preview", arguments: [
                                "candidate_ref": ref, "preview_kind": kind,
                            ])
                        }
                        return try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID ?? "", "preview_kind": kind,
                        ])
                    }
                }.value
                guard startupContextID == requestContextID,
                      selectedCandidate?.id == candidate.id else {
                    isWorking = false
                    return
                }
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let image = CachedPreviewByteAdmission.decodedImage(response.result?.preview_bytes_base64),
                   response.result?.availability == "AVAILABLE",
                   response.result?.preview_kind == kind,
                   response.result?.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" {
                    cachedPreviewImage = image
                    let offsets = response.result?.requested_sample_offsets_seconds ?? []
                    cachedPreviewStatus = "Cached \(kind.lowercased().replacingOccurrences(of: "_", with: " ")) · requested offsets: \(offsets.map { String($0) }.joined(separator: ", ")) s · not native PTS."
                } else {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            } catch {
                if startupContextID == requestContextID, selectedCandidate?.id == candidate.id {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            }
            isWorking = false
        }
    }

    private func canPreviewByIdentity(_ candidate: BridgeCandidate) -> Bool {
        candidate.hasVerifiedSourceIdentity && candidate.occurrence_id != nil && !manifestPath.isEmpty && !indexRoot.isEmpty
    }
}

extension BridgeEnvelope {
    func admitsCachedPreview(kind: String, stream: Int?) -> Bool {
        guard let stream, stream >= 0, let result, protocol_version == 1,
              status == "OK", error_code == nil, result.status == "OK",
              result.availability == "AVAILABLE", result.stream_index == stream,
              result.preview_kind == kind, result.frame_count == 6,
              result.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
              let offsets = result.requested_sample_offsets_seconds, offsets.count == 6,
              offsets.allSatisfy({ $0.isFinite && $0 >= 0 }) else { return false }
        return (kind == "CONTACT_SHEET" && result.layout == "3x2")
            || (kind == "FILMSTRIP" && result.layout == "6x1")
    }
}

extension DiscoveryModel {
    func galleryPreview(for item: BridgeCandidate, context: UUID) async -> NSImage? {
        guard let ref = item.candidate_ref, !ref.isEmpty, context == startupContextID,
              candidates.contains(where: { $0.candidate_ref == ref }) else { return nil }
        let settings = startupSettings
        // Let transient cards leave the viewport before queueing a cache read.
        do {
            try await Task.sleep(for: .milliseconds(120))
            guard context == startupContextID, settings == startupSettings else { return nil }
            let data = try await bridge.performOnIOWorker { @Sendable [bridge] in
                // A card may only read the active child. Never launch or reconfigure one.
                try bridge.cachedPreview(candidateRef: ref, kind: "CONTACT_SHEET")
            }
            guard !Task.isCancelled, context == startupContextID, settings == startupSettings,
                  candidates.contains(where: { $0.candidate_ref == ref }),
                  data.count <= 65536 else { return nil }
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            guard envelope.admitsCachedPreview(kind: "CONTACT_SHEET", stream: item.selected_stream_index)
            else { return nil }
            return CachedPreviewByteAdmission.decodedImage(envelope.result?.preview_bytes_base64)
        } catch {
            return nil
        }
    }
}
