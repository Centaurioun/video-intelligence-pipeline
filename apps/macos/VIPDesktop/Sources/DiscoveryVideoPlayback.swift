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
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        previewStatus = "Checking original source playback authorization…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            defer { isWorking = false }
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
                guard startupContextID == requestContextID,
                      startupSettings == settings,
                      selectedVideoHit == hit,
                      let locator = playback.source_locator else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: assetURL)
                let target = try await mappedTarget(presentationTime, url: assetURL)
                guard startupContextID == requestContextID,
                      startupSettings == settings,
                      selectedVideoHit == hit else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                await seekVideoHit(hit, player: makePlaybackPlayer(assetURL), target: target,
                                   lease: playbackLease, settings: settings, requestContextID: requestContextID)
            } catch {
                guard startupContextID == requestContextID,
                      selectedVideoHit == hit else { return }
                setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
            }
        }
    }

    private func seekVideoHit(_ hit: BridgeVideoHit, player: AVPlayer, target: CMTime,
                              lease playbackLease: SecurityScopedAccessLease?, settings: BridgeStartupSettings,
                              requestContextID: UUID) async {
        let owner = PlaybackPresentationOwner.candidate("video-hit:\(hit.id)")
        bindPlayer(player, to: owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: hit.start_pts,
            timebaseNumerator: hit.timebase_num,
            timebaseDenominator: hit.timebase_den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = startupContextID == requestContextID
            && startupSettings == settings
            && selectedVideoHit == hit
            && playerPresentationOwner == owner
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
