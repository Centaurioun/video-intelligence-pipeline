import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

struct BridgeSource: Decodable, Identifiable {
    let occurrence_id: String?
    let occurrence_identity_state: String?
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let source_availability: String
    let index_evidence_state: String
    let generation_id: String?
    let semantic_space_id: String?
    let preview_availability: String
    let playback_state: String
    var id: String { occurrence_id ?? revision_id }
    var presentationIdentity: LibrarySourcePresentationIdentity {
        LibrarySourcePresentationIdentity(
            occurrenceID: occurrence_id,
            occurrenceIdentityState: occurrence_identity_state,
            revisionID: revision_id,
            sourceSHA256: source_sha256,
            streamIndex: stream_index
        )
    }
}

struct BridgeCollection: Decodable, Identifiable {
    let collection_id: String
    let title: String
    let created_at: String
    let updated_at: String
    var id: String { collection_id }
}

struct BridgeSavedSelection: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let occurrence_id: String
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let generation_id: String?
    let semantic_space_id: String?
    let source_availability: String?
    let current_identity_state: String?
    let index_evidence_state: String?
    var id: String { selection_id }
}

struct BridgeSeekRequest: Decodable {
    let selection_kind: String
    let occurrence_id: String
    let source_revision_id: String
    let source_sha256: String
    let stream_index: Int
    let target_pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let end_pts_exclusive: Int?
}

struct BridgeSavedWindowReference: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let hit_key: HitKey
    let original_query: String
    let original_rank: Int
    let score: Double
    let evidence_class: String
    let created_at: String

    var id: String { selection_id }

    private enum CodingKeys: String, CodingKey {
        case selection_id, collection_id, hit_key, original_query, original_rank, score, evidence_class, created_at
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        selection_id = try container.decode(String.self, forKey: .selection_id)
        collection_id = try container.decode(String.self, forKey: .collection_id)
        hit_key = try container.decode(HitKey.self, forKey: .hit_key)
        original_query = try container.decode(String.self, forKey: .original_query)
        original_rank = try container.decode(Int.self, forKey: .original_rank)
        score = try container.decode(Double.self, forKey: .score)
        evidence_class = try container.decode(String.self, forKey: .evidence_class)
        created_at = try container.decode(String.self, forKey: .created_at)

        let evidenceClasses = ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"]
        guard !selection_id.isEmpty, !collection_id.isEmpty,
              !original_query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              original_rank > 0, score.isFinite, evidenceClasses.contains(evidence_class), !created_at.isEmpty,
              SHA256.hash(data: Data(original_query.utf8)).map({ String(format: "%02x", $0) }).joined() == hit_key.querySHA256 else {
            throw DecodingError.dataCorruptedError(forKey: .hit_key, in: container,
                debugDescription: "Saved window reference provenance does not match its exact hit identity.")
        }
    }
}

struct BridgeCandidate: Decodable, Identifiable {
    let candidate_ref: String?
    let source_revision_ref: String?
    let source_occurrence_ref: String?
    let query: String?
    let rank: Int?
    let score: Double?
    let candidate_type: String?
    let evidence_class: String?
    let source_sample_pts: Int?
    let source_timebase_num: Int?
    let source_timebase_den: Int?
    let selected_stream_index: Int?
    let stream_attribution_state: String?
    let occurrence_identity_state: String?
    let source_availability: String?
    let preview_availability: String?
    let interval_availability: String?
    let interval_start_pts: Int?
    let interval_end_pts_exclusive: Int?
    let interval_timebase_num: Int?
    let interval_timebase_den: Int?
    let interval_provenance: String?
    let point_key: String?
    let has_dense_evidence: Bool?
    let has_lexical_evidence: Bool?
    let dense_score: Double?
    let exact_term_matches: [String]?
    let source_revision_id: String?
    let occurrence_id: String?
    let binding_eligible: Bool?
    let location_kind: String?

