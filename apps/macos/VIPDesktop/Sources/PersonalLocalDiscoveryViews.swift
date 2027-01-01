import AVKit
import SwiftUI

struct PersonalLocalHitPresentation: View {
    let hit: PersonalLocalSearchHit
    let display: WorkspaceDisplay
    let image: CGImage?
    let isSelected: Bool
    let isWorking: Bool
    let onSelect: () -> Void
    @FocusState private var focusedControl: Bool?

    var body: some View {
        Button(action: onSelect) {
            VStack(alignment: .leading, spacing: 8) {
                if let image {
                    Image(decorative: image, scale: 1).resizable().scaledToFit()
                        .frame(maxWidth: .infinity, maxHeight: 150)
                        .accessibilityLabel("Cached visual bound to this source window")
                } else {
                    Label("Window visual unavailable", systemImage: "photo")
                        .font(.caption).foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, minHeight: display == .cards ? 72 : 32)
                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                }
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
                Text("Source \(hit.source_sha256.prefix(12))… · revision \(hit.source_revision_id) · \(hit.evidence_class)")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                if display == .cards {
                    Label("Source evidence · playback rechecks exact occurrence and revision", systemImage: "checkmark.seal")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(display == .cards ? 10 : 4)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: 10,
            badgeStyle: .topTrailing,
            unselectedFill: .clear,
            selectedFill: Color.accentColor.opacity(0.12)
        )
        .disabled(isWorking)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

struct PersonalLocalHitDetailPanel: View {
    let hit: PersonalLocalSearchHit
    let selectedImage: CGImage?
    let samples: [MediaSample]
    let selectedSampleIndex: Int
    let onSelectSample: (Int) -> Void
    let playbackStatus: String
    let player: AVPlayer?
    let playerIsOwned: Bool
    let isWorking: Bool
    let hasSelectedCollection: Bool
    let canSaveWindow: Bool
    let onSaveWindow: () -> Void
    let onPlay: () -> Void

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Label("VIDEO_WINDOW · \(hit.evidence_class)", systemImage: "film")
                    .font(.title3.weight(.semibold))
                if let selectedImage {
                    Image(decorative: selectedImage, scale: 1).resizable().scaledToFit()
                        .frame(maxWidth: 960, maxHeight: 520)
                        .accessibilityLabel("Selected cached sample; source-native timing shown below")
                } else {
                    ContentUnavailableView("Selected visual unavailable", systemImage: "photo")
                        .frame(height: 120)
                }
                if !samples.isEmpty {
                    HStack {
                        Button("Previous sample", systemImage: "chevron.left") {
                            onSelectSample(max(0, selectedSampleIndex - 1))
                        }.disabled(selectedSampleIndex <= 0 || isWorking)
                        let currentSample = samples[min(selectedSampleIndex, samples.count - 1)]
                        Text(verbatim: "Sample \(selectedSampleIndex + 1) of \(samples.count) · \(SourceTimingFormatting.sampleTiming(pts: currentSample.pts, timebaseNumerator: currentSample.timebaseNum, timebaseDenominator: currentSample.timebaseDen, includeTimebaseLabel: false))")
                            .font(.caption).foregroundStyle(.secondary)
                        Button("Next sample", systemImage: "chevron.right") {
                            onSelectSample(min(samples.count - 1, selectedSampleIndex + 1))
                        }.disabled(selectedSampleIndex >= samples.count - 1 || isWorking)
                    }
                } else {
                    Text("Ordered samples unavailable for this window.")
                        .font(.caption).foregroundStyle(.secondary)
                }
                LabeledContent("Score", value: String(format: "%.4f", hit.score))
                LabeledContent("Source timing", value: hit.timingSummary)
                LabeledContent("Source SHA-256", value: hit.source_sha256)
                LabeledContent("Occurrence", value: hit.occurrence_id)
                LabeledContent("Source revision", value: hit.source_revision_id)
                LabeledContent("Binding eligible", value: hit.binding_eligible ? "true" : "false")
                LabeledContent("Generation / revision", value: "\(hit.generation_id) / \(hit.revision_id)")
                LabeledContent("Window fingerprint", value: hit.window_fingerprint)
                Text("Search results are evidence. Playback independently resolves the exact occurrence and source revision.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                if hasSelectedCollection {
                    Button("Save VIDEO_WINDOW to selected collection", systemImage: "bookmark", action: onSaveWindow)
                        .disabled(isWorking || !canSaveWindow)
                }
                Button("Play original source", systemImage: "play.fill", action: onPlay)
                    .disabled(isWorking || !hit.binding_eligible || hit.uniqueOccurrenceBinding == nil)
                Text(playbackStatus)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .textSelection(.enabled)
                if playerIsOwned, let player {
                    VideoPlayer(player: player)
                        .frame(minHeight: 220)
                }
            }
            .padding(24)
        }
    }
}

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
                    Text("Occurrence \(hit.occurrence_id) · source \(hit.source_sha256.prefix(12))… · revision \(hit.source_revision_id) · \(hit.evidence_class)")
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                    if hit.evidence_class == "MATCHED" {
                        Text("Relevance evidence only; playback requires verified source identity.")
                            .font(.caption2)
                            .foregroundStyle(.secondary)
                    }
                    if hit.uniqueOccurrenceBinding != nil {
                        Button("Play original source", systemImage: "play.rectangle") {
                            Task { await model.playOriginalSource(for: hit, using: client) }
                        }
                        .disabled(model.isWorking)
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
        .onDisappear { model.stopPlayback() }
    }
}
