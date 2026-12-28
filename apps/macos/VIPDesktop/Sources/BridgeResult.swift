import Foundation

struct BridgeEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: BridgeResult?
}

struct RawBridgeTransportEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: PersonalLocalJSONValue?
}

struct BridgeAuthorityReceipt: Decodable, Equatable {
    let authority_id: String?
    let authority_sha256: String?
    let admission_receipt_sha256: String?
    let query_sha256: String?
}

struct BridgeMediaAcceptSnapshot: Decodable, Equatable {
    let query_id: String
    let query_sha256: String
    let snapshot_sha256: String
    let compatibility_sha256: String
    let accepted_hit_count: Int?
}

struct BridgeResult: Decodable {
    let status: String?
    let index_availability: String?
    let error_code: String?
    let candidates: [BridgeCandidate]?
    let candidate: BridgeCandidate?
    let availability: String?
    let source_locator: String?
    let source_verification_state: String?
    let playback_identity_continuity: String?
    let preview_bytes_base64: String?
    let preview_kind: String?
    let requested_sample_offsets_seconds: [Double]?
    let timing_basis: String?
    let sources: [BridgeSource]?
    let collections: [BridgeCollection]?
    let collection: BridgeCollection?
    let selections: [BridgeSavedSelection]?
    let references: [BridgeSavedWindowReference]?
    let reference: BridgeSavedWindowReference?
    let total: Int?
    let offset: Int?
    let scope: BridgeLibraryScope?
    let index_evidence_state: String?
    let generation_id: String?
    let revision_id: String?
    let source_revision_id: String?
    let video_space_id: String?
    let semantic_space_id: String?
    let source_count: Int?
    let reconciliation_preview: [[String: String]]?
    let mutation_capability: String?
    let activation_state: String?
    let frame_count: Int?
    let stream_index: Int?
    let layout: String?
    let representation_kind: String?
    let lexical_state: String?
    let metadata_snapshot_id: String?
    let original_query: String?
    let terminology: BridgeTerminology?
    let queries: [String]?
    let hits: [BridgeVideoHit]?
    let selection: BridgeSavedSelection?
    let resolution_state: String?
    let seek_request: BridgeSeekRequest?
    let query_id: String?
    let query_sha256: String?
    let snapshot_sha256: String?
    let compatibility_sha256: String?
    let profile_fingerprint: String?
    let authority_receipt: BridgeAuthorityReceipt?
    let media_accept_snapshot: BridgeMediaAcceptSnapshot?

    var resolvedMediaAcceptSnapshot: BridgeMediaAcceptSnapshot? {
        if let nested = media_accept_snapshot, nested.validIdentity { return nested }
        if let direct = BridgeMediaAcceptSnapshot.validated(
            query_id, query_sha256, snapshot_sha256, profile: compatibility_sha256
        ) { return direct }
        guard let receipt = authority_receipt else { return nil }
        return BridgeMediaAcceptSnapshot.validated(
            receipt.authority_id, receipt.query_sha256, receipt.admission_receipt_sha256,
            profile: profile_fingerprint
        )
    }
}

private extension BridgeMediaAcceptSnapshot {
    var validIdentity: Bool {
        !query_id.isEmpty && [query_sha256, snapshot_sha256, compatibility_sha256].allSatisfy(isValidSHA256)
    }

    static func validated(_ id: String?, _ digest: String?, _ snapshot: String?, profile: String?) -> Self? {
        guard let id, let digest, let snapshot, let profile else { return nil }
        let candidate = Self(query_id: id, query_sha256: digest, snapshot_sha256: snapshot,
                             compatibility_sha256: profile, accepted_hit_count: nil)
        return candidate.validIdentity ? candidate : nil
    }
}
