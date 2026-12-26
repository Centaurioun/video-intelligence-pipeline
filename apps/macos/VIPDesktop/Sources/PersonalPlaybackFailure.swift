import Foundation

enum PersonalPlaybackVerificationError: Error, Equatable, Hashable, Sendable {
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

private let playbackMappingRefusalFailures: [PlaybackMappingRefusalReason: PersonalPlaybackFailure] = [
    .invalidTimestamp: PersonalPlaybackFailure(
        code: "EDIT_LIST_INVALID_TIMESTAMP",
        summary: "Playback timestamp is invalid and cannot be mapped safely.",
        recoveryHint: "Re-index the library to verify source timestamps.",
        isRetryable: false
    ),
    .emptySegments: PersonalPlaybackFailure(
        code: "EDIT_LIST_EMPTY_SEGMENTS",
        summary: "Source video track has no edit-list segments to verify.",
        recoveryHint: "Inspect the source media file or re-index the library.",
        isRetryable: false
    ),
    .invalidSegmentRange: PersonalPlaybackFailure(
        code: "EDIT_LIST_INVALID_SEGMENT_RANGE",
        summary: "Source edit list contains an invalid or non-positive segment range.",
        recoveryHint: "Source timeline cannot be verified safely for exact playback.",
        isRetryable: false
    ),
    .durationMismatch: PersonalPlaybackFailure(
        code: "EDIT_LIST_DURATION_MISMATCH",
        summary: "Source edit list warps segment duration and fails closed.",
        recoveryHint: "Source timeline cannot be verified safely for exact playback.",
        isRetryable: false
    ),
    .timelineGapOrOverlap: PersonalPlaybackFailure(
        code: "EDIT_LIST_GAP_OR_OVERLAP",
        summary: "Source edit list contains a timeline gap or overlapping segment.",
        recoveryHint: "Source timeline cannot be verified safely for exact playback.",
        isRetryable: false
    ),
    .unmappedOrEmptyTarget: PersonalPlaybackFailure(
        code: "EDIT_LIST_EMPTY_TARGET",
        summary: "Requested timestamp falls in an empty or unmapped edit-list target range.",
        recoveryHint: "Source timeline cannot be verified safely for exact playback.",
        isRetryable: false
    ),
]

private let playbackSeekFailures: [PlaybackSeekFailureReason: PersonalPlaybackFailure] = [
    .cancelled: PersonalPlaybackFailure(
        code: "PLAYER_SEEK_CANCELLED",
        summary: "Playback preparation was cancelled before seeking.",
        recoveryHint: "Select Play again to retry playback.",
        isRetryable: true
    ),
    .missingPlayerItem: PersonalPlaybackFailure(
        code: "PLAYER_ITEM_MISSING",
        summary: "Video player had no active media item to prepare.",
        recoveryHint: "Retry playback or select another result.",
        isRetryable: true
    ),
    .itemFailed: PersonalPlaybackFailure(
        code: "PLAYER_ITEM_FAILED",
        summary: "The media item failed to load for playback.",
        recoveryHint: "Verify the source file is readable by macOS and try again.",
        isRetryable: false
    ),
    .seekRejected: PersonalPlaybackFailure(
        code: "PLAYER_SEEK_REJECTED",
        summary: "The player rejected an exact zero-tolerance seek to this timestamp.",
        recoveryHint: "Retry playback or inspect the source media timeline.",
        isRetryable: true
    ),
]

private let playbackVerificationFailures: [PersonalPlaybackVerificationError: PersonalPlaybackFailure] = [
    .invalidPayload: PersonalPlaybackFailure(
        code: "PLAYBACK_INVALID_PAYLOAD",
        summary: "Playback metadata from the local bridge was incomplete or invalid.",
        recoveryHint: "Refresh the library and search again.",
        isRetryable: true
    ),
    .missingVideoTrack: PersonalPlaybackFailure(
        code: "MISSING_VIDEO_TRACK",
        summary: "No playable video track was found in this source.",
        recoveryHint: "Verify the source media file and re-index the library.",
        isRetryable: false
    ),
    .coordinateMismatch: PersonalPlaybackFailure(
        code: "PLAYBACK_COORDINATE_MISMATCH",
        summary: "Source presentation and stream-start timestamps did not match.",
        recoveryHint: "Re-index the library to rebuild verified source coordinates.",
        isRetryable: false
    ),
]

private let playbackOperationFailures: [String: PersonalPlaybackFailure] = [
    "LIBRARY_OFFLINE": PersonalPlaybackFailure(
        code: "LIBRARY_OFFLINE",
        summary: "Library folder is offline.",
        recoveryHint: "Reconnect or relink the library folder, then refresh libraries.",
        isRetryable: true
    ),
    "STALE_PLAYBACK_GENERATION": PersonalPlaybackFailure(
        code: "STALE_PLAYBACK_GENERATION",
        summary: "Search results are from an older index generation.",
        recoveryHint: "Run the search again to load the current generation.",
        isRetryable: true
    ),
    "STALE_PLAYBACK_SOURCE": PersonalPlaybackFailure(
        code: "STALE_PLAYBACK_SOURCE",
        summary: "Source file changed or is no longer verified for this hit.",
        recoveryHint: "Refresh and re-index the library before playing this source.",
        isRetryable: false
    ),
    "PLAYBACK_NOT_FOUND": PersonalPlaybackFailure(
        code: "PLAYBACK_NOT_FOUND",
        summary: "Playback target was not found in the published index.",
        recoveryHint: "Refresh the library and search again.",
        isRetryable: true
    ),
    "INVALID_PLAYBACK_ARGUMENTS": PersonalPlaybackFailure(
        code: "INVALID_PLAYBACK_ARGUMENTS",
        summary: "Playback request arguments were rejected by the local bridge.",
        recoveryHint: "Refresh the library and select the hit again.",
        isRetryable: true
    ),
    "PLAYBACK_TIMING_MISMATCH": PersonalPlaybackFailure(
        code: "PLAYBACK_TIMING_MISMATCH",
        summary: "Source stream timing no longer matches the indexed window.",
        recoveryHint: "Re-index the library so playback timestamps match the source file.",
        isRetryable: false
    ),
    "INVALID_STAGING_FILE": PersonalPlaybackFailure(
        code: "INVALID_STAGING_FILE",
        summary: "Verified staging copy could not be validated safely.",
        recoveryHint: "Retry playback or refresh the library.",
        isRetryable: true
    ),
]

private let allowedPlaybackErrorCodeScalars = CharacterSet(
    charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"
)

private func sanitizedPlaybackErrorCode(_ raw: String, fallback: String) -> String {
    let isSafe = !raw.isEmpty && raw.count <= 64 &&
        raw.unicodeScalars.allSatisfy(allowedPlaybackErrorCodeScalars.contains)
    return isSafe ? raw : fallback
}

private func makeOperationPlaybackFailure(_ rawCode: String) -> PersonalPlaybackFailure {
    let code = sanitizedPlaybackErrorCode(rawCode, fallback: "PLAYBACK_OPERATION_FAILED")
    if let known = playbackOperationFailures[code] {
        return known
    }
    return PersonalPlaybackFailure(
        code: code,
        summary: "Local playback verification failed.",
        recoveryHint: "Refresh the library and search again.",
        isRetryable: true
    )
}

private let playbackCancelledFailure = PersonalPlaybackFailure(
    code: "PLAYER_SEEK_CANCELLED",
    summary: "Playback preparation was cancelled.",
    recoveryHint: "Select Play again to retry playback.",
    isRetryable: true
)

private let playbackMediaLoadFailure = PersonalPlaybackFailure(
    code: "PLAYBACK_MEDIA_LOAD_FAILED",
    summary: "Could not load the verified media track for playback.",
    recoveryHint: "Verify folder access and media readability, then try again.",
    isRetryable: true
)

private let bridgeNotRunningFailure = PersonalPlaybackFailure(
    code: "BRIDGE_NOT_RUNNING",
    summary: "Local bridge is not running.",
    recoveryHint: "Refresh libraries to reconnect the local bridge.",
    isRetryable: true
)

private let bridgeInvalidResponseFailure = PersonalPlaybackFailure(
    code: "BRIDGE_INVALID_RESPONSE",
    summary: "The local bridge returned an invalid playback response.",
    recoveryHint: "Refresh the library and try again.",
    isRetryable: true
)

private let bridgeStateUncertainFailure = PersonalPlaybackFailure(
    code: "BRIDGE_STATE_UNCERTAIN",
    summary: "The local bridge state is uncertain.",
    recoveryHint: "Close and reopen the application before retrying playback.",
    isRetryable: false
)

private let bridgeTransportFailure = PersonalPlaybackFailure(
    code: "BRIDGE_TRANSPORT_FAILURE",
    summary: "Local bridge communication failed.",
    recoveryHint: "Refresh the library and retry playback.",
    isRetryable: true
)

private let bridgeRequestFailedFailure = PersonalPlaybackFailure(
    code: "BRIDGE_REQUEST_FAILED",
    summary: "The playback request could not be completed by the local bridge.",
    recoveryHint: "Refresh the library and search again.",
    isRetryable: true
)

private func makeBridgePlaybackFailure(_ bridge: BridgeError) -> PersonalPlaybackFailure {
    switch bridge {
    case .operationFailure(let rawCode):
        return makeOperationPlaybackFailure(rawCode)
    case .processExited, .notRunning:
        return bridgeNotRunningFailure
    case .invalidPayload, .invalidEnvelope, .responseMismatch:
        return bridgeInvalidResponseFailure
    case .transportUncertain, .lifecycleUnresolved, .drainTimedOut, .childExitTimedOut:
        return bridgeStateUncertainFailure
    case .transportFailure:
        return bridgeTransportFailure
    default:
        return bridgeRequestFailedFailure
    }
}

private func makeTypedPlaybackFailure(_ error: Error) -> PersonalPlaybackFailure? {
    switch error {
    case let reason as PlaybackMappingRefusalReason:
        return playbackMappingRefusalFailures[reason]
    case let seekFailure as PlaybackSeekFailureReason:
        return playbackSeekFailures[seekFailure]
    case let verificationError as PersonalPlaybackVerificationError:
        return playbackVerificationFailures[verificationError]
    default:
        return nil
    }
}

func makePersonalPlaybackFailure(_ error: Error) -> PersonalPlaybackFailure {
    if let typed = makeTypedPlaybackFailure(error) {
        return typed
    }
    if let bridge = error as? BridgeError {
        return makeBridgePlaybackFailure(bridge)
    }
    if error is CancellationError {
        return playbackCancelledFailure
    }
    return playbackMediaLoadFailure
}