    private enum CodingKeys: String, CodingKey {
        case candidate_ref, source_revision_ref, source_occurrence_ref, query, rank, score
        case candidate_type, evidence_class, source_sample_pts, source_timebase_num, source_timebase_den
        case selected_stream_index, stream_attribution_state, occurrence_identity_state
        case source_availability, preview_availability, interval_availability
        case interval_start_pts, interval_end_pts_exclusive, interval_timebase_num, interval_timebase_den
        case interval_provenance, point_key, has_dense_evidence, has_lexical_evidence
        case dense_score, exact_term_matches, source_revision_id, occurrence_id
        case binding_eligible, location_kind
    }

    init(
        candidate_ref: String?, source_revision_ref: String?, source_occurrence_ref: String?,
        query: String?, rank: Int?, score: Double?, candidate_type: String?, evidence_class: String?,
        source_sample_pts: Int?, source_timebase_num: Int?, source_timebase_den: Int?,
        selected_stream_index: Int?, stream_attribution_state: String?, occurrence_identity_state: String?,
        source_availability: String?, preview_availability: String?, interval_availability: String?,
        interval_start_pts: Int?, interval_end_pts_exclusive: Int?, interval_timebase_num: Int?,
        interval_timebase_den: Int?, interval_provenance: String?, point_key: String?,
        has_dense_evidence: Bool?, has_lexical_evidence: Bool?, dense_score: Double?,
        exact_term_matches: [String]?, source_revision_id: String?, occurrence_id: String?,
        binding_eligible: Bool?, location_kind: String?
    ) {
        self.candidate_ref = candidate_ref
        self.source_revision_ref = source_revision_ref
        self.source_occurrence_ref = source_occurrence_ref
        self.query = query
        self.rank = rank
        self.score = score
        self.candidate_type = candidate_type
        self.evidence_class = evidence_class
        self.source_sample_pts = source_sample_pts
        self.source_timebase_num = source_timebase_num
        self.source_timebase_den = source_timebase_den
        self.selected_stream_index = selected_stream_index
        self.stream_attribution_state = stream_attribution_state
        self.occurrence_identity_state = occurrence_identity_state
        self.source_availability = source_availability
        self.preview_availability = preview_availability
        self.interval_availability = interval_availability
        self.interval_start_pts = interval_start_pts
        self.interval_end_pts_exclusive = interval_end_pts_exclusive
        self.interval_timebase_num = interval_timebase_num
        self.interval_timebase_den = interval_timebase_den
        self.interval_provenance = interval_provenance
        self.point_key = point_key
        self.has_dense_evidence = has_dense_evidence
        self.has_lexical_evidence = has_lexical_evidence
        self.dense_score = dense_score
        self.exact_term_matches = exact_term_matches
        self.source_revision_id = source_revision_id
        self.occurrence_id = occurrence_id
        self.binding_eligible = binding_eligible
        self.location_kind = location_kind
    }

    private static func validateTimebase(
        _ numerator: Int?, _ denominator: Int?, key: CodingKeys, description: String,
        in container: KeyedDecodingContainer<CodingKeys>
    ) throws {
        guard numerator != nil || denominator != nil else { return }
        guard TemporalContract.isValidReducedTimebase(numerator, denominator) else {
            throw DecodingError.dataCorruptedError(forKey: key, in: container, debugDescription: description)
        }
    }

