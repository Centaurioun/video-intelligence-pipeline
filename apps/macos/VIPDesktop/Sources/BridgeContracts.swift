import Foundation

enum AssertionEvidenceClass {
    static let allowed: Set<String> = [
        "MEASURED",
        "MATCHED",
        "VISUALLY_OBSERVED",
        "AUDIO_OBSERVED",
        "EDITORIAL_INFERENCE",
    ]

    static func isValid(_ value: String) -> Bool {
        allowed.contains(value)
    }
}

enum TemporalContract {
    static func gcd(_ a: Int64, _ b: Int64) -> Int64 {
        var x = a < 0 ? -a : a
        var y = b < 0 ? -b : b
        while y != 0 {
            let t = x % y
            x = y
            y = t
        }
        return x
    }

    static func isValidReducedTimebase(_ num: Int64, _ den: Int64) -> Bool {
        num > 0 && den > 0 && gcd(num, den) == 1
    }

    static func isValidReducedTimebase(_ num: Int?, _ den: Int?) -> Bool {
        guard let num, let den else { return false }
        return isValidReducedTimebase(Int64(num), Int64(den))
    }
}

enum BridgeOperation: String, CaseIterable {
    case search, search_hybrid, search_video, search_video_v2, search_actual_pilot_video
    case inspect_visual_evidence, search_by_image, search_by_video
    case candidate_detail, source_playback, cached_preview, similarity
    case library_playback, library_list, library_status, library_search, library_create, library_relink
    case library_index, library_retry, library_cancel, library_reconcile, library_catalog, library_samples
    case library, source_identity_playback, cached_preview_identity
    case collection_list, collection_detail, collection_create, collection_rename
    case collection_add_candidate, collection_add_window, collection_remove_selection
    case collection_list_references, collection_remove_window
    case collection_seek_request
    case index_manager, index_manager_reconcile
    case search_personal_local, search_personal_local_library
    case media_status, media_accept_snapshot, media_catalog, media_manifest, media_image

    var allowedArguments: Set<String> {
        switch self {
        case .library_list: []
        case .library_create: ["path"]
        case .library_relink: ["library_id", "path"]
        case .library_index, .library_status: ["library_id"]
        case .library_catalog: ["library_id", "limit", "offset", "occurrence_id", "source_revision_id"]
        case .library_samples: ["library_id", "generation", "occurrence_id", "source_revision_id", "limit", "offset"]
        case .library_cancel, .library_retry: ["library_id", "job_id"]
        case .library_reconcile: ["library_id", "job_id", "execution_id"]
        case .library_playback: ["library_id", "occurrence_id", "window_fingerprint", "generation"]
        case .library_search: ["library_id", "query", "top_k", "expand_terms"]
        case .search: ["query", "top_k", "metadata_filter"]
        case .search_hybrid: ["query", "top_k", "per_query_top_k"]
        case .search_video, .search_video_v2, .search_actual_pilot_video, .search_personal_local, .search_personal_local_library:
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
        case .collection_add_window: ["collection_id", "hit"]
        case .collection_remove_selection: ["collection_id", "selection_id"]
        case .collection_list_references: ["collection_id", "limit", "offset"]
        case .collection_remove_window: ["collection_id", "selection_id"]
        case .collection_seek_request: ["collection_id", "selection_id"]
        case .index_manager, .index_manager_reconcile: []
        case .media_accept_snapshot: ["query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"]
        case .media_status: []
        case .media_catalog: ["filter", "limit", "offset"]
        case .media_manifest: ["scope", "limit", "offset"]
        case .media_image: ["scope", "derivative_id"]
        }
    }

    var requiredArguments: Set<String> {
        switch self {
        case .library_list, .library_create, .library_relink, .library_index, .library_status,
             .library_cancel, .library_retry, .library_playback: allowedArguments
        case .library_search: ["library_id", "query", "top_k"]
        case .library_reconcile: ["library_id", "job_id"]
        case .library_catalog: ["library_id"]
        case .library_samples: ["library_id", "generation", "occurrence_id", "source_revision_id"]
        case .search, .search_hybrid, .search_video, .search_video_v2, .search_actual_pilot_video,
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
        case .collection_add_window: ["collection_id", "hit"]
        case .collection_remove_selection: ["collection_id", "selection_id"]
        case .collection_list_references: ["collection_id"]
        case .collection_remove_window: ["collection_id", "selection_id"]
        case .collection_seek_request: ["collection_id", "selection_id"]
        case .library, .collection_list, .index_manager, .index_manager_reconcile: []
        case .media_accept_snapshot: ["query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"]
        case .media_status: []
        case .media_catalog: ["filter", "limit", "offset"]
        case .media_manifest: ["scope", "limit", "offset"]
        case .media_image: ["scope", "derivative_id"]
        }
    }

