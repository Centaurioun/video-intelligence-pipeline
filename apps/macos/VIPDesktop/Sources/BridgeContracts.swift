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
        case .source_identity_playback: ["occurrence_id", "source_revision_id"]
        case .cached_preview_identity: ["occurrence_id", "preview_kind"]
        case .collection_detail: ["collection_id"]
        case .collection_create: ["title"]
        case .collection_rename: ["collection_id", "title"]
        case .collection_add_candidate: ["collection_id", "candidate_ref"]
        case .collection_remove_selection: ["collection_id", "selection_id"]
        case .library, .collection_list, .index_manager, .index_manager_reconcile: []
        }
    }

    var successPayloadGroups: [[String: BridgePayloadValueKind]] {
        switch self {
        case .search, .search_hybrid: [["candidates": .array]]
        case .search_video, .search_video_v2, .search_personal_local,
             .search_by_image, .search_by_video: [["hits": .array], ["candidates": .array]]
        case .inspect_visual_evidence: [["bundle": .object, "images": .array]]
        case .candidate_detail: [["candidate": .object]]
        case .source_playback: [["availability": .string, "source_locator": .nullableString,
                                 "source_verification_state": .string, "playback_identity_continuity": .string]]
        case .cached_preview: [["availability": .string, "preview_kind": .string,
                                "preview_bytes_base64": .nullableString]]
        case .similarity: [["hits": .array], ["candidates": .array]]
        case .library: [["sources": .array, "total": .integer, "offset": .integer]]
        case .source_identity_playback: [["availability": .string, "source_locator": .nullableString,
                                          "occurrence_id": .string,
                                          "occurrence_identity_state": .string,
                                          "custody_state": .string,
                                          "source_revision_id": .string,
                                          "playback_identity_continuity": .string]]
        case .cached_preview_identity: [["availability": .string, "preview_kind": .string,
                                        "preview_bytes_base64": .nullableString]]
        case .collection_list: [["collections": .array]]
        case .collection_detail: [["collection": .object, "selections": .array]]
        case .collection_create, .collection_rename: [["collection": .object]]
        case .collection_add_candidate: [["selection": .object]]
        case .collection_remove_selection: [[String: BridgePayloadValueKind]()]
        case .index_manager: [["index_evidence_state": .string, "source_count": .integer,
                               "activation_state": .string, "mutation_capability": .string]]
        case .index_manager_reconcile: [["operation_count": .integer, "complete_count": .integer,
                                         "deferred_count": .integer]]
        case .search_personal_local_library:
            [["operation": .string, "query_id": .string, "snapshot_sha256": .string,
              "query_sha256": .string, "compatibility_sha256": .string, "hits": .array]]
        }
    }
}

enum BridgePayloadValueKind {
    case array, object, string, integer, nullableString

    func accepts(_ value: PersonalLocalJSONValue?) -> Bool {
        switch (self, value) {
        case (.array, .array?), (.object, .object?), (.string, .string?), (.integer, .integer?),
             (.nullableString, .string?), (.nullableString, .null?): true
        default: false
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
            guard let value = arguments[key] as? String,
                  !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw BridgeError.invalidArguments }
        }
        for key in ["top_k", "per_query_top_k"] where keys.contains(key) {
            guard let value = arguments[key] as? Int, (1...100).contains(value) else { throw BridgeError.invalidArguments }
        }
        for key in ["limit", "offset"] where keys.contains(key) {
            guard let value = arguments[key] as? Int, value >= 0 else { throw BridgeError.invalidArguments }
        }
        if keys.contains("metadata_filter"), !(arguments["metadata_filter"] is [String: Any]) {
            throw BridgeError.invalidArguments
        }
        if let candidates = arguments["candidates"] {
            guard let records = candidates as? [[String: Any]], (1...4).contains(records.count) else {
                throw BridgeError.invalidArguments
            }
        }
        if let includeImages = arguments["include_images"], !(includeImages is Bool) {
            throw BridgeError.invalidArguments
        }
        if let preview = arguments["request_source_context_preview"], !(preview is String) {
            throw BridgeError.invalidArguments
        }
        return try encodeBridgeRequest(requestID: requestID, operation: name, arguments: arguments)
    }
}

enum BridgeResponseContract {
    static func validate(_ envelope: RawBridgeTransportEnvelope, operation: BridgeOperation? = nil) throws {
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
        if innerStatus == "ERROR" || innerStatus == "UNAVAILABLE" {
            guard case .string(let code)? = object["error_code"], !code.isEmpty else {
                throw BridgeError.invalidPayload
            }
        } else if let operation {
            let groups = operation.successPayloadGroups
            guard groups.contains(where: { group in
                group.allSatisfy { key, kind in kind.accepts(object[key]) }
            }) else { throw BridgeError.invalidPayload }
            if operation == .library, let scope = object["scope"] {
                guard case .object = scope else { throw BridgeError.invalidPayload }
            }
            if case .string(let payloadOperation)? = object["operation"] {
                let expectedOperation = operation == .search_personal_local_library
                    ? "personal-local-library-search" : operation.rawValue
                guard payloadOperation == expectedOperation else { throw BridgeError.invalidPayload }
            }
        }
    }
}