    private static func validateInterval(
        _ interval_start_pts: Int?, _ interval_end_pts_exclusive: Int?,
        in container: KeyedDecodingContainer<CodingKeys>
    ) throws {
        if interval_start_pts != nil || interval_end_pts_exclusive != nil {
            guard let start = interval_start_pts, let end = interval_end_pts_exclusive, end > start else {
                throw DecodingError.dataCorruptedError(
                    forKey: .interval_end_pts_exclusive,
                    in: container,
                    debugDescription: "Invalid interval PTS bounds"
                )
            }
        }
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        candidate_ref = try container.decodeIfPresent(String.self, forKey: .candidate_ref)
        source_revision_ref = try container.decodeIfPresent(String.self, forKey: .source_revision_ref)
        source_occurrence_ref = try container.decodeIfPresent(String.self, forKey: .source_occurrence_ref)
        query = try container.decodeIfPresent(String.self, forKey: .query)
        rank = try container.decodeIfPresent(Int.self, forKey: .rank)
        score = try container.decodeIfPresent(Double.self, forKey: .score)
        candidate_type = try container.decodeIfPresent(String.self, forKey: .candidate_type)
        let decodedEvidenceClass = try container.decodeIfPresent(String.self, forKey: .evidence_class)
        if let decodedEvidenceClass, !AssertionEvidenceClass.isValid(decodedEvidenceClass) {
            throw DecodingError.dataCorruptedError(
                forKey: .evidence_class,
                in: container,
                debugDescription: "Invalid assertion evidence_class: \(decodedEvidenceClass)"
            )
        }
        evidence_class = decodedEvidenceClass
        source_sample_pts = try container.decodeIfPresent(Int.self, forKey: .source_sample_pts)
        source_timebase_num = try container.decodeIfPresent(Int.self, forKey: .source_timebase_num)
        source_timebase_den = try container.decodeIfPresent(Int.self, forKey: .source_timebase_den)
        try Self.validateTimebase(source_timebase_num, source_timebase_den,
                                  key: .source_timebase_num, description: "Invalid or unreduced source timebase: \(String(describing: source_timebase_num))/\(String(describing: source_timebase_den))", in: container)
        selected_stream_index = try container.decodeIfPresent(Int.self, forKey: .selected_stream_index)
        if let selected_stream_index, selected_stream_index < 0 {
            throw DecodingError.dataCorruptedError(
                forKey: .selected_stream_index,
                in: container,
                debugDescription: "Invalid negative selected_stream_index: \(selected_stream_index)"
            )
        }
        stream_attribution_state = try container.decodeIfPresent(String.self, forKey: .stream_attribution_state)
        occurrence_identity_state = try container.decodeIfPresent(String.self, forKey: .occurrence_identity_state)
        source_availability = try container.decodeIfPresent(String.self, forKey: .source_availability)
        preview_availability = try container.decodeIfPresent(String.self, forKey: .preview_availability)
        interval_availability = try container.decodeIfPresent(String.self, forKey: .interval_availability)
        interval_start_pts = try container.decodeIfPresent(Int.self, forKey: .interval_start_pts)
        interval_end_pts_exclusive = try container.decodeIfPresent(Int.self, forKey: .interval_end_pts_exclusive)
        try Self.validateInterval(interval_start_pts, interval_end_pts_exclusive, in: container)
        interval_timebase_num = try container.decodeIfPresent(Int.self, forKey: .interval_timebase_num)
        interval_timebase_den = try container.decodeIfPresent(Int.self, forKey: .interval_timebase_den)
        try Self.validateTimebase(interval_timebase_num, interval_timebase_den,
                                  key: .interval_timebase_num, description: "Invalid or unreduced interval timebase", in: container)
        interval_provenance = try container.decodeIfPresent(String.self, forKey: .interval_provenance)
        point_key = try container.decodeIfPresent(String.self, forKey: .point_key)
        has_dense_evidence = try container.decodeIfPresent(Bool.self, forKey: .has_dense_evidence)
        has_lexical_evidence = try container.decodeIfPresent(Bool.self, forKey: .has_lexical_evidence)
        dense_score = try container.decodeIfPresent(Double.self, forKey: .dense_score)
        exact_term_matches = try container.decodeIfPresent([String].self, forKey: .exact_term_matches)
        source_revision_id = try container.decodeIfPresent(String.self, forKey: .source_revision_id)
        occurrence_id = try container.decodeIfPresent(String.self, forKey: .occurrence_id)
        binding_eligible = try container.decodeIfPresent(Bool.self, forKey: .binding_eligible)
        location_kind = try container.decodeIfPresent(String.self, forKey: .location_kind)
    }

