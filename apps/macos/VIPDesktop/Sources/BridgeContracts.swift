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
    case media_accept_snapshot, media_accept_catalog, media_accept_manifest, media_accept_image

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
        case .media_accept_snapshot: ["query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"]
        case .media_accept_catalog: ["scope"]
        case .media_accept_manifest: ["scope", "limit", "offset"]
        case .media_accept_image: ["scope", "derivative_id"]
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
        case .media_accept_snapshot: ["query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"]
        case .media_accept_catalog, .media_accept_manifest, .media_accept_image: ["scope"]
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
        case .media_accept_snapshot: [["query_id": .string, "accepted_hit_count": .integer]]
        case .media_accept_catalog: [["scope": .object, "summary": .object, "media_source_metadata": .object],
                                     ["scope": .object, "availability": .string,
                                      "sample_count": .integer, "rendition_count": .integer,
                                      "media_source_metadata": .object]]
        case .media_accept_manifest: [["scope": .object, "samples": .array,
                                       "manifest_commitment_sha256": .string]]
        case .media_accept_image: [["scope": .object, "sample": .object,
                                    "image_bytes_base64": .string, "image_byte_length": .integer]]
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
                    "preview_kind", "collection_id", "selection_id", "title", "mode", "query_id",
                    "query_sha256", "snapshot_sha256", "compatibility_sha256", "derivative_id"] where keys.contains(key) {
            guard let value = arguments[key] as? String,
                  !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw BridgeError.invalidArguments }
        }
        for key in ["top_k", "per_query_top_k", "limit"] where keys.contains(key) {
            guard let value = arguments[key] as? Int, (1...100).contains(value) else { throw BridgeError.invalidArguments }
        }
        if operation == .media_accept_manifest, let limit = arguments["limit"] as? Int, !(1...8).contains(limit) {
            throw BridgeError.invalidArguments
        }
        if keys.contains("offset") {
            guard let value = arguments["offset"] as? Int, value >= 0 else { throw BridgeError.invalidArguments }
        }
        if keys.contains("scope"), !(arguments["scope"] is [String: Any]) {
            throw BridgeError.invalidArguments
        }
        if let scope = arguments["scope"], !BridgeResponseContract.validMediaScope(scope) {
            throw BridgeError.invalidArguments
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
            try validateMediaPayload(operation, object)
        }
    }

    private static func validateMediaPayload(_ operation: BridgeOperation,
                                             _ object: [String: PersonalLocalJSONValue]) throws {
        let expected: Set<String>?
        switch operation {
        case .media_accept_snapshot:
            expected = ["status", "query_id", "accepted_hit_count"]
        case .media_accept_catalog:
            let source = Set(["status", "scope", "summary", "media_source_metadata"])
            let window = Set(["status", "scope", "availability", "sample_count", "rendition_count", "media_source_metadata"])
            guard Set(object.keys) == source || Set(object.keys) == window else { throw BridgeError.invalidPayload }
            expected = nil
        case .media_accept_manifest:
            expected = ["status", "scope", "samples", "manifest_commitment_sha256", "physical_sample_count",
                        "rendition_count", "limit", "offset", "next_offset"]
        case .media_accept_image:
            expected = ["status", "scope", "sample", "manifest_commitment_sha256",
                        "image_bytes_base64", "image_byte_length"]
        default:
            return
        }
        if let expected, Set(object.keys) != expected { throw BridgeError.invalidPayload }
        guard let scopeValue = object["scope"] else {
            if operation == .media_accept_snapshot { return }
            throw BridgeError.invalidPayload
        }
        guard validMediaScope(scopeValue) else { throw BridgeError.invalidPayload }
        if operation == .media_accept_manifest {
            guard case .array(let values)? = object["samples"],
                  case .integer(let limit)? = object["limit"], (1...8).contains(limit),
                  case .integer(let offset)? = object["offset"], offset >= 0,
                  case .integer(let physical)? = object["physical_sample_count"], physical >= 0,
                  case .integer(let renditions)? = object["rendition_count"], renditions >= 0 else {
                throw BridgeError.invalidPayload
            }
            guard let nextOffset = object["next_offset"] else { throw BridgeError.invalidPayload }
            switch nextOffset {
            case .null, .integer: break
            default: throw BridgeError.invalidPayload
            }
            guard values.allSatisfy({ value in
                guard case .object(let sample) = value else { return false }
                return validMediaSample(sample)
            }) else { throw BridgeError.invalidPayload }
        } else if operation == .media_accept_image {
            guard let sampleValue = object["sample"], case .integer(let length)? = object["image_byte_length"],
                  length > 0, length <= MediaPresentationLimits.maximumBytes,
                  case .string(let encoded)? = object["image_bytes_base64"],
                  let bytes = Data(base64Encoded: encoded), bytes.count == length else {
                throw BridgeError.invalidPayload
            }
            guard case .object(let sample) = sampleValue, validMediaSample(sample),
                  case .string("READY")? = sample["media_state"] else { throw BridgeError.invalidPayload }
        }
    }

    static func validMediaScope(_ value: Any) -> Bool {
        let parsed: PersonalLocalJSONValue
        if let decoded = value as? PersonalLocalJSONValue {
            parsed = decoded
        } else {
            guard let data = try? JSONSerialization.data(withJSONObject: value),
                  let decoded = try? JSONDecoder().decode(PersonalLocalJSONValue.self, from: data) else { return false }
            parsed = decoded
        }
        guard case .object(let scope) = parsed, case .string(let kind)? = scope["kind"] else { return false }
        switch kind {
        case "SOURCE":
            guard Set(scope.keys) == ["kind", "source"], case .object(let source)? = scope["source"],
                  Set(source.keys) == ["catalog_sha256", "occurrence_id", "source_revision_id", "source_sha256", "stream_index"],
                  case .string(let catalog)? = source["catalog_sha256"], validDigest(catalog),
                  case .string(let occurrence)? = source["occurrence_id"], !occurrence.isEmpty,
                  case .string(let revision)? = source["source_revision_id"], !revision.isEmpty,
                  case .string(let digest)? = source["source_sha256"], validDigest(digest),
                  case .integer(let stream)? = source["stream_index"], stream >= 0 else { return false }
            return true
        case "WINDOW":
            guard Set(scope.keys) == ["kind", "hit"], case .object(let hit)? = scope["hit"],
                  Set(hit.keys) == ["query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256",
                    "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint",
                    "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts",
                    "end_pts_exclusive", "timebase_num", "timebase_den"] else { return false }
            for key in ["query_id", "generation_id", "revision_id", "occurrence_id", "source_revision_id"] {
                guard case .string(let text)? = hit[key], !text.isEmpty else { return false }
            }
            for key in ["query_sha256", "snapshot_sha256", "compatibility_sha256", "window_fingerprint", "source_sha256"] {
                guard case .string(let digest)? = hit[key], validDigest(digest) else { return false }
            }
            for key in ["row_id", "expected_ordinal", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"] {
                guard case .integer(_)? = hit[key] else { return false }
            }
            guard case .integer(let row)? = hit["row_id"], row >= 0,
                  case .integer(let ordinal)? = hit["expected_ordinal"], ordinal >= 0,
                  case .integer(let stream)? = hit["stream_index"], stream >= 0,
                  case .integer(let start)? = hit["start_pts"], case .integer(let end)? = hit["end_pts_exclusive"], end > start,
                  case .integer(let num)? = hit["timebase_num"], num > 0,
                  case .integer(let den)? = hit["timebase_den"], den > 0 else { return false }
            return true
        case "RETAINED_WINDOW":
            guard Set(scope.keys) == ["kind", "selection_id"],
                  case .string(let selection)? = scope["selection_id"] else { return false }
            return !selection.isEmpty
        default:
            return false
        }
    }

    private static func validMediaSample(_ sample: [String: PersonalLocalJSONValue]) -> Bool {
        guard Set(sample.keys) == ["sample_id", "pts", "timebase_num", "timebase_den", "timing_basis",
                "requested_position", "media_state", "derivative_id", "profile", "artifact_sha256",
                "mime", "byte_length", "width", "height", "parent_commitment_sha256"],
              case .string(let sampleID)? = sample["sample_id"], !sampleID.isEmpty,
              case .integer(_)? = sample["pts"],
              case .integer(let num)? = sample["timebase_num"], num > 0,
              case .integer(let den)? = sample["timebase_den"], den > 0,
              case .string("SOURCE_NATIVE_PTS")? = sample["timing_basis"],
              case .string(let state)? = sample["media_state"],
              ["READY", "PENDING", "MISSING", "EVICTED", "STALE", "CORRUPT", "WITHHELD", "UNAVAILABLE"].contains(state),
              case .string(let profile)? = sample["profile"], ["CARD", "SELECTED"].contains(profile),
              case .string(let parent)? = sample["parent_commitment_sha256"], validDigest(parent) else { return false }
        switch sample["requested_position"] {
        case .null?, .object?: break
        default: return false
        }
        let ready = state == "READY"
        if ready {
            guard case .string(let derivative)? = sample["derivative_id"], !derivative.isEmpty,
                  case .string(let artifact)? = sample["artifact_sha256"], validDigest(artifact),
                  case .string(let mime)? = sample["mime"], ["image/png", "image/jpeg"].contains(mime),
                  case .integer(let bytes)? = sample["byte_length"], bytes > 0,
                  bytes <= MediaPresentationLimits.maximumBytes,
                  case .integer(let width)? = sample["width"], width > 0,
                  case .integer(let height)? = sample["height"], height > 0,
                  Int64(width) <= MediaPresentationLimits.maximumPixels / Int64(height) else { return false }
        } else {
            for key in ["derivative_id", "artifact_sha256", "mime", "byte_length", "width", "height"] {
                guard case .null? = sample[key] else { return false }
            }
        }
        return true
    }

    private static func validDigest(_ value: String) -> Bool {
        value.count == 64 && value.allSatisfy { ("0"..."9").contains(String($0)) || ("a"..."f").contains(String($0)) }
    }
}
