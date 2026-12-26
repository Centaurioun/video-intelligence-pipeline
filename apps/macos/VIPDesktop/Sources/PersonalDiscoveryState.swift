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

func personalLibraryErrorMessage(_ error: Error) -> String {
    guard let bridge = error as? BridgeError else {
        return "Library unavailable. Check folder access and refresh before trying again."
    }
    switch bridge {
    case .operationFailure(let code):
        let safe = !code.isEmpty && code.count <= 64 &&
            code.unicodeScalars.allSatisfy { CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_").contains($0) }
        return "Local operation failed (\(safe ? code : "OPERATION_FAILED")). Refresh the library and try again."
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

enum PersonalPlaybackVerificationError: Error, Equatable, Sendable {
    case invalidPayload
    case missingVideoTrack
    case coordinateMismatch
}

struct PersonalPlaybackFailure: Equatable, Sendable {
    let code: String
    let summary: String
    let recoveryHint: String
    let isRetryable: Bool

    var accessibilityDescription: String {
        "Playback failed, code \(code). \(summary) \(recoveryHint)"
    }
}

private func sanitizedPlaybackErrorCode(_ raw: String, fallback: String) -> String {
    let isSafe = !raw.isEmpty && raw.count <= 64 &&
        raw.unicodeScalars.allSatisfy {
            CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_").contains($0)
        }
    return isSafe ? raw : fallback
}

func makePersonalPlaybackFailure(_ error: Error) -> PersonalPlaybackFailure {
    if let reason = error as? PlaybackMappingRefusalReason {
        switch reason {
        case .invalidTimestamp:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_INVALID_TIMESTAMP",
                summary: "Playback timestamp is invalid and cannot be mapped safely.",
                recoveryHint: "Re-index the library to verify source timestamps.",
                isRetryable: false
            )
        case .emptySegments:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_EMPTY_SEGMENTS",
                summary: "Source video track has no edit-list segments to verify.",
                recoveryHint: "Inspect the source media file or re-index the library.",
                isRetryable: false
            )
        case .invalidSegmentRange:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_INVALID_SEGMENT_RANGE",
                summary: "Source edit list contains an invalid or non-positive segment range.",
                recoveryHint: "Source timeline cannot be verified safely for exact playback.",
                isRetryable: false
            )
        case .durationMismatch:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_DURATION_MISMATCH",
                summary: "Source edit list warps segment duration and fails closed.",
                recoveryHint: "Source timeline cannot be verified safely for exact playback.",
                isRetryable: false
            )
        case .timelineGapOrOverlap:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_GAP_OR_OVERLAP",
                summary: "Source edit list contains a timeline gap or overlapping segment.",
                recoveryHint: "Source timeline cannot be verified safely for exact playback.",
                isRetryable: false
            )
        case .unmappedOrEmptyTarget:
            return PersonalPlaybackFailure(
                code: "EDIT_LIST_EMPTY_TARGET",
                summary: "Requested timestamp falls in an empty or unmapped edit-list target range.",
                recoveryHint: "Source timeline cannot be verified safely for exact playback.",
                isRetryable: false
            )
        }
    }

    if let seekFailure = error as? PlaybackSeekFailureReason {
        switch seekFailure {
        case .cancelled:
            return PersonalPlaybackFailure(
                code: "PLAYER_SEEK_CANCELLED",
                summary: "Playback preparation was cancelled before seeking.",
                recoveryHint: "Select Play again to retry playback.",
                isRetryable: true
            )
        case .missingPlayerItem:
            return PersonalPlaybackFailure(
                code: "PLAYER_ITEM_MISSING",
                summary: "Video player had no active media item to prepare.",
                recoveryHint: "Retry playback or select another result.",
                isRetryable: true
            )
        case .itemFailed:
            return PersonalPlaybackFailure(
                code: "PLAYER_ITEM_FAILED",
                summary: "The media item failed to load for playback.",
                recoveryHint: "Verify the source file is readable by macOS and try again.",
                isRetryable: false
            )
        case .seekRejected:
            return PersonalPlaybackFailure(
                code: "PLAYER_SEEK_REJECTED",
                summary: "The player rejected an exact zero-tolerance seek to this timestamp.",
                recoveryHint: "Retry playback or inspect the source media timeline.",
                isRetryable: true
            )
        }
    }

    if let verificationError = error as? PersonalPlaybackVerificationError {
        switch verificationError {
        case .invalidPayload:
            return PersonalPlaybackFailure(
                code: "PLAYBACK_INVALID_PAYLOAD",
                summary: "Playback metadata from the local bridge was incomplete or invalid.",
                recoveryHint: "Refresh the library and search again.",
                isRetryable: true
            )
        case .missingVideoTrack:
            return PersonalPlaybackFailure(
                code: "MISSING_VIDEO_TRACK",
                summary: "No playable video track was found in this source.",
                recoveryHint: "Verify the source media file and re-index the library.",
                isRetryable: false
            )
        case .coordinateMismatch:
            return PersonalPlaybackFailure(
                code: "PLAYBACK_COORDINATE_MISMATCH",
                summary: "Source presentation and stream-start timestamps did not match.",
                recoveryHint: "Re-index the library to rebuild verified source coordinates.",
                isRetryable: false
            )
        }
    }

    if let bridge = error as? BridgeError {
        switch bridge {
        case .operationFailure(let rawCode):
            let code = sanitizedPlaybackErrorCode(rawCode, fallback: "PLAYBACK_OPERATION_FAILED")
            switch code {
            case "LIBRARY_OFFLINE":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Library folder is offline.",
                    recoveryHint: "Reconnect or relink the library folder, then refresh libraries.",
                    isRetryable: true
                )
            case "STALE_PLAYBACK_GENERATION":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Search results are from an older index generation.",
                    recoveryHint: "Run the search again to load the current generation.",
                    isRetryable: true
                )
            case "STALE_PLAYBACK_SOURCE":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Source file changed or is no longer verified for this hit.",
                    recoveryHint: "Refresh and re-index the library before playing this source.",
                    isRetryable: false
                )
            case "PLAYBACK_NOT_FOUND":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Playback target was not found in the published index.",
                    recoveryHint: "Refresh the library and search again.",
                    isRetryable: true
                )
            case "INVALID_PLAYBACK_ARGUMENTS":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Playback request arguments were rejected by the local bridge.",
                    recoveryHint: "Refresh the library and select the hit again.",
                    isRetryable: true
                )
            case "PLAYBACK_TIMING_MISMATCH":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Source stream timing no longer matches the indexed window.",
                    recoveryHint: "Re-index the library so playback timestamps match the source file.",
                    isRetryable: false
                )
            case "INVALID_STAGING_FILE":
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Verified staging copy could not be validated safely.",
                    recoveryHint: "Retry playback or refresh the library.",
                    isRetryable: true
                )
            default:
                return PersonalPlaybackFailure(
                    code: code,
                    summary: "Local playback verification failed.",
                    recoveryHint: "Refresh the library and search again.",
                    isRetryable: true
                )
            }
        case .processExited, .notRunning:
            return PersonalPlaybackFailure(
                code: "BRIDGE_NOT_RUNNING",
                summary: "Local bridge is not running.",
                recoveryHint: "Refresh libraries to reconnect the local bridge.",
                isRetryable: true
            )
        case .invalidPayload, .invalidEnvelope, .responseMismatch:
            return PersonalPlaybackFailure(
                code: "BRIDGE_INVALID_RESPONSE",
                summary: "The local bridge returned an invalid playback response.",
                recoveryHint: "Refresh the library and try again.",
                isRetryable: true
            )
        case .transportUncertain, .lifecycleUnresolved, .drainTimedOut, .childExitTimedOut:
            return PersonalPlaybackFailure(
                code: "BRIDGE_STATE_UNCERTAIN",
                summary: "The local bridge state is uncertain.",
                recoveryHint: "Close and reopen the application before retrying playback.",
                isRetryable: false
            )
        case .transportFailure:
            return PersonalPlaybackFailure(
                code: "BRIDGE_TRANSPORT_FAILURE",
                summary: "Local bridge communication failed.",
                recoveryHint: "Refresh the library and retry playback.",
                isRetryable: true
            )
        default:
            return PersonalPlaybackFailure(
                code: "BRIDGE_REQUEST_FAILED",
                summary: "The playback request could not be completed by the local bridge.",
                recoveryHint: "Refresh the library and search again.",
                isRetryable: true
            )
        }
    }

    if error is CancellationError {
        return PersonalPlaybackFailure(
            code: "PLAYER_SEEK_CANCELLED",
            summary: "Playback preparation was cancelled.",
            recoveryHint: "Select Play again to retry playback.",
            isRetryable: true
        )
    }

    return PersonalPlaybackFailure(
        code: "PLAYBACK_MEDIA_LOAD_FAILED",
        summary: "Could not load the verified media track for playback.",
        recoveryHint: "Verify folder access and media readability, then try again.",
        isRetryable: true
    )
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
