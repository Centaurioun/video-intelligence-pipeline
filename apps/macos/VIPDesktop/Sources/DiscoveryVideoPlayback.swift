import Foundation
import AVKit

private struct VideoPlaybackRequest {
    let hit: BridgeVideoHit
    let occurrenceID: String
    let sourceRevisionID: String
    let presentationTime: CMTime
    let owner: PlaybackPresentationOwner
    let settings: BridgeStartupSettings
    let requestContextID: UUID
    let playbackID: UUID
}

extension DiscoveryModel {
    func playVideoHitOriginalSource(_ hit: BridgeVideoHit) {
        guard selectedVideoHit == hit,
              hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id,
              let sourceRevisionID = hit.source_revision_id,
              !isWorking else {
            previewStatus = "Original playback is unavailable because this result is not binding eligible or source identity is unavailable."
            return
        }
        guard let presentationTime = sourcePTSAsCMTime(
            pts: hit.start_pts,
            timebaseNumerator: hit.timebase_num,
            timebaseDenominator: hit.timebase_den
        ) else {
            previewStatus = "Original source timing could not be converted to a valid playback clock."
            return
        }
        let owner = PlaybackPresentationOwner.candidate("video-hit:\(hit.id)")
        let playbackID = UUID()
        activeVideoPlaybackID = playbackID
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        previewStatus = "Checking original source playback authorization…"
        let request = VideoPlaybackRequest(
            hit: hit, occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID,
            presentationTime: presentationTime, owner: owner, settings: startupSettings,
            requestContextID: startupContextID, playbackID: playbackID
        )
        Task {
            defer { finishVideoPlayback(playbackID) }
            await runVideoPlayback(request)
        }
    }

    private func runVideoPlayback(_ request: VideoPlaybackRequest) async {
        do {
            try await resolveAndPlayVideoHit(request)
        } catch {
            guard isVideoPlaybackCurrent(request) else { return }
            setPlaybackFailure(
                "Original source playback unavailable: \(error.localizedDescription)",
                for: request.owner
            )
        }
    }

    private func fetchVideoPlaybackLocator(_ request: VideoPlaybackRequest) async throws -> String? {
        let occurrenceID = request.occurrenceID
        let sourceRevisionID = request.sourceRevisionID
        let settings = request.settings
        let exchange = try await Task.detached(priority: .userInitiated) { [bridge] in
            try await bridge.performOnIOWorker {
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
        guard isVideoPlaybackCurrent(request) else { return nil }
        guard let locator = playback.source_locator else {
            setPlaybackFailure("Original source playback unavailable.", for: request.owner)
            return nil
        }
        return locator
    }

    private func resolveAndPlayVideoHit(_ request: VideoPlaybackRequest) async throws {
        guard let locator = try await fetchVideoPlaybackLocator(request) else { return }
        let assetURL = URL(fileURLWithPath: locator)
        let playbackLease = acquirePlaybackLease(for: assetURL)
        let target: CMTime
        do {
            target = try await mappedTarget(request.presentationTime, url: assetURL)
        } catch {
            playbackLease?.release()
            throw error
        }
        guard isVideoPlaybackCurrent(request) else {
            playbackLease?.release()
            return
        }
        await seekVideoHit(
            player: makePlaybackPlayer(assetURL),
            target: target,
            lease: playbackLease,
            request: request
        )
    }

    private func isVideoPlaybackCurrent(_ request: VideoPlaybackRequest) -> Bool {
        activeVideoPlaybackID == request.playbackID
            && startupContextID == request.requestContextID
            && startupSettings == request.settings
            && selectedVideoHit == request.hit
    }

    private func finishVideoPlayback(_ playbackID: UUID) {
        if activeVideoPlaybackID == playbackID {
            activeVideoPlaybackID = nil
            isWorking = false
        }
    }

    private func seekVideoHit(
        player: AVPlayer, target: CMTime, lease playbackLease: SecurityScopedAccessLease?,
        request: VideoPlaybackRequest
    ) async {
        bindPlayer(player, to: request.owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: request.hit.start_pts,
            timebaseNumerator: request.hit.timebase_num,
            timebaseDenominator: request.hit.timebase_den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = isVideoPlaybackCurrent(request)
            && playerPresentationOwner == request.owner
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            playback: (player, isCurrent),
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: request.hit.start_pts,
                timebaseNumerator: request.hit.timebase_num,
                timebaseDenominator: request.hit.timebase_den
            ),
            publishStatus: { self.previewStatus = $0 }
        )
    }
}
