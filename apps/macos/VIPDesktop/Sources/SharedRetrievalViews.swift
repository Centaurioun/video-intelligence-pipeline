import SwiftUI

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

struct BridgeVideoHit: Decodable, Identifiable {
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

    var id: String { "\(window_fingerprint)-\(rank)" }

    var channelSummary: String {
        "VIDEO_WINDOW · \(evidence_class) · binding_eligible=\(binding_eligible ? "true" : "false")"
    }

    var timingSummary: String {
        "PTS \(start_pts)..<\(end_pts_exclusive) · \(timebase_num)/\(timebase_den) s · stream \(stream_index)"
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

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Label("VIDEO_WINDOW", systemImage: "film")
                    .font(.title3.weight(.semibold))
                LabeledContent("Score", value: String(format: "%.4f", hit.score))
                LabeledContent("Source timing", value: hit.timingSummary)
                LabeledContent("Evidence class", value: hit.evidence_class)
                LabeledContent("Binding eligible", value: hit.binding_eligible ? "true" : "false")
                LabeledContent("Generation", value: hit.generation_id)
                LabeledContent("Revision", value: hit.revision_id)
                LabeledContent("Window fingerprint", value: hit.window_fingerprint)
                Divider()
                Label(
                    "Playback, preview, similarity, and collection actions are unavailable for VIDEO_WINDOW results.",
                    systemImage: "lock.slash"
                )
                .font(.caption)
                .foregroundStyle(.secondary)
            }
            .padding(24)
        }
    }
}
