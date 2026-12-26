import Foundation

struct PersonalDiscoveryState {
    struct SearchToken: Equatable {
        let library: String
        let query: String
        let revision: Int
    }

    private(set) var library = ""
    private(set) var query = ""
    private(set) var generation: String?
    private(set) var hits: [ManagedLibraryReply.Hit] = []
    private var revision = 0
    private(set) var selectedHit: String?

    mutating func selectLibrary(_ id: String) {
        guard id != library else { return }
        library = id
        invalidate()
    }

    mutating func setQuery(_ text: String) {
        guard text != query else { return }
        query = text
        invalidate()
    }

    private mutating func invalidate() {
        revision += 1
        generation = nil
        hits = []
        selectedHit = nil
    }

    mutating func beginSearch() -> SearchToken {
        invalidate()
        return SearchToken(library: library, query: query, revision: revision)
    }

    mutating func accept(_ token: SearchToken, generation: String, hits: [ManagedLibraryReply.Hit]) -> Bool {
        guard token.library == library, token.query == query, token.revision == revision,
              !generation.isEmpty else { return false }
        self.generation = generation
        self.hits = hits
        selectedHit = hits.first?.id
        return true
    }

    func isCurrentPlayback(library: String, generation: String, hit: String) -> Bool {
        self.library == library && self.generation == generation && selectedHit == hit &&
            hits.contains(where: { $0.id == hit })
    }

    mutating func selectHit(_ id: String) {
        guard hits.contains(where: { $0.id == id }) else { return }
        selectedHit = id
    }
}

enum PersonalPlaybackError: Error, Equatable, CaseIterable, Sendable {
    case invalidReplyPayload
    case missingVideoTrack
    case timestampCoordinateMismatch
    case editListMappingRefused
    case legacyEditListMappingRefused
    case playerSeekFailed
    case assetLoadFailed
}

private func sanitizedBridgeErrorCode(_ code: String) -> String {
    let safe = !code.isEmpty && code.count <= 64 &&
        code.unicodeScalars.allSatisfy { CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_").contains($0) }
    return safe ? code : "OPERATION_FAILED"
}

func personalLibraryErrorMessage(_ error: Error) -> String {
    guard let bridge = error as? BridgeError else {
        return "Library unavailable. Check folder access and refresh before trying again."
    }
    switch bridge {
    case .operationFailure(let code):
        return "Local operation failed (\(sanitizedBridgeErrorCode(code))). Refresh the library and try again."
    case .processExited, .notRunning:
        return "Local bridge stopped. Refresh the library to reconnect."
    case .invalidPayload, .invalidEnvelope, .responseMismatch:
        return "The local bridge returned an invalid response. Refresh the library before trying again."
    case .transportUncertain, .lifecycleUnresolved, .drainTimedOut, .childExitTimedOut:
        return "The local bridge state is uncertain. Close and reopen the application before retrying."
    default:
        return "Library request failed. Refresh the library before trying again."
    }
}

func personalPlaybackErrorMessage(_ error: Error) -> String {
    if let playbackError = error as? PersonalPlaybackError {
        switch playbackError {
        case .invalidReplyPayload:
            return "Playback response was incomplete or invalid. Try playing this result again or restart the local bridge."
        case .missingVideoTrack:
            return "Cannot play this source because the media file has no readable video track."
        case .timestampCoordinateMismatch:
            return "Playback refused because the source timestamp coordinates failed 502-C verification."
        case .editListMappingRefused:
            return "Playback refused because the media edit-list timeline failed 502-C target-timeline verification."
        case .legacyEditListMappingRefused:
            return "Playback refused because the media edit-list timeline failed legacy source-coordinate verification."
        case .playerSeekFailed:
            return "Playback stopped because the media player could not become ready or seek to the exact frame."
        case .assetLoadFailed:
            return "Could not load the local media file for playback. Check file readability and permissions."
        }
    }
    if let bridge = error as? BridgeError, case .operationFailure(let rawCode) = bridge {
        let code = sanitizedBridgeErrorCode(rawCode)
        switch code {
        case "LIBRARY_OFFLINE":
            return "Playback unavailable (\(code)). Reconnect or relink the library folder before trying again."
        case "STALE_PLAYBACK_GENERATION":
            return "Playback refused (\(code)). The library index changed; refresh the library and search again."
        case "STALE_PLAYBACK_SOURCE":
            return "Playback refused (\(code)). The source file changed or moved since indexing; refresh or reindex the library and search again."
        case "PLAYBACK_NOT_FOUND":
            return "Playback unavailable (\(code)). This result is no longer in the active index; refresh the library and search again."
        case "INVALID_PLAYBACK_ARGUMENTS":
            return "Playback request rejected (\(code)). Reselect the result or search again."
        case "PLAYBACK_TIMING_MISMATCH":
            return "Playback refused (\(code)). The source file stream timing no longer matches the indexed timestamp; verify or reindex the source."
        default:
            return personalLibraryErrorMessage(bridge)
        }
    }
    return personalLibraryErrorMessage(error)
}

struct PersonalStatusObservation {
    private var revision = UUID()

    mutating func beginRequest() -> UUID {
        revision = UUID()
        return revision
    }

    func matches(_ token: UUID, library: String, job: String?, currentLibrary: String, currentJob: String?) -> Bool {
        revision == token && library == currentLibrary && job != nil && job == currentJob
    }
}
