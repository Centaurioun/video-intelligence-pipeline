import Foundation
import AVKit

struct PlaybackRequestToken: Equatable {
    let generation: UInt64
    let startupContextID: UUID
    let startupSettings: BridgeStartupSettings
    let owner: PlaybackPresentationOwner
}

struct PlaybackRequestCoordinator {
    private(set) var generation: UInt64 = 0
    private(set) var activeToken: PlaybackRequestToken?

    mutating func beginRequest(
        startupContextID: UUID,
        startupSettings: BridgeStartupSettings,
        owner: PlaybackPresentationOwner
    ) -> PlaybackRequestToken {
        generation &+= 1
        let token = PlaybackRequestToken(
            generation: generation,
            startupContextID: startupContextID,
            startupSettings: startupSettings,
            owner: owner
        )
        activeToken = token
        return token
    }

    @discardableResult
    mutating func invalidate() -> Bool {
        let hadActiveToken = activeToken != nil
        generation &+= 1
        activeToken = nil
        return hadActiveToken
    }

    func isCurrent(
        _ token: PlaybackRequestToken,
        startupContextID: UUID,
        startupSettings: BridgeStartupSettings
    ) -> Bool {
        activeToken == token
            && token.startupContextID == startupContextID
            && token.startupSettings == startupSettings
    }

    mutating func complete(_ token: PlaybackRequestToken) -> Bool {
        guard activeToken == token else { return false }
        activeToken = nil
        return true
    }
}

extension DiscoveryModel {
    enum PlaybackSeekOutcome {
        case completed
        case failed(itemFailed: Bool)
        case cancelled
    }

    @discardableResult
    func beginPlaybackRequest(for owner: PlaybackPresentationOwner) -> PlaybackRequestToken {
        preparePlayback(for: owner)
        let token = playbackRequestCoordinator.beginRequest(
            startupContextID: startupContextID,
            startupSettings: startupSettings,
            owner: owner
        )
        isWorking = true
        return token
    }

    func isCurrentPlaybackRequest(_ token: PlaybackRequestToken) -> Bool {
        playbackRequestCoordinator.isCurrent(
            token,
            startupContextID: startupContextID,
            startupSettings: startupSettings
        )
    }

    func finishPlaybackRequest(_ token: PlaybackRequestToken) {
        if playbackRequestCoordinator.complete(token) {
            isWorking = false
        }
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
        if playbackRequestCoordinator.invalidate() {
            isWorking = false
        }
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
