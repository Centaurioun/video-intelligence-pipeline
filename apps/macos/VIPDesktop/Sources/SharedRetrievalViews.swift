import SwiftUI
import AVKit
import AppKit

enum RetrievalMode: String, CaseIterable, Identifiable {
    case dense = "Dense"
    case hybrid = "Hybrid"
    case video = "Video"

    var id: String { rawValue }
}

struct BridgeTerminology: Decodable {
    let lookup_key: String?
    let canonical_terms: [String]?
    let status: String?
}

struct BridgeVideoOccurrenceBinding: Decodable, Equatable {
    let occurrence_id: String
    let source_revision_id: String
}

struct BridgeVideoHit: Decodable, Identifiable, Equatable {
    let rank: Int
    let score: Double
    let representation_kind: String
    let generation_id: String
    let revision_id: String
    let video_space_id: String
    let vector_row_id: Int
    let expected_ordinal: Int
    let window_fingerprint: String
    let source_sha256: String
    let stream_index: Int
    let start_pts: Int
    let end_pts_exclusive: Int
    let timebase_num: Int
    let timebase_den: Int
    let evidence_class: String
    let binding_eligible: Bool
    let occurrence_id: String?
    let source_revision_id: String?
    let occurrence_bindings: [BridgeVideoOccurrenceBinding]?

    private enum CodingKeys: String, CodingKey {
        case rank, score, representation_kind, generation_id, revision_id, video_space_id
        case vector_row_id, row_id, expected_ordinal, window_fingerprint, source_sha256
        case stream_index, start_pts, end_pts_exclusive, timebase_num, timebase_den
        case evidence_class, binding_eligible, occurrence_id, source_revision_id, occurrence_bindings
    }

    init(
        rank: Int, score: Double, representation_kind: String, generation_id: String, revision_id: String,
        video_space_id: String, vector_row_id: Int, expected_ordinal: Int, window_fingerprint: String,
        source_sha256: String, stream_index: Int, start_pts: Int, end_pts_exclusive: Int,
        timebase_num: Int, timebase_den: Int, evidence_class: String, binding_eligible: Bool,
        occurrence_id: String?, source_revision_id: String?,
        occurrence_bindings: [BridgeVideoOccurrenceBinding]?
    ) {
        self.rank = rank
        self.score = score
        self.representation_kind = representation_kind
        self.generation_id = generation_id
        self.revision_id = revision_id
        self.video_space_id = video_space_id
        self.vector_row_id = vector_row_id
        self.expected_ordinal = expected_ordinal
        self.window_fingerprint = window_fingerprint
        self.source_sha256 = source_sha256
        self.stream_index = stream_index
        self.start_pts = start_pts
        self.end_pts_exclusive = end_pts_exclusive
        self.timebase_num = timebase_num
        self.timebase_den = timebase_den
        self.evidence_class = evidence_class
        self.binding_eligible = binding_eligible
        self.occurrence_id = occurrence_id
        self.source_revision_id = source_revision_id
        self.occurrence_bindings = occurrence_bindings
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        rank = try container.decode(Int.self, forKey: .rank)
        score = try container.decode(Double.self, forKey: .score)
        representation_kind = try container.decodeIfPresent(String.self, forKey: .representation_kind) ?? "VIDEO_WINDOW"
        generation_id = try container.decodeIfPresent(String.self, forKey: .generation_id) ?? ""
        revision_id = try container.decodeIfPresent(String.self, forKey: .revision_id) ?? ""
        video_space_id = try container.decodeIfPresent(String.self, forKey: .video_space_id) ?? ""
        if let rowID = try container.decodeIfPresent(Int.self, forKey: .vector_row_id) {
            vector_row_id = rowID
        } else {
            vector_row_id = try container.decodeIfPresent(Int.self, forKey: .row_id) ?? 0
        }
        expected_ordinal = try container.decodeIfPresent(Int.self, forKey: .expected_ordinal) ?? 0
        window_fingerprint = try container.decode(String.self, forKey: .window_fingerprint)
        source_sha256 = try container.decode(String.self, forKey: .source_sha256)
        stream_index = try container.decode(Int.self, forKey: .stream_index)
        guard stream_index >= 0 else {
            throw DecodingError.dataCorruptedError(
                forKey: .stream_index,
                in: container,
                debugDescription: "Invalid negative stream_index: \(stream_index)"
            )
        }
        start_pts = try container.decode(Int.self, forKey: .start_pts)
        end_pts_exclusive = try container.decode(Int.self, forKey: .end_pts_exclusive)
        guard end_pts_exclusive > start_pts else {
            throw DecodingError.dataCorruptedError(
                forKey: .end_pts_exclusive,
                in: container,
                debugDescription: "Invalid PTS interval: end_pts_exclusive (\(end_pts_exclusive)) <= start_pts (\(start_pts))"
            )
        }
        timebase_num = try container.decode(Int.self, forKey: .timebase_num)
        timebase_den = try container.decode(Int.self, forKey: .timebase_den)
        guard TemporalContract.isValidReducedTimebase(Int64(timebase_num), Int64(timebase_den)) else {
            throw DecodingError.dataCorruptedError(
                forKey: .timebase_num,
                in: container,
                debugDescription: "Invalid or unreduced timebase: \(timebase_num)/\(timebase_den)"
            )
        }
        let decodedEvidenceClass = try container.decode(String.self, forKey: .evidence_class)
        guard AssertionEvidenceClass.isValid(decodedEvidenceClass) else {
            throw DecodingError.dataCorruptedError(
                forKey: .evidence_class,
                in: container,
                debugDescription: "Invalid assertion evidence_class: \(decodedEvidenceClass)"
            )
        }
        evidence_class = decodedEvidenceClass
        let bindings = try container.decodeIfPresent([BridgeVideoOccurrenceBinding].self, forKey: .occurrence_bindings)
        occurrence_bindings = bindings
        let directOccurrence = try container.decodeIfPresent(String.self, forKey: .occurrence_id)
        let directRevision = try container.decodeIfPresent(String.self, forKey: .source_revision_id)
        if let directOccurrence, let directRevision {
            occurrence_id = directOccurrence
            source_revision_id = directRevision
        } else if let bindings, bindings.count == 1 {
            occurrence_id = bindings[0].occurrence_id
            source_revision_id = bindings[0].source_revision_id
        } else {
            occurrence_id = directOccurrence
            source_revision_id = directRevision
        }
        binding_eligible = try container.decodeIfPresent(Bool.self, forKey: .binding_eligible)
            ?? (bindings?.count == 1)
    }

