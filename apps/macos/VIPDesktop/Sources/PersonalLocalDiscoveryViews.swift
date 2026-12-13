import AVKit
import SwiftUI

struct PersonalLocalDiscoveryView: View {
    @ObservedObject var model: PersonalLocalDiscoveryModel
    let client: PersonalLocalDiscoveryClient

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Personal Local Discovery")
                .font(.title2.weight(.semibold))
            HStack {
                TextField("Describe a moment", text: $model.query)
                    .textFieldStyle(.roundedBorder)
                    .onSubmit { Task { await model.search(using: client) } }
                Stepper("Top \(model.topK)", value: $model.topK, in: 1...100)
                    .fixedSize()
                Button("Search", systemImage: "magnifyingglass") {
                    Task { await model.search(using: client) }
                }
                .disabled(model.isWorking)
            }
            Text(model.status)
                .font(.caption)
                .foregroundStyle(.secondary)
                .textSelection(.enabled)
            List(model.hits) { hit in
                VStack(alignment: .leading, spacing: 5) {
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
                    Text("Source \(hit.source_sha256.prefix(12))… · source revision \(hit.uniqueOccurrenceBinding?.source_revision_id ?? "AMBIGUOUS") · \(hit.evidence_class)")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                    Text("Playback: \(hit.playback_state)")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                    if hit.binding_eligible && hit.uniqueOccurrenceBinding != nil {
                        Button("Play original source", systemImage: "play.rectangle") {
                            Task { await model.playOriginalSource(for: hit, using: client) }
                        }
                    } else if !hit.binding_eligible {
                        Text("Original playback unavailable: source binding is not eligible.")
                            .font(.caption2).foregroundStyle(.secondary)
                    } else {
                        Text("Original playback unavailable: source identity is ambiguous.")
                            .font(.caption2).foregroundStyle(.secondary)
                    }
                }
                .padding(.vertical, 4)
            }
            .overlay {
                if model.hits.isEmpty {
                    ContentUnavailableView("No results", systemImage: "film", description: Text(model.status))
                }
            }
            if let player = model.player {
                VideoPlayer(player: player)
                    .frame(height: 260)
                Text(model.playbackStatus)
                    .font(.caption).foregroundStyle(.secondary).textSelection(.enabled)
            } else {
                Text(model.playbackStatus)
                    .font(.caption).foregroundStyle(.secondary).textSelection(.enabled)
            }
        }
        .padding(24)
    }
}
