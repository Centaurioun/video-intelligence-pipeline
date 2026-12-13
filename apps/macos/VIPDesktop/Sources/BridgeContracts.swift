import Foundation

enum BridgeOperation: String, CaseIterable {
    case search, search_hybrid, search_video, search_video_v2
    case inspect_visual_evidence, search_by_image, search_by_video
    case candidate_detail, source_playback, cached_preview, similarity
    case library, source_identity_playback, cached_preview_identity
    case collection_list, collection_detail, collection_create, collection_rename
    case collection_add_candidate, collection_remove_selection
    case index_manager, index_manager_reconcile
    case search_personal_local, search_personal_local_library

    var allowedArguments: Set<String> {
        switch self {
        case .search: ["query", "top_k", "metadata_filter"]
        case .search_hybrid: ["query", "top_k", "per_query_top_k"]
        case .search_video, .search_video_v2, .search_personal_local, .search_personal_local_library:
            ["query", "top_k"]
        case .inspect_visual_evidence: ["candidates", "include_images", "request_source_context_preview"]
        case .search_by_image, .search_by_video: ["reference_id", "top_k"]
        case .candidate_detail, .source_playback: ["candidate_ref"]
        case .cached_preview: ["candidate_ref", "preview_kind"]
        case .similarity: ["candidate_ref", "mode", "top_k"]
        case .library, .collection_list: ["limit", "offset"]
        case .source_identity_playback: ["occurrence_id", "source_revision_id"]
        case .cached_preview_identity: ["occurrence_id", "preview_kind"]
        case .collection_detail: ["collection_id"]
        case .collection_create: ["title"]
        case .collection_rename: ["collection_id", "title"]
        case .collection_add_candidate: ["collection_id", "candidate_ref"]
        case .collection_remove_selection: ["collection_id", "selection_id"]
        case .index_manager, .index_manager_reconcile: []
        }
    }

    var requiredArguments: Set<String> {
        switch self {
        case .search, .search_hybrid, .search_video, .search_video_v2,
             .search_personal_local, .search_personal_local_library:
            ["query"]
        case .inspect_visual_evidence: ["candidates"]
        case .search_by_image, .search_by_video: ["reference_id"]
        case .candidate_detail, .source_playback: ["candidate_ref"]
        case .cached_preview: ["candidate_ref", "preview_kind"]
        case .similarity: ["candidate_ref", "mode"]
        case .source_identity_playback: ["occurrence_id"]
        case .cached_preview_identity: ["occurrence_id", "preview_kind"]
        case .collection_detail: ["collection_id"]
        case .collection_create: ["title"]
        case .collection_rename: ["collection_id", "title"]
        case .collection_add_candidate: ["collection_id", "candidate_ref"]
        case .collection_remove_selection: ["collection_id", "selection_id"]
        case .library, .collection_list, .index_manager, .index_manager_reconcile: []
        }
    }
}

enum BridgeRequestContract {
    static func encode(requestID: String, operation name: String, arguments: [String: Any]) throws -> Data {
        guard let operation = BridgeOperation(rawValue: name) else { throw BridgeError.unsupportedOperation }
        let keys = Set(arguments.keys)
        guard operation.requiredArguments.isSubset(of: keys), keys.isSubset(of: operation.allowedArguments),
              JSONSerialization.isValidJSONObject(arguments) else {
            throw BridgeError.invalidArguments
        }
        for key in ["query", "reference_id", "candidate_ref", "occurrence_id", "source_revision_id",
                    "preview_kind", "collection_id", "selection_id", "title", "mode"] where keys.contains(key) {
            guard let value = arguments[key] as? String, !value.isEmpty else { throw BridgeError.invalidArguments }
        }
        for key in ["top_k", "per_query_top_k", "limit", "offset"] where keys.contains(key) {
            guard let value = arguments[key] as? Int, value >= 0 else { throw BridgeError.invalidArguments }
        }
        return try encodeBridgeRequest(requestID: requestID, operation: name, arguments: arguments)
    }
}

enum BridgeResponseContract {
    static func validate(_ envelope: RawBridgeTransportEnvelope) throws {
        guard envelope.error_code == nil || envelope.status == "ERROR" || envelope.status == "UNAVAILABLE" else {
            throw BridgeError.invalidEnvelope
        }
        if envelope.error_code != nil {
            guard envelope.result == nil || envelope.result == .null else { throw BridgeError.invalidEnvelope }
            return
        }
        guard let result = envelope.result else { throw BridgeError.invalidPayload }
        guard case .object(let object) = result else {
            throw BridgeError.invalidPayload
        }
        guard case .string(let innerStatus)? = object["status"] else { throw BridgeError.invalidPayload }
        let expected: Set<String>
        switch envelope.status {
        case "OK": expected = ["OK", "HYBRID", "DENSE_ONLY", "SPARSE_ONLY"]
        case "NO_MATCH": expected = ["NO_MATCH", "ABSTAIN"]
        case "ERROR": expected = ["ERROR"]
        case "UNAVAILABLE": expected = ["UNAVAILABLE"]
        default: throw BridgeError.invalidEnvelope
        }
        guard expected.contains(innerStatus) else { throw BridgeError.invalidEnvelope }
    }
}