    func withProvenanceDefaults(generationID: String?, revisionID: String?, videoSpaceID: String?) -> BridgeVideoHit {
        BridgeVideoHit(
            rank: rank,
            score: score,
            representation_kind: representation_kind,
            generation_id: generation_id.isEmpty ? (generationID ?? "") : generation_id,
            revision_id: revision_id.isEmpty ? (revisionID ?? "") : revision_id,
            video_space_id: video_space_id.isEmpty ? (videoSpaceID ?? "") : video_space_id,
            vector_row_id: vector_row_id,
            expected_ordinal: expected_ordinal,
            window_fingerprint: window_fingerprint,
            source_sha256: source_sha256,
            stream_index: stream_index,
            start_pts: start_pts,
            end_pts_exclusive: end_pts_exclusive,
            timebase_num: timebase_num,
            timebase_den: timebase_den,
            evidence_class: evidence_class,
            binding_eligible: binding_eligible,
            occurrence_id: occurrence_id,
            source_revision_id: source_revision_id,
            occurrence_bindings: occurrence_bindings
        )
    }

    var id: String { "\(window_fingerprint)-\(rank)" }

    var channelSummary: String {
        "VIDEO_WINDOW · \(evidence_class) · binding_eligible=\(binding_eligible ? "true" : "false")"
    }

    var timingSummary: String {
        "PTS \(start_pts)..<\(end_pts_exclusive) · \(timebase_num)/\(timebase_den) s · stream \(stream_index)"
    }

    var canRequestOriginalPlayback: Bool {
        binding_eligible && !(occurrence_id ?? "").isEmpty && !(source_revision_id ?? "").isEmpty
    }
}

struct HybridMetadataBanner: View {
    let representationKind: String
    let lexicalState: String?
    let terminology: BridgeTerminology?

