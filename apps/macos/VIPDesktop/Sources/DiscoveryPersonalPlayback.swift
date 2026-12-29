import Foundation
import SwiftUI

extension DiscoveryModel {
    func playPersonalLocalSource(
        for hit: PersonalLocalSearchHit, using suppliedClient: PersonalLocalDiscoveryClient? = nil
    ) async {
        guard let currentHit = matchingPersonalHit(hit), discoverSearchMode == .personalLocal, !isWorking,
              selectedPersonalLocalHit == currentHit,
              currentHit.binding_eligible,
              let occurrence = currentHit.uniqueOccurrenceBinding,
              personalLocalLibrarySearchStartupConfiguration != nil else {
            previewStatus = "Original playback is unavailable because this result is not binding eligible or source identity/capability is unavailable."
            return
        }
        let playbackID = UUID()
        let contextID = startupContextID
        let modeContextID = discoverModeContextID
        let settings = startupSettings
        activePersonalLocalPlaybackID = playbackID
        let owner = PlaybackPresentationOwner.candidate("personal-local:\(currentHit.id)")
        preparePlayback(for: owner)
        isWorking = true
        defer { finishPersonalPlayback(playbackID) }
        do {
            let response = try await (suppliedClient ?? personalLocalDiscoveryClient).playOriginalSource(
                occurrenceID: occurrence.occurrence_id,
                sourceRevisionID: occurrence.source_revision_id
            )
            guard activePersonalLocalPlaybackID == playbackID,
                  startupContextID == contextID, startupSettings == settings,
                  discoverModeContextID == modeContextID,
                  discoverSearchMode == .personalLocal,
                  selectedPersonalLocalHit == currentHit else { return }
            guard let url = PersonalLocalDiscoveryModel.validatedPlaybackURL(
                from: response, for: occurrence.occurrence_id,
                expectedSourceRevisionID: occurrence.source_revision_id
            ) else {
                setPlaybackFailure(response.error_code ?? "Original source playback unavailable.", for: owner)
                return
            }
            let playbackLease = acquirePlaybackLease(for: url)
            bindPlayer(makePlaybackPlayer(url), to: owner, accessLease: playbackLease)
            previewStatus = "Original-source playback is inspection-only; source PTS remains the exact locator."
        } catch {
            guard activePersonalLocalPlaybackID == playbackID,
                  startupContextID == contextID, discoverModeContextID == modeContextID,
                  selectedPersonalLocalHit?.id == hit.id else { return }
            setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
        }
    }

    private func matchingPersonalHit(_ hit: PersonalLocalSearchHit) -> PersonalLocalSearchHit? {
        guard let current = personalLocalHits.first(where: { $0.id == hit.id }), current == hit else { return nil }
        return current
    }

    private func finishPersonalPlayback(_ playbackID: UUID) {
        if activePersonalLocalPlaybackID == playbackID {
            activePersonalLocalPlaybackID = nil
            isWorking = false
        }
    }
}
