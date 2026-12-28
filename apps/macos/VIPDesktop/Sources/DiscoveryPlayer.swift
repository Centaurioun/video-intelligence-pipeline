import Foundation
import AVKit

extension DiscoveryModel {
    enum PlaybackSeekOutcome {
        case completed
        case failed(itemFailed: Bool)
        case cancelled
    }

    private func cancelActivePlaybackSeek() {
        activePlaybackSeekTask?.cancel()
        activePlaybackSeekTask = nil
    }

    func performSeekWhenReady(player: AVPlayer, to target: CMTime) async -> PlaybackSeekOutcome {
        cancelActivePlaybackSeek()
        let seekTask = Task { @MainActor in
            await self.seekPlaybackPlayer(player, target)
        }
        activePlaybackSeekTask = seekTask
        let completed = await withTaskCancellationHandler {
            await seekTask.value
        } onCancel: {
            seekTask.cancel()
        }
        if activePlaybackSeekTask == seekTask {
            activePlaybackSeekTask = nil
        }
        if Task.isCancelled || seekTask.isCancelled {
            return .cancelled
        }
        if !completed || player.currentItem?.status == .failed {
            return .failed(itemFailed: player.currentItem?.status == .failed)
        }
        return .completed
    }

    private static func seekFailureDiagnostic(itemFailed: Bool) -> String {
        itemFailed
            ? "Playback authorized · media item failed to load before seek."
            : "Playback authorized · source seek failed."
    }

    private func retirePlayer(_ retired: AVPlayer) {
        retired.pause()
        if player === retired { clearPlayer() }
    }

    func finalizePlaybackSeek(
        _ outcome: PlaybackSeekOutcome,
        playback: (player: AVPlayer, isCurrent: Bool),
        completedStatus: String,
        publishStatus: (String) -> Void
    ) {
        let (player, isCurrent) = playback
        guard isCurrent else {
            retirePlayer(player)
            return
        }
        switch outcome {
        case .completed:
            publishStatus(completedStatus)
        case .cancelled:
            retirePlayer(player)
        case .failed(let itemFailed):
            retirePlayer(player)
            publishStatus(Self.seekFailureDiagnostic(itemFailed: itemFailed))
        }
    }

    func clearPlayer() {
        cancelActivePlaybackSeek()
        player?.pause()
        player = nil
        playerPresentationOwner = nil
        leaseHolder.replacePlaybackLease(nil)
    }

    func bindPlayer(
        _ player: AVPlayer,
        to owner: PlaybackPresentationOwner,
        accessLease: SecurityScopedAccessLease? = nil
    ) {
        cancelActivePlaybackSeek()
        self.player?.pause()
        self.player = player
        playerPresentationOwner = owner
        leaseHolder.replacePlaybackLease(accessLease)
    }

    func preparePlayback(for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
    }

    func setPlaybackFailure(_ message: String, for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
        previewStatus = message
    }

    func navigate(to destination: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        if section != destination {
            clearPlayer()
            section = destination
        }
    }
}