    var body: some View {
        HStack(spacing: 10) {
            Text(representationKind)
                .font(.caption.weight(.semibold))
                .padding(.horizontal, 8)
                .padding(.vertical, 3)
                .background(.quaternary, in: Capsule())
            if let lexicalState {
                Text("Lexical: \(lexicalState)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            if let term = terminology, let status = term.status {
                let terms = (term.canonical_terms ?? []).joined(separator: ", ")
                Text(terms.isEmpty ? "Terminology: \(status)" : "Terminology (\(status)): \(terms)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .lineLimit(1)
            }
            Spacer()
            Text("Matched retrieval evidence · Exact editing boundaries not established")
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .padding(.horizontal, 18)
        .padding(.vertical, 8)
    }
}

struct VideoHitRow: View {
    let hit: BridgeVideoHit

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text("#\(hit.rank) · VIDEO_WINDOW")
                    .font(.headline)
                Spacer()
                Text(String(format: "%.3f", hit.score))
                    .font(.caption.monospacedDigit())
                    .foregroundStyle(.secondary)
            }
            Text(hit.timingSummary)
                .font(.caption)
                .foregroundStyle(.secondary)
            Text(hit.channelSummary)
                .font(.caption2)
                .foregroundStyle(.secondary)
        }
        .padding(.vertical, 4)
    }
}

struct VideoHitDetailPanel: View {
    let hit: BridgeVideoHit
    var previewImage: NSImage? = nil
    var previewStatusText: String? = nil
    var playbackStatus: String? = nil
    var player: AVPlayer? = nil
    var playerIsOwned: Bool = false
    var isWorking: Bool = false
    var hasSelectedCollection: Bool = false
    var canSaveWindow: Bool = false
    var onLoadPreview: ((String) -> Void)? = nil
    var onSaveWindow: (() -> Void)? = nil
    var onPlay: (() -> Void)? = nil

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Label("VIDEO_WINDOW", systemImage: "film")
                    .font(.title3.weight(.semibold))
                if let previewImage {
                    Image(nsImage: previewImage)
                        .resizable()
                        .scaledToFit()
                        .frame(maxWidth: 480, maxHeight: 240)
                        .accessibilityLabel("Cached visual preview for VIDEO_WINDOW; requested visual offsets are not native media timing")
                } else if hit.canRequestOriginalPlayback {
                    Label("VIDEO_WINDOW preview unavailable", systemImage: "lock.slash")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, minHeight: 72)
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                }
                if let previewStatusText, !previewStatusText.isEmpty {
                    Text(previewStatusText)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                if hit.canRequestOriginalPlayback, let onLoadPreview {
                    HStack(spacing: 8) {
                        Button("Load cached contact sheet") { onLoadPreview("CONTACT_SHEET") }
                            .disabled(isWorking)
                        Button("Load cached filmstrip") { onLoadPreview("FILMSTRIP") }
                            .disabled(isWorking)
                    }
                }
                LabeledContent("Score", value: String(format: "%.4f", hit.score))
                LabeledContent("Source timing", value: hit.timingSummary)
                LabeledContent("Evidence class", value: hit.evidence_class)
                LabeledContent("Binding eligible", value: hit.binding_eligible ? "true" : "false")
                LabeledContent("Generation", value: hit.generation_id)
                LabeledContent("Revision", value: hit.revision_id)
                LabeledContent("Window fingerprint", value: hit.window_fingerprint)
                Divider()
                if hit.canRequestOriginalPlayback {
                    if hasSelectedCollection, let onSaveWindow {
                        Button("Save VIDEO_WINDOW to selected collection", systemImage: "bookmark", action: onSaveWindow)
                            .disabled(isWorking || !canSaveWindow)
                    } else if onSaveWindow != nil {
                        Text("Select or create a collection in Collections to save this VIDEO_WINDOW.")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    if let onPlay {
                        Button("Play & Seek Original Source", systemImage: "play.circle", action: onPlay)
                            .disabled(isWorking)
                        if let playbackStatus {
                            Text(playbackStatus)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        if playerIsOwned, let player {
                            NativePlayerView(player: player)
                                .frame(minHeight: 240)
                        }
                    }
                } else {
                    Label(
                        "Playback, preview, similarity, and collection actions are unavailable for VIDEO_WINDOW results.",
                        systemImage: "lock.slash"
                    )
                    .font(.caption)
                    .foregroundStyle(.secondary)
                }
            }
            .padding(24)
        }
    }
}
