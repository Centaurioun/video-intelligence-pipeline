import Foundation
import AVKit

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
        let token = beginPlaybackRequest(for: owner)
        ensureBridgeAccessLease()
        previewStatus = "Checking original source playback authorization…"
        let settings = token.startupSettings
        Task {
            defer { finishPlaybackRequest(token) }
            do {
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
                guard isCurrentPlaybackRequest(token), selectedVideoHit == hit else { return }
                guard let locator = playback.source_locator else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                var pendingLease = acquirePlaybackLease(for: assetURL)
                defer { pendingLease?.release() }
                let target = try await mappedTarget(presentationTime, url: assetURL)
                guard isCurrentPlaybackRequest(token), selectedVideoHit == hit else { return }
                let playbackLease = pendingLease
                pendingLease = nil
                await seekVideoHit(hit, player: makePlaybackPlayer(assetURL), target: target,
                                   lease: playbackLease, token: token)
            } catch {
                guard isCurrentPlaybackRequest(token), selectedVideoHit == hit else { return }
                setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
            }
        }
    }

    private func seekVideoHit(_ hit: BridgeVideoHit, player: AVPlayer, target: CMTime,
                              lease playbackLease: SecurityScopedAccessLease?,
                              token: PlaybackRequestToken) async {
        let owner = token.owner
        bindPlayer(player, to: owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: hit.start_pts,
            timebaseNumerator: hit.timebase_num,
            timebaseDenominator: hit.timebase_den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        // A newer request can reuse the same player. A late seek must not retire it.
        guard activePlaybackRequest?.id == token.id else { return }
        let isCurrent = isCurrentPlaybackRequest(token)
            && selectedVideoHit == hit
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            playback: (player, isCurrent),
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: hit.start_pts,
                timebaseNumerator: hit.timebase_num,
                timebaseDenominator: hit.timebase_den
            ),
            publishStatus: { self.previewStatus = $0 }
        )
    }
}
