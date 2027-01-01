import Foundation
import AVKit

extension DiscoveryModel {
    private func resolvePreviewLocator(
        for candidate: BridgeCandidate, ref: String?, token: PlaybackRequestToken
    ) async throws -> String? {
        if let ref {
            return try await resolveCandidateReference(ref, candidate: candidate, token: token)
        }
        return try await resolveVerifiedSourceIdentityLocator(for: candidate, token: token)
    }

    private func resolveVerifiedSourceIdentityLocator(
        for candidate: BridgeCandidate, token: PlaybackRequestToken
    ) async throws -> String? {
        guard let occurrenceID = candidate.occurrence_id,
              let sourceRevisionID = candidate.source_revision_id,
              candidate.hasVerifiedSourceIdentity else {
            failPreviewIfCurrent(candidate: candidate, token: token)
            return nil
        }
        let settings = token.startupSettings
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
        guard isCurrentCandidateRequest(token, candidate: candidate) else {
            return nil
        }
        guard let resolvedLocator = playback.source_locator else {
            setPlaybackFailure("Original source playback unavailable.", for: token.owner)
            return nil
        }
        return resolvedLocator
    }

    private func isCurrentCandidateRequest(
        _ token: PlaybackRequestToken, candidate: BridgeCandidate
    ) -> Bool {
        isCurrentPlaybackRequest(token)
            && selectedCandidate?.id == candidate.id
            && selectedCandidate?.candidate_ref == candidate.candidate_ref
            && selectedCandidate?.occurrence_id == candidate.occurrence_id
            && selectedCandidate?.occurrence_identity_state == candidate.occurrence_identity_state
            && selectedCandidate?.source_revision_id == candidate.source_revision_id
            && selectedCandidate?.source_sample_pts == candidate.source_sample_pts
            && selectedCandidate?.source_timebase_num == candidate.source_timebase_num
            && selectedCandidate?.source_timebase_den == candidate.source_timebase_den
            && selectedCandidate?.selected_stream_index == candidate.selected_stream_index
            && selectedCandidate?.stream_attribution_state == candidate.stream_attribution_state
    }

    private func failPreviewIfCurrent(candidate: BridgeCandidate, token: PlaybackRequestToken) {
        guard isCurrentCandidateRequest(token, candidate: candidate) else { return }
        setPlaybackFailure("Original source playback unavailable.", for: token.owner)
    }

    private func resolveCandidateReference(
        _ ref: String, candidate: BridgeCandidate, token: PlaybackRequestToken
    ) async throws -> String? {
        let settings = token.startupSettings
        let data = try await Task.detached(priority: .userInitiated) { [bridge] in
            return try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "source_playback", arguments: ["candidate_ref": ref])
            }
        }.value
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard isCurrentCandidateRequest(token, candidate: candidate) else {
            return nil
        }
        guard let resolvedLocator = response.result?.source_locator,
              response.result?.availability == "AVAILABLE",
              response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
              response.result?.playback_identity_continuity == "NOT_ESTABLISHED" else {
            setPlaybackFailure(response.result?.error_code ?? "Original source playback unavailable.", for: token.owner)
            return nil
        }
        return resolvedLocator
    }

    private func previewTarget(
        _ presentationTime: CMTime, url: URL, candidate: BridgeCandidate, token: PlaybackRequestToken
    ) async throws -> CMTime? {
        do {
            return try await mappedTarget(presentationTime, url: url, requirePlayable: true)
        } catch SourcePlaybackMapper.Failure.unsupported {
            guard isCurrentCandidateRequest(token, candidate: candidate) else { return nil }
            setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: token.owner)
            return nil
        } catch SourcePlaybackMapper.Failure.unmapped {
            guard isCurrentCandidateRequest(token, candidate: candidate) else { return nil }
            setPlaybackFailure("Original source timing unavailable for verified seek.", for: token.owner)
            return nil
        }
    }

    func playPreview() {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        let hasVerifiedIdentity = candidate.hasVerifiedSourceIdentity
        guard ref != nil || hasVerifiedIdentity else { return }
        let owner = PlaybackPresentationOwner.candidate(candidate.playbackOwnerID)
        let token = beginPlaybackRequest(for: owner)
        ensureBridgeAccessLease()
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        Task {
            defer { finishPlaybackRequest(token) }
            do {
                guard let locator = try await resolvePreviewLocator(
                    for: candidate, ref: ref, token: token
                ) else { return }
                try await playResolvedPreview(URL(fileURLWithPath: locator), candidate: candidate, token: token)
            } catch {
                guard isCurrentCandidateRequest(token, candidate: candidate) else { return }
                setPlaybackFailure("Original source playback unavailable.", for: owner)
            }
        }
    }

    private func playResolvedPreview(
        _ url: URL, candidate: BridgeCandidate, token: PlaybackRequestToken
    ) async throws {
        let owner = token.owner
        var pendingLease = acquirePlaybackLease(for: url)
        defer { pendingLease?.release() }
        guard candidate.hasVerifiedNativeSeekTiming,
           let pts = candidate.source_sample_pts,
           let num = candidate.source_timebase_num,
           let den = candidate.source_timebase_den,
           let presentationTime = sourcePTSAsCMTime(pts: pts, timebaseNumerator: num, timebaseDenominator: den) else {
            let asset = AVURLAsset(url: url)
            let playable = try await asset.load(.isPlayable)
            guard isCurrentCandidateRequest(token, candidate: candidate) else {
                return
            }
            guard playable else {
                setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
                return
            }
            let playbackLease = pendingLease
            pendingLease = nil
            bindPlayer(makePlaybackPlayer(url), to: owner, accessLease: playbackLease)
            previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
            return
        }
        guard let target = try await previewTarget(presentationTime, url: url, candidate: candidate, token: token) else { return }
        guard isCurrentCandidateRequest(token, candidate: candidate) else {
            return
        }
        let player = makePlaybackPlayer(url)
        let playbackLease = pendingLease
        pendingLease = nil
        bindPlayer(player, to: owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: pts, timebaseNumerator: num, timebaseDenominator: den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        // A newer request can reuse the same player. A late seek must not retire it.
        guard activePlaybackRequest?.id == token.id else { return }
        let isCurrent = isCurrentCandidateRequest(token, candidate: candidate)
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
