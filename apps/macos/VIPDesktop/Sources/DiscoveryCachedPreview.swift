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
