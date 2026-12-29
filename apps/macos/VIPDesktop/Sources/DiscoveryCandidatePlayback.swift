import Foundation
import AVKit

private struct CandidatePlaybackRequest {
    let candidate: BridgeCandidate
    let owner: PlaybackPresentationOwner
    let settings: BridgeStartupSettings
    let requestContextID: UUID
    let playbackID: UUID
}

private struct VerifiedPreviewTiming {
    let pts: Int
    let num: Int
    let den: Int
    let presentationTime: CMTime
}

extension DiscoveryModel {
    private func isCandidatePlaybackCurrent(_ request: CandidatePlaybackRequest) -> Bool {
        activeCandidatePlaybackID == request.playbackID
            && startupContextID == request.requestContextID
            && startupSettings == request.settings
            && selectedCandidate?.id == request.candidate.id
    }

    private func finishCandidatePlayback(_ playbackID: UUID) {
        if activeCandidatePlaybackID == playbackID {
            activeCandidatePlaybackID = nil
            isWorking = false
        }
    }

    private func fetchSourceIdentityPlayback(
        occurrenceID: String, sourceRevisionID: String, settings: BridgeStartupSettings
    ) async throws -> (requestID: String, data: Data) {
        try await Task.detached(priority: .userInitiated) { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.sourceIdentityPlayback(
                    occurrenceID: occurrenceID,
                    sourceRevisionID: sourceRevisionID,
                    settings: settings
                )
            }
        }.value
    }

    private func resolvePreviewLocator(
        ref: String?, request: CandidatePlaybackRequest
    ) async throws -> String? {
        if let ref {
            return try await resolveCandidateReference(ref, request: request)
        }
        if let occurrenceID = request.candidate.occurrence_id,
           let sourceRevisionID = request.candidate.source_revision_id,
           request.candidate.hasVerifiedSourceIdentity {
            return try await resolveVerifiedSourceIdentityLocator(
                occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID, request: request
            )
        }
        if isCandidatePlaybackCurrent(request) {
            setPlaybackFailure("Original source playback unavailable.", for: request.owner)
        }
        return nil
    }

    private func resolveVerifiedSourceIdentityLocator(
        occurrenceID: String, sourceRevisionID: String, request: CandidatePlaybackRequest
    ) async throws -> String? {
        let exchange = try await fetchSourceIdentityPlayback(
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID, settings: request.settings
        )
        let playback = try decodePersonalLocalPlaybackResponse(
            from: exchange.data,
            expectedRequestID: exchange.requestID,
            occurrenceID: occurrenceID,
            sourceRevisionID: sourceRevisionID
        )
        guard isCandidatePlaybackCurrent(request) else { return nil }
        guard let resolvedLocator = playback.source_locator else {
            setPlaybackFailure("Original source playback unavailable.", for: request.owner)
            return nil
        }
        return resolvedLocator
    }

    private func resolveCandidateReference(
        _ ref: String, request: CandidatePlaybackRequest
    ) async throws -> String? {
        let settings = request.settings
        let data = try await Task.detached(priority: .userInitiated) { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "source_playback", arguments: ["candidate_ref": ref])
            }
        }.value
        let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard isCandidatePlaybackCurrent(request), selectedCandidate?.candidate_ref == ref else {
            return nil
        }
        guard let resolvedLocator = response.result?.source_locator,
              response.result?.availability == "AVAILABLE",
              response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
              response.result?.playback_identity_continuity == "NOT_ESTABLISHED" else {
            setPlaybackFailure(
                response.result?.error_code ?? "Original source playback unavailable.",
                for: request.owner
            )
            return nil
        }
        return resolvedLocator
    }

    private func previewTarget(
        _ presentationTime: CMTime, url: URL, request: CandidatePlaybackRequest
    ) async throws -> CMTime? {
        do {
            return try await mappedTarget(presentationTime, url: url, requirePlayable: true)
        } catch SourcePlaybackMapper.Failure.unsupported {
            guard isCandidatePlaybackCurrent(request) else { return nil }
            setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: request.owner)
            return nil
        } catch SourcePlaybackMapper.Failure.unmapped {
            guard isCandidatePlaybackCurrent(request) else { return nil }
            setPlaybackFailure("Original source timing unavailable for verified seek.", for: request.owner)
            return nil
        }
    }

    func playPreview() {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        guard ref != nil || candidate.hasVerifiedSourceIdentity else { return }
        let owner = PlaybackPresentationOwner.candidate(candidate.playbackOwnerID)
        let playbackID = UUID()
        activeCandidatePlaybackID = playbackID
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        let request = CandidatePlaybackRequest(
            candidate: candidate, owner: owner, settings: startupSettings,
            requestContextID: startupContextID, playbackID: playbackID
        )
        Task {
            defer { finishCandidatePlayback(playbackID) }
            await runPreviewPlayback(ref: ref, request: request)
        }
    }

    private func runPreviewPlayback(ref: String?, request: CandidatePlaybackRequest) async {
        do {
            guard let locator = try await resolvePreviewLocator(ref: ref, request: request) else { return }
            try await playResolvedPreview(URL(fileURLWithPath: locator), request: request)
        } catch {
            if isCandidatePlaybackCurrent(request) {
                setPlaybackFailure("Original source playback unavailable.", for: request.owner)
            }
        }
    }

    private func verifiedPreviewTiming(for candidate: BridgeCandidate) -> VerifiedPreviewTiming? {
        guard candidate.hasVerifiedNativeSeekTiming,
              let pts = candidate.source_sample_pts,
              let num = candidate.source_timebase_num,
              let den = candidate.source_timebase_den,
              let presentationTime = sourcePTSAsCMTime(
                  pts: pts, timebaseNumerator: num, timebaseDenominator: den
              ) else {
            return nil
        }
        return VerifiedPreviewTiming(pts: pts, num: num, den: den, presentationTime: presentationTime)
    }

    private func playResolvedPreview(_ url: URL, request: CandidatePlaybackRequest) async throws {
        let playbackLease = acquirePlaybackLease(for: url)
        guard let timing = verifiedPreviewTiming(for: request.candidate) else {
            try await playInspectionOnlyPreview(url, lease: playbackLease, request: request)
            return
        }
        try await playTimedPreview(url, timing: timing, lease: playbackLease, request: request)
    }

    private func playInspectionOnlyPreview(
        _ url: URL, lease playbackLease: SecurityScopedAccessLease?, request: CandidatePlaybackRequest
    ) async throws {
        let isPlayable: Bool
        do {
            isPlayable = try await AVURLAsset(url: url).load(.isPlayable)
        } catch {
            playbackLease?.release()
            throw error
        }
        guard isCandidatePlaybackCurrent(request) else {
            playbackLease?.release()
            return
        }
        guard isPlayable else {
            playbackLease?.release()
            setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: request.owner)
            return
        }
        bindPlayer(makePlaybackPlayer(url), to: request.owner, accessLease: playbackLease)
        previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
    }

    private func playTimedPreview(
        _ url: URL, timing: VerifiedPreviewTiming, lease playbackLease: SecurityScopedAccessLease?,
        request: CandidatePlaybackRequest
    ) async throws {
        let target: CMTime?
        do {
            target = try await previewTarget(timing.presentationTime, url: url, request: request)
        } catch {
            playbackLease?.release()
            throw error
        }
        guard let target, isCandidatePlaybackCurrent(request) else {
            playbackLease?.release()
            return
        }
        await bindAndSeekPreview(url, timing: timing, target: target, lease: playbackLease, request: request)
    }

    private func bindAndSeekPreview(
        _ url: URL, timing: VerifiedPreviewTiming, target: CMTime,
        lease playbackLease: SecurityScopedAccessLease?, request: CandidatePlaybackRequest
    ) async {
        let player = makePlaybackPlayer(url)
        bindPlayer(player, to: request.owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: timing.pts, timebaseNumerator: timing.num, timebaseDenominator: timing.den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = isCandidatePlaybackCurrent(request)
            && playerPresentationOwner == request.owner
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            playback: (player, isCurrent),
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: timing.pts, timebaseNumerator: timing.num, timebaseDenominator: timing.den
            ),
            publishStatus: { self.previewStatus = $0 }
        )
    }
}
