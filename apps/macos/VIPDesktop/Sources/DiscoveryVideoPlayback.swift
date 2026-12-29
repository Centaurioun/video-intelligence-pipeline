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
        let playbackID = UUID()
        activeVideoPlaybackID = playbackID
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        previewStatus = "Checking original source playback authorization…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            defer { finishVideoPlayback(playbackID) }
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
                guard isVideoPlaybackCurrent(
                    playbackID, hit: hit, settings: settings, requestContextID: requestContextID
                ) else {
                    return
                }
                guard let locator = playback.source_locator else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: assetURL)
                let target: CMTime
                do {
                    target = try await mappedTarget(presentationTime, url: assetURL)
                } catch {
                    playbackLease?.release()
                    throw error
                }
                guard isVideoPlaybackCurrent(
                    playbackID, hit: hit, settings: settings, requestContextID: requestContextID
                ) else {
                    playbackLease?.release()
                    return
                }
                await seekVideoHit(hit, player: makePlaybackPlayer(assetURL), target: target,
                                   lease: playbackLease, settings: settings,
                                   requestContextID: requestContextID, playbackID: playbackID)
            } catch {
                guard isVideoPlaybackCurrent(
                    playbackID, hit: hit, settings: settings, requestContextID: requestContextID
                ) else { return }
                setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
            }
        }
    }

    private func isVideoPlaybackCurrent(
        _ playbackID: UUID, hit: BridgeVideoHit, settings: BridgeStartupSettings, requestContextID: UUID
    ) -> Bool {
        activeVideoPlaybackID == playbackID
            && startupContextID == requestContextID
            && startupSettings == settings
            && selectedVideoHit == hit
    }

    private func finishVideoPlayback(_ playbackID: UUID) {
        if activeVideoPlaybackID == playbackID {
            activeVideoPlaybackID = nil
            isWorking = false
        }
    }

    private func seekVideoHit(_ hit: BridgeVideoHit, player: AVPlayer, target: CMTime,
                              lease playbackLease: SecurityScopedAccessLease?, settings: BridgeStartupSettings,
                              requestContextID: UUID, playbackID: UUID) async {
        let owner = PlaybackPresentationOwner.candidate("video-hit:\(hit.id)")
        bindPlayer(player, to: owner, accessLease: playbackLease)
        previewStatus = SourceTimingFormatting.seekInProgress(
            pts: hit.start_pts,
            timebaseNumerator: hit.timebase_num,
            timebaseDenominator: hit.timebase_den
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = isVideoPlaybackCurrent(
            playbackID, hit: hit, settings: settings, requestContextID: requestContextID
        )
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