    var successPayloadGroups: [[String: BridgePayloadValueKind]] {
        switch self {
        case .library_list: [["libraries": .array]]
        case .library_create, .library_relink: [["library_id": .string]]
        case .library_index, .library_cancel, .library_retry: [["job_id": .string, "state": .string]]
        case .library_playback: [
            ["source_path": .string, "relative_pts": .integer, "timebase_num": .integer, "timebase_den": .integer],
            ["source_path": .string, "source_pts": .integer, "stream_start_pts": .integer,
             "relative_pts": .integer, "timebase_num": .integer, "timebase_den": .integer],
        ]
        case .library_search: [["hits": .array, "generation": .string]]
        case .library_status: [["library_id": .string, "coverage": .string, "state": .string,
                                "completed": .integer, "total": .integer, "availability": .string]]
        case .library_reconcile: [["library_id": .string, "state": .string]]
        case .library_catalog: [
            ["items": .array, "total": .integer, "offset": .integer],
            ["items": .array, "total": .integer, "offset": .integer, "generation": .string],
        ]
        case .library_samples: [["samples": .array, "generation": .string, "total": .integer, "offset": .integer]]
        case .search, .search_hybrid: [["candidates": .array]]
        case .search_video, .search_video_v2, .search_actual_pilot_video, .search_personal_local,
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
        case .collection_add_window: [["reference": .object]]
        case .collection_remove_selection: [[String: BridgePayloadValueKind]()]
        case .collection_list_references: [["references": .array]]
        case .collection_remove_window: [[String: BridgePayloadValueKind]()]
        case .collection_seek_request: [["status": .string, "resolution_state": .string, "seek_request": .object]]
        case .index_manager: [["index_evidence_state": .string, "source_count": .integer,
                               "activation_state": .string, "mutation_capability": .string]]
        case .index_manager_reconcile: [["operation_count": .integer, "complete_count": .integer,
                                         "deferred_count": .integer]]
        case .search_personal_local_library:
            [["query_id": .string, "snapshot_sha256": .string,
              "query_sha256": .string, "compatibility_sha256": .string, "hits": .array]]
        case .media_accept_snapshot: [["query_id": .string, "accepted_hit_count": .integer]]
        case .media_status: [["declared_count": .integer, "presence_counts": .object,
                              "index_counts": .object, "preview_counts": .object,
                              "scope": .object, "coverage_state": .string,
                              "operation_eligibility": .object]]
        case .media_catalog: [["items": .array, "declared_count": .integer,
                               "presence_counts": .object, "index_counts": .object, "preview_counts": .object,
                               "scope": .object, "coverage_state": .string, "filtered_count": .integer,
                               "limit": .integer, "offset": .integer, "next_offset": .nullableInteger]]
        case .media_manifest: [["scope": .object, "samples": .array,
                                "manifest_commitment_sha256": .string]]
        case .media_image: [["scope": .object, "sample": .object,
                             "image_bytes_base64": .string, "image_byte_length": .integer]]
        }
    }

    var expectedResultOperations: Set<String> {
        switch self {
        case .search: [rawValue, "query-multi", "terminology-search"]
        case .search_hybrid: [rawValue, "query-point-hybrid"]
        case .search_video, .search_video_v2: [rawValue, "query-video"]
        case .search_by_image: [rawValue, "search-by-image"]
        case .similarity: [rawValue, "similar-multi"]
        case .search_personal_local: [rawValue, "personal-local-search"]
        case .search_personal_local_library: ["personal-local-library-search"]
        default: [rawValue]
        }
    }
}

enum BridgePayloadValueKind {
    case array, object, string, integer, nullableString, nullableInteger

