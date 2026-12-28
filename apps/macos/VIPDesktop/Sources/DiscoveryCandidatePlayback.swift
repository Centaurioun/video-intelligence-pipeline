import Foundation
import AVKit

extension DiscoveryModel {
    private func resolvePreviewLocator(
        for candidate: BridgeCandidate, ref: String?, owner: PlaybackPresentationOwner,
        settings: BridgeStartupSettings, requestContextID: UUID
    ) async throws -> String? {
        if let ref {
            return try await resolveCandidateReference(ref, candidate: candidate, owner: owner,
                                                       settings: settings, requestContextID: requestContextID)
        } else if let occurrenceID = candidate.occurrence_id,
                  let sourceRevisionID = candidate.source_revision_id,
                  candidate.hasVerifiedSourceIdentity {
            let exchange = try await Task.detached(priority: .userInitiated) { [bridge] in
                return try await bridge.performOnIOWorker {
                    try bridge.sourceIdentityPlayback(
                        occurrenceID: occurrenceID,
                        sourceRevisionID: sourceRevisionID,
                        settings: settings
                    )
                }
            }.value
            let playback = try decodePersonalLocalPlaybackResponse(
                from: exchange.data,
                expectedRequestID: exchange.requestID,
                occurrenceID: occurrenceID,
                sourceRevisionID: sourceRevisionID
            )
            guard startupContextID == requestContextID,
                  selectedCandidate?.id == candidate.id,
                  let resolvedLocator = playback.source_locator else {
                setPlaybackFailure("Original source playback unavailable.", for: owner)
                return nil
            }
            return resolvedLocator
        } else {
            setPlaybackFailure("Original source playback unavailable.", for: owner)
            return nil
        }
    }

    private func resolveCandidateReference(
        _ ref: String, candidate: BridgeCandidate, owner: PlaybackPresentationOwner,
        settings: BridgeStartupSettings, requestContextID: UUID
    ) async throws -> String? {
        let data = try await Task.detached(priority: .userInitiated) { [bridge] in
            return try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "source_playback", arguments: ["candidate_ref": ref])
            }
        }.value
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard startupContextID == requestContextID,
              selectedCandidate?.id == candidate.id,
              selectedCandidate?.candidate_ref == ref else {
            return nil
        }
        guard let resolvedLocator = response.result?.source_locator,
              response.result?.availability == "AVAILABLE",
              response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
              response.result?.playback_identity_continuity == "NOT_ESTABLISHED" else {
            setPlaybackFailure(response.result?.error_code ?? "Original source playback unavailable.", for: owner)
            return nil
        }
        return resolvedLocator
    }

    private func previewTarget(
        _ presentationTime: CMTime, url: URL, owner: PlaybackPresentationOwner
    ) async throws -> CMTime? {
        do {
            return try await mappedTarget(presentationTime, url: url, requirePlayable: true)
        } catch SourcePlaybackMapper.Failure.unsupported {
            setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
            return nil
        } catch SourcePlaybackMapper.Failure.unmapped {
            setPlaybackFailure("Original source timing unavailable for verified seek.", for: owner)
            return nil
        }
    }

    func playPreview() {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        let hasVerifiedIdentity = candidate.hasVerifiedSourceIdentity
        guard ref != nil || hasVerifiedIdentity else { return }
        let owner = PlaybackPresentationOwner.candidate(candidate.playbackOwnerID)
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            defer { isWorking = false }
            do {
                guard let locator = try await resolvePreviewLocator(
                    for: candidate, ref: ref, owner: owner, settings: settings, requestContextID: requestContextID
                ) else { return }
                try await playResolvedPreview(URL(fileURLWithPath: locator), candidate: candidate,
                                              settings: settings, requestContextID: requestContextID)
            } catch {
                if startupContextID == requestContextID, selectedCandidate?.id == candidate.id {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                }
            }
        }
    }

    private func playResolvedPreview(
        _ url: URL, candidate: BridgeCandidate, settings: BridgeStartupSettings, requestContextID: UUID
    ) async throws {
        let owner = PlaybackPresentationOwner.candidate(candidate.playbackOwnerID)
        let playbackLease = acquirePlaybackLease(for: url)
        guard candidate.hasVerifiedNativeSeekTiming,
           let pts = candidate.source_sample_pts,
           let num = candidate.source_timebase_num,
           let den = candidate.source_timebase_den,
           let presentationTime = sourcePTSAsCMTime(pts: pts, timebaseNumerator: num, timebaseDenominator: den) else {
            let asset = AVURLAsset(url: url)
            guard try await asset.load(.isPlayable) else {
                setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
                return
            }
            guard startupContextID == requestContextID,
                  selectedCandidate?.id == candidate.id else {
                return
            }
            bindPlayer(makePlaybackPlayer(url), to: owner, accessLease: playbackLease)
            previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
            return
        }
        guard let target = try await previewTarget(presentationTime, url: url, owner: owner) else { return }
        guard startupContextID == requestContextID,
              selectedCandidate?.id == candidate.id else {
            setPlaybackFailure("Original source playback unavailable.", for: owner)
            return
        }
        let player = makePlaybackPlayer(url)
        bindPlayer(player, to: owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: pts, timebaseNumerator: num, timebaseDenominator: den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = startupContextID == requestContextID
            && startupSettings == settings
            && selectedCandidate?.id == candidate.id
            && playerPresentationOwner == owner
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            playback: (player, isCurrent),
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: pts, timebaseNumerator: num, timebaseDenominator: den
            ),
            publishStatus: { self.previewStatus = $0 }
        )
    }
}