    var id: String { candidate_ref ?? point_key ?? "candidate-\(rank ?? 0)" }
    var playbackOwnerID: String { candidate_ref ?? id }

    var hasVerifiedSourceIdentity: Bool {
        !(occurrence_id ?? "").isEmpty
            && !(source_revision_id ?? "").isEmpty
            && occurrence_identity_state == "VERIFIED"
    }

    var hasVerifiedNativeSeekTiming: Bool {
        occurrence_identity_state == "VERIFIED"
            && stream_attribution_state == "VERIFIED"
            && (selected_stream_index ?? -1) >= 0
            && source_sample_pts != nil
            && TemporalContract.isValidReducedTimebase(source_timebase_num, source_timebase_den)
    }

    func mergingHybridMetadata(from searchHit: BridgeCandidate) -> BridgeCandidate {
        BridgeCandidate(
            candidate_ref: candidate_ref ?? searchHit.candidate_ref,
            source_revision_ref: source_revision_ref ?? searchHit.source_revision_ref,
            source_occurrence_ref: source_occurrence_ref ?? searchHit.source_occurrence_ref,
            query: query ?? searchHit.query,
            rank: rank ?? searchHit.rank,
            score: score ?? searchHit.score,
            candidate_type: candidate_type ?? searchHit.candidate_type,
            evidence_class: evidence_class ?? searchHit.evidence_class,
            source_sample_pts: source_sample_pts ?? searchHit.source_sample_pts,
            source_timebase_num: source_timebase_num ?? searchHit.source_timebase_num,
            source_timebase_den: source_timebase_den ?? searchHit.source_timebase_den,
            selected_stream_index: selected_stream_index ?? searchHit.selected_stream_index,
            stream_attribution_state: stream_attribution_state ?? searchHit.stream_attribution_state,
            occurrence_identity_state: occurrence_identity_state ?? searchHit.occurrence_identity_state,
            source_availability: source_availability ?? searchHit.source_availability,
            preview_availability: preview_availability ?? searchHit.preview_availability,
            interval_availability: interval_availability ?? searchHit.interval_availability,
            interval_start_pts: interval_start_pts ?? searchHit.interval_start_pts,
            interval_end_pts_exclusive: interval_end_pts_exclusive ?? searchHit.interval_end_pts_exclusive,
            interval_timebase_num: interval_timebase_num ?? searchHit.interval_timebase_num,
            interval_timebase_den: interval_timebase_den ?? searchHit.interval_timebase_den,
            interval_provenance: interval_provenance ?? searchHit.interval_provenance,
            point_key: point_key ?? searchHit.point_key,
            has_dense_evidence: has_dense_evidence ?? searchHit.has_dense_evidence,
            has_lexical_evidence: has_lexical_evidence ?? searchHit.has_lexical_evidence,
            dense_score: dense_score ?? searchHit.dense_score,
            exact_term_matches: exact_term_matches ?? searchHit.exact_term_matches,
            source_revision_id: source_revision_id ?? searchHit.source_revision_id,
            occurrence_id: occurrence_id ?? searchHit.occurrence_id,
            binding_eligible: binding_eligible ?? searchHit.binding_eligible,
            location_kind: location_kind ?? searchHit.location_kind
        )
    }

    var channelSummary: String? {
        guard let dense = has_dense_evidence, let lexical = has_lexical_evidence else { return nil }
        switch (dense, lexical) {
        case (true, true): return "Dense + Lexical (FTS5)"
        case (true, false): return "Dense only"
        case (false, true): return "Lexical only (FTS5)"
        case (false, false): return "No channel evidence"
        }
    }
}