    func accepts(_ value: PersonalLocalJSONValue?) -> Bool {
        switch (self, value) {
        case (.array, .array?), (.object, .object?), (.string, .string?), (.integer, .integer?),
             (.nullableString, .string?), (.nullableString, .null?),
             (.nullableInteger, .integer?), (.nullableInteger, .null?): true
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
        for key in ["path", "library_id", "job_id", "execution_id", "query", "reference_id", "candidate_ref", "occurrence_id", "source_revision_id",
                    "preview_kind", "collection_id", "selection_id", "title", "mode", "query_id",
                    "query_sha256", "snapshot_sha256", "compatibility_sha256", "derivative_id"] where keys.contains(key) {
            guard let value = arguments[key] as? String,
                  !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw BridgeError.invalidArguments }
        }
        if operation == .library_catalog, keys.contains("source_revision_id"), !keys.contains("occurrence_id") {
            throw BridgeError.invalidArguments
        }
        if let flag = arguments["expand_terms"] {
            guard let number = flag as? NSNumber, CFGetTypeID(number) == CFBooleanGetTypeID() else {
                throw BridgeError.invalidArguments
            }
        }
        for key in ["top_k", "per_query_top_k", "limit"] where keys.contains(key) {
            guard let value = arguments[key] as? Int else { throw BridgeError.invalidArguments }
            let maximum = operation == .media_catalog && key == "limit" ? 50 : 100
            guard (1...maximum).contains(value) else { throw BridgeError.invalidArguments }
        }
        if operation == .media_manifest, let limit = arguments["limit"] as? Int, !(1...8).contains(limit) {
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
        if operation == .media_catalog {
            guard let filter = arguments["filter"] as? [String: Any],
                  Set(filter.keys).isSubset(of: ["text", "presence", "index_state", "preview_state"]) else {
                throw BridgeError.invalidArguments
            }
            for (key, value) in filter {
                if value is NSNull { continue }
                guard let text = value as? String else { throw BridgeError.invalidArguments }
                let allowed: Set<String>? = switch key {
                case "presence": ["PRESENT", "MISSING", "UNKNOWN"]
                case "index_state": ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"]
                case "preview_state": ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"]
                default: nil
                }
                if let allowed, !allowed.contains(text) { throw BridgeError.invalidArguments }
            }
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
    static func isValidErrorCode(_ code: String) -> Bool {
        guard (1...64).contains(code.utf8.count) else { return false }
        return code.utf8.allSatisfy { byte in
            (byte >= 0x41 && byte <= 0x5A) || // A-Z
            (byte >= 0x30 && byte <= 0x39) || // 0-9
            byte == 0x5F                      // _
        }
    }

    static func validate(_ envelope: RawBridgeTransportEnvelope, operation: BridgeOperation? = nil) throws {
        if operation == .media_status {
            try validateMediaStatus(envelope)
            return
        }
        if let code = envelope.error_code {
            guard (envelope.status == "ERROR" || envelope.status == "UNAVAILABLE"),
                  isValidErrorCode(code),
                  envelope.result == nil || envelope.result == .null else {
                throw BridgeError.invalidEnvelope
            }
            return
        }
        guard let result = envelope.result else { throw BridgeError.invalidPayload }
        guard case .object(let object) = result else {
            throw BridgeError.invalidPayload
        }
        if operation == .search_personal_local_library, envelope.status == "OK" {
            guard Set(object.keys) == Set(["query_id", "snapshot_sha256", "query_sha256",
                                           "compatibility_sha256", "hits"]) else {
                throw BridgeError.invalidPayload
            }
            return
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
            if operation == .library_playback {
                let explicitKeys: Set<String> = ["source_pts", "stream_start_pts"]
                if !explicitKeys.isDisjoint(with: Set(object.keys)) {
                    guard case .integer(let sourcePTS)? = object["source_pts"],
                          case .integer(let streamStartPTS)? = object["stream_start_pts"],
                          case .integer(let relativePTS)? = object["relative_pts"] else {
                        throw BridgeError.invalidPayload
                    }
                    let (derivedRelativePTS, overflow) = sourcePTS.subtractingReportingOverflow(streamStartPTS)
                    guard !overflow, relativePTS >= 0, derivedRelativePTS == relativePTS else {
                        throw BridgeError.invalidPayload
                    }
                }
            }
            if operation == .library, let scope = object["scope"] {
                guard case .object = scope else { throw BridgeError.invalidPayload }
            }
            if case .string(let payloadOperation)? = object["operation"] {
                guard operation.expectedResultOperations.contains(payloadOperation) else {
                    throw BridgeError.invalidPayload
                }
            }
            try validateMediaPayload(operation, object)
        }
    }

    private static func validateMediaStatus(_ envelope: RawBridgeTransportEnvelope) throws {
        guard ["OK", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
            throw BridgeError.invalidEnvelope
        }
        if envelope.status != "OK" {
            if let code = envelope.error_code {
                guard isValidErrorCode(code), envelope.result == nil || envelope.result == .null else {
                    throw BridgeError.invalidEnvelope
                }
                return
            }
            guard case .object(let object)? = envelope.result,
                  Set(object.keys) == ["status", "error_code"],
                  case .string(let status)? = object["status"], status == envelope.status,
                  case .string(let code)? = object["error_code"], !code.isEmpty else {
                throw BridgeError.invalidPayload
            }
            return
        }

        guard envelope.error_code == nil,
              case .object(let object)? = envelope.result,
              Set(object.keys) == ["status", "declared_count", "presence_counts", "index_counts",
                                   "preview_counts", "scope", "coverage_state", "operation_eligibility"],
              case .string("OK")? = object["status"],
              case .integer(let declared)? = object["declared_count"], declared >= 0,
              case .string("UNKNOWN")? = object["coverage_state"],
              case .object(let scope)? = object["scope"],
              Set(scope.keys) == ["basis", "declared_entry_count", "archive_coverage_state"],
              case .string("CURRENT_MANIFEST")? = scope["basis"],
              case .integer(let scopeCount)? = scope["declared_entry_count"], scopeCount == declared,
              case .string("NOT_OBSERVED")? = scope["archive_coverage_state"],
              validCatalogCounts(object["presence_counts"], states: ["PRESENT", "MISSING", "UNKNOWN"], total: declared),
              validCatalogCounts(object["index_counts"], states: ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"], total: declared),
              validCatalogCounts(object["preview_counts"], states: ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"], total: declared),
              case .object(let eligibility)? = object["operation_eligibility"],
              eligibility == [
                "media_status": .string("AVAILABLE"), "media_catalog": .string("AVAILABLE"),
                "media_manifest": .string("CONDITIONAL"), "media_image": .string("CONDITIONAL"),
                "media_prepare": .string("UNAVAILABLE"),
              ] else {
            throw BridgeError.invalidPayload
        }
    }

    private static func validateMediaPayload(_ operation: BridgeOperation,
                                             _ object: [String: PersonalLocalJSONValue]) throws {
        let expected: Set<String>?
        switch operation {
        case .media_accept_snapshot:
            expected = ["status", "query_id", "accepted_hit_count"]
        case .media_catalog:
            expected = ["status", "items", "declared_count", "presence_counts", "index_counts", "preview_counts",
                        "scope", "coverage_state", "filtered_count", "limit", "offset", "next_offset"]
        case .media_manifest:
            expected = ["status", "scope", "samples", "manifest_commitment_sha256", "physical_sample_count",
                        "rendition_count", "limit", "offset", "next_offset"]
        case .media_image:
            expected = ["status", "scope", "sample", "manifest_commitment_sha256",
                        "image_bytes_base64", "image_byte_length"]
        default:
            return
        }
        if let expected, Set(object.keys) != expected { throw BridgeError.invalidPayload }
        if operation == .media_accept_snapshot {
            guard case .string(let queryID)? = object["query_id"], !queryID.isEmpty,
                  case .integer(let accepted)? = object["accepted_hit_count"], accepted >= 0 else {
                throw BridgeError.invalidPayload
            }
            return
        }
        if operation == .media_catalog {
            try validateCatalogPayload(object)
            return
        }
        guard let scopeValue = object["scope"] else {
            if operation == .media_accept_snapshot { return }
            throw BridgeError.invalidPayload
        }
        guard validMediaScope(scopeValue) else { throw BridgeError.invalidPayload }
        if operation == .media_manifest {
            guard case .array(let values)? = object["samples"],
                  case .string(let commitment)? = object["manifest_commitment_sha256"], validDigest(commitment),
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
        } else if operation == .media_image {
            guard let sampleValue = object["sample"], case .integer(let length)? = object["image_byte_length"],
                  length > 0, length <= MediaPresentationLimits.maximumBytes,
                  case .string(let encoded)? = object["image_bytes_base64"],
                  let bytes = Data(base64Encoded: encoded), bytes.count == length,
                  case .string(let commitment)? = object["manifest_commitment_sha256"], validDigest(commitment) else {
                throw BridgeError.invalidPayload
            }
            guard case .object(let sample) = sampleValue, validMediaSample(sample),
                  case .string("READY")? = sample["media_state"] else { throw BridgeError.invalidPayload }
        }
    }

    private static func validateCatalogPayload(_ object: [String: PersonalLocalJSONValue]) throws {
        guard case .array(let items)? = object["items"], items.allSatisfy(validCatalogItem),
              case .integer(let declared)? = object["declared_count"], declared >= 0,
              case .integer(let filtered)? = object["filtered_count"], filtered >= 0, filtered <= declared,
              case .integer(let limit)? = object["limit"], (1...50).contains(limit),
              case .integer(let offset)? = object["offset"], offset >= 0,
              case .string("UNKNOWN")? = object["coverage_state"],
              case .object(let scope)? = object["scope"],
              Set(scope.keys) == ["basis", "declared_entry_count", "archive_coverage_state"],
              case .string("CURRENT_MANIFEST")? = scope["basis"],
              case .integer(let scopeCount)? = scope["declared_entry_count"], scopeCount == declared,
              case .string("NOT_OBSERVED")? = scope["archive_coverage_state"],
              validCatalogCounts(object["presence_counts"], states: ["PRESENT", "MISSING", "UNKNOWN"], total: declared),
              validCatalogCounts(object["index_counts"], states: ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"], total: declared),
              validCatalogCounts(object["preview_counts"], states: ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"], total: declared) else {
            throw BridgeError.invalidPayload
        }
        guard items.count <= limit, filtered >= items.count else { throw BridgeError.invalidPayload }
        let (candidateNext, overflow) = offset.addingReportingOverflow(items.count)
        guard !overflow else { throw BridgeError.invalidPayload }
        let expectedNext = candidateNext < filtered ? candidateNext : nil
        switch (object["next_offset"], expectedNext) {
        case (.null?, nil): break
        case (.integer(let actual)?, .some(let expected)) where actual == expected: break
        default: throw BridgeError.invalidPayload
        }
    }

    private static func validCatalogCounts(_ value: PersonalLocalJSONValue?, states: Set<String>, total: Int) -> Bool {
        guard case .object(let counts)? = value else {
            return false
        }
        let valid = counts.allSatisfy { entry in
            guard states.contains(entry.key), case .integer(let count) = entry.value else { return false }
            return count >= 0
        }
        guard valid else { return false }
        var sum = 0
        for value in counts.values {
            guard case .integer(let count) = value else { return false }
            let (next, overflow) = sum.addingReportingOverflow(count)
            guard !overflow else { return false }
            sum = next
        }
        return sum == total
    }

    private static func validCatalogItem(_ value: PersonalLocalJSONValue) -> Bool {
        guard case .object(let item) = value,
              Set(item.keys) == ["source_key", "label", "presence_state", "identity_state", "index_state",
                                 "preview_state", "duration_seconds", "time_basis", "geometry"],
              case .string(let label)? = item["label"], !label.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              case .string(let presence)? = item["presence_state"], ["PRESENT", "MISSING", "UNKNOWN"].contains(presence),
              case .string(let identity)? = item["identity_state"], ["VERIFIED", "AMBIGUOUS", "UNKNOWN"].contains(identity),
              case .string(let index)? = item["index_state"],
                ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"].contains(index),
              case .string(let preview)? = item["preview_state"], ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"].contains(preview) else {
            return false
        }
        switch item["source_key"] {
        case .null?: break
        case .object(let source)?:
            guard validMediaScope(PersonalLocalJSONValue.object([
                "kind": .string("SOURCE"), "source": .object(source),
            ])) else { return false }
        default: return false
        }
        switch item["duration_seconds"] {
        case .null?: break
        case .integer(let duration)? where duration >= 0: break
        case .number(let duration)? where duration.isFinite && duration >= 0: break
        default: return false
        }
        switch item["time_basis"] {
        case .null?, .string?: break
        default: return false
        }
        switch item["geometry"] {
        case .null?: return true
        case .object(let geometry)?:
            guard Set(geometry.keys) == ["width", "height"],
                  case .integer(let width)? = geometry["width"], width > 0,
                  case .integer(let height)? = geometry["height"], height > 0 else { return false }
            return true
        default: return false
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
