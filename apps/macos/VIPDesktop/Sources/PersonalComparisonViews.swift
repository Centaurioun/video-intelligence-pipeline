import AppKit
import AVKit
import SwiftUI

struct PersonalDiscoverInspectorView: View {
    let selectedHit: ManagedLibraryReply.Hit?
    let pinnedHit: ManagedLibraryReply.Hit?
    let generation: String?
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onFocus: () -> Void
    let onSelectHit: (String) -> Void
    let onTogglePin: (String) -> Void
    let onClearPin: () -> Void
    let onPreviewVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onPreviewHidden: (PersonalPreviewHiddenEvent) -> Void

    @State private var comparing = false

    private var hasPair: Bool {
        guard let selectedHit, let pinnedHit else { return false }
        return selectedHit.id != pinnedHit.id
    }

    private var comparison: some View {
        VStack {
            HStack {
                Text("Compare moments").font(.title2.bold())
                Spacer()
                Button("Done") { comparing = false }.keyboardShortcut(.cancelAction)
            }
            if let selectedHit, let pinnedHit {
                HStack(spacing: 20) {
                    comparisonImage(pinnedHit, title: "Pinned")
                    comparisonImage(selectedHit, title: "Selected")
                }
            }
        }
        .padding(24)
        .frame(minWidth: 720, idealWidth: 1000, minHeight: 420, idealHeight: 640)
    }

    private func comparisonImage(_ hit: ManagedLibraryReply.Hit, title: String) -> some View {
        let image = previewImages[hit.id]
        let state = PersonalPreviewCardState.resolved(
            hasCachedImage: image != nil,
            recordedState: previewStates[hit.id]
        )
        return VStack(alignment: .leading, spacing: 10) {
            Text(title).font(.headline)
            if let image {
                Image(nsImage: image).resizable().scaledToFit()
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                Text(state.accessibilityDescription)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            Text(hit.relative_path ?? "Indexed moment").lineLimit(1).truncationMode(.middle)
            Text(verbatim: hit.windowTiming).font(.caption.monospaced()).textSelection(.enabled)
        }
        .frame(maxWidth: .infinity)
        .personalPreviewLifecycle(
            hit: hit,
            hasCachedImage: image != nil,
            previewState: state,
            onVisible: onPreviewVisible,
            onHidden: onPreviewHidden
        )
    }

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Text("Inspector").font(.headline)
                    Spacer()
                    if hasPair {
                        Button("Compare", systemImage: "rectangle.split.2x1") { comparing = true }
                    }
                }
                .sheet(isPresented: $comparing) { comparison }
                .onChange(of: hasPair) { _, available in
                    if !available { comparing = false }
                }
                if let selectedHit {
                    HStack(alignment: .top, spacing: 10) {
                        selectedMomentColumn(for: selectedHit)
                        if let pinnedHit {
                            Divider()
                            pinnedComparisonCard(for: pinnedHit, isSameAsSelected: pinnedHit.id == selectedHit.id)
                        }
                    }
                } else {
                    Text("Select a search hit to inspect its cached preview and source timing.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
            }
            .padding(12)
        }
    }

    private func selectedMomentColumn(for hit: ManagedLibraryReply.Hit) -> some View {
        let isPinned = pinnedHit?.id == hit.id
        let image = previewImages[hit.id]
        let state = PersonalPreviewCardState.resolved(
            hasCachedImage: image != nil,
            recordedState: previewStates[hit.id]
        )
        return VStack(alignment: .leading, spacing: 6) {
            Text(hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Selected moment").lineLimit(2).truncationMode(.middle).font(.subheadline.weight(.medium))
            previewFrame(image: image, state: state, label: "Selected moment preview")
            HStack(spacing: 6) {
                Button("Focus", action: onFocus)
                    .controlSize(.small)
                    .accessibilityLabel("Open Focus view for selected moment")
                Button(isPinned ? "Unpin" : "Pin", systemImage: isPinned ? "pin.slash" : "pin") {
                    onTogglePin(hit.id)
                }
                .controlSize(.small)
                .accessibilityLabel(isPinned ? "Unpin moment from comparison" : "Pin moment for comparison")
                .accessibilityValue(isPinned ? "Pinned" : "Not pinned")
                .accessibilityAddTraits(isPinned ? .isSelected : [])
            }
            DisclosureGroup("Source details") {
                VStack(alignment: .leading, spacing: 6) {
                    Text("Occurrence \(hit.occurrence_id)")
                    Text("Generation \(generation ?? "Unavailable")")
                    Text(verbatim: hit.windowTiming)
                }
                .font(.caption.monospaced())
                .textSelection(.enabled)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .personalPreviewLifecycle(
            hit: hit,
            hasCachedImage: image != nil,
            previewState: state,
            onVisible: onPreviewVisible,
            onHidden: onPreviewHidden
        )
    }

    private func pinnedComparisonCard(for hit: ManagedLibraryReply.Hit, isSameAsSelected: Bool) -> some View {
        let image = previewImages[hit.id]
        let state = PersonalPreviewCardState.resolved(
            hasCachedImage: image != nil,
            recordedState: previewStates[hit.id]
        )
        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? hit.occurrence_id
        return VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 6) {
                Label("Pinned", systemImage: "pin.fill")
                    .font(.subheadline.weight(.medium))
                Spacer(minLength: 4)
                Button("Unpin", action: onClearPin)
                    .controlSize(.small)
                    .accessibilityLabel("Unpin comparison moment")
                    .accessibilityValue("Pinned")
            }
            previewFrame(image: image, state: state, label: "Pinned comparison preview")
            Text(sourceLabel)
                .font(.caption.weight(.medium))
                .lineLimit(1)
            Text(verbatim: hit.windowTiming)
                .font(.caption2.monospaced())
                .lineLimit(2)
            if isSameAsSelected {
                Text("Select another ranked moment to compare side by side.")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            } else {
                Button("Select pinned") { onSelectHit(hit.id) }
                    .controlSize(.small)
                    .accessibilityLabel("Select pinned moment")
            }
        }
        .padding(8)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.accentColor.opacity(0.08), in: RoundedRectangle(cornerRadius: 8))
        .accessibilityElement(children: .contain)
        .personalPreviewLifecycle(
            hit: hit,
            hasCachedImage: image != nil,
            previewState: state,
            onVisible: onPreviewVisible,
            onHidden: onPreviewHidden
        )
    }

    @ViewBuilder
    private func previewFrame(image: NSImage?, state: PersonalPreviewCardState, label: String) -> some View {
        if let image {
            Image(nsImage: image)
                .resizable()
                .scaledToFit()
                .frame(maxWidth: .infinity, maxHeight: 260)
                .clipShape(RoundedRectangle(cornerRadius: 6))
                .accessibilityLabel(label)
        } else {
            VStack(spacing: 4) {
                Image(systemName: state == .loading ? "hourglass" : "photo")
                    .foregroundStyle(.secondary)
                Text(state.accessibilityDescription)
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                    .multilineTextAlignment(.center)
                    .lineLimit(2)
            }
            .padding(6)
            .frame(maxWidth: .infinity, minHeight: 84, maxHeight: 260)
            .background(.quaternary, in: RoundedRectangle(cornerRadius: 6))
            .accessibilityLabel("\(label): \(state.accessibilityDescription)")
        }
    }
}

struct PersonalDiscoverPlayerRegion: View {
    let player: AVPlayer?
    let selectedHit: ManagedLibraryReply.Hit?
    let onPlaySelected: (ManagedLibraryReply.Hit) -> Void

    var body: some View {
        ZStack {
            if let player {
                VideoPlayer(player: player)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                VStack(spacing: 8) {
                    Image(systemName: "play.rectangle")
                        .font(.title2)
                        .foregroundStyle(.secondary)
                    Text("No active playback")
                        .font(.subheadline.weight(.medium))
                    Text("Select Play original on a moment to inspect source playback here.")
                        .font(.caption)
                        .foregroundStyle(.secondary)
                    if let selectedHit {
                        Button("Play selected moment", systemImage: "play.fill") {
                            onPlaySelected(selectedHit)
                        }
                        .controlSize(.small)
                    }
                }
                .padding(16)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 10))
                .overlay(
                    RoundedRectangle(cornerRadius: 10)
                        .stroke(Color.secondary.opacity(0.18), lineWidth: 1)
                )
                .accessibilityElement(children: .contain)
            }
        }
        .frame(maxWidth: .infinity)
        .frame(height: 320)
    }
}

struct PersonalFocusSheetView: View {
    let hits: [ManagedLibraryReply.Hit]
    let selectedHitID: String?
    @Binding var scope: ResearchFocusScope
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
    let onSelectHit: (String) -> Void
    let onPreviewVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onPreviewHidden: (PersonalPreviewHiddenEvent) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onClose: () -> Void
    @FocusState private var focusedSampleID: String?

    private var selectedHit: ManagedLibraryReply.Hit? {
        guard let selectedHitID else { return nil }
        return hits.first { $0.id == selectedHitID }
    }

    private var focusItems: [ManagedLibraryReply.Hit] {
        ResearchResultProjection.focusItems(hits: hits, selectedHit: selectedHit, scope: scope)
    }

    private var selectedIndex: Int {
        guard let selectedHitID else { return 0 }
        return focusItems.firstIndex(where: { $0.id == selectedHitID }) ?? 0
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            headerBar
            if let hit = selectedHit {
                selectedPreviewSection(for: hit)
                navigationControls(for: hit)
                thumbnailStrip(selectedHit: hit)
                Button("Play original", systemImage: "play.fill") {
                    onPlay(hit)
                }
            } else {
                Text("Cached visual unavailable.")
                    .foregroundStyle(.secondary)
            }
        }
        .padding(24)
        .frame(minWidth: 560, minHeight: 380)
        .onChange(of: selectedHitID) { _, _ in
            announceCurrentFocusItem()
        }
        .onChange(of: scope) { _, _ in
            announceCurrentFocusItem()
        }
    }

    private var headerBar: some View {
        HStack(spacing: 12) {
            Text("Focus").font(.title2)
            Picker("Focus scope", selection: $scope) {
                ForEach(ResearchFocusScope.allCases) { option in
                    Text(option.rawValue).tag(option)
                }
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .frame(maxWidth: 280)
            .accessibilityLabel("Focus navigation scope")
            .accessibilityValue(scope.rawValue)
            Spacer()
            Button("Back to results", action: onClose)
                .keyboardShortcut(.cancelAction)
        }
    }

    private func selectedPreviewSection(for hit: ManagedLibraryReply.Hit) -> some View {
        let image = previewImages[hit.id]
        let state = PersonalPreviewCardState.resolved(
            hasCachedImage: image != nil,
            recordedState: previewStates[hit.id]
        )
        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
        return VStack(alignment: .leading, spacing: 8) {
            if let image {
                Image(nsImage: image)
                    .resizable()
                    .scaledToFit()
                    .frame(maxWidth: .infinity, maxHeight: 430)
                    .accessibilityLabel("Selected cached candidate sample for \(sourceLabel)")
            } else {
                Text(state.accessibilityDescription)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, minHeight: 180)
                    .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                    .accessibilityLabel("\(sourceLabel): \(state.accessibilityDescription)")
            }
            Text("\(sourceLabel) · \(scope == .sameOccurrence ? "candidate-local indexed samples" : "ranked search results")")
                .font(.subheadline.weight(.medium))
            Text(verbatim: hit.windowTiming)
                .font(.caption.monospaced())
        }
        .personalPreviewLifecycle(
            hit: hit,
            hasCachedImage: image != nil,
            previewState: state,
            onVisible: onPreviewVisible,
            onHidden: onPreviewHidden
        )
    }

    @ViewBuilder
    private func navigationControls(for hit: ManagedLibraryReply.Hit) -> some View {
        let items = focusItems
        if items.isEmpty {
            Text(scope == .sameOccurrence
                 ? "Chronological sample order unavailable."
                 : "No ranked results available.")
                .font(.caption)
                .foregroundStyle(.secondary)
        } else {
            let previousHit = ResearchResultProjection.steppedHit(in: items, currentHitID: hit.id, delta: -1)
            let nextHit = ResearchResultProjection.steppedHit(in: items, currentHitID: hit.id, delta: 1)
            let canGoPrevious = previousHit != nil && previousHit?.id != hit.id
            let canGoNext = nextHit != nil && nextHit?.id != hit.id
            let previousTitle = scope == .sameOccurrence ? "Previous sample" : "Previous result"
            let nextTitle = scope == .sameOccurrence ? "Next sample" : "Next result"
            HStack(spacing: 10) {
                Button(previousTitle) {
                    if let target = previousHit, target.id != hit.id {
                        selectAndEnqueue(target)
                    }
                }
                .disabled(!canGoPrevious)
                .keyboardShortcut(.leftArrow, modifiers: [])
                .accessibilityLabel(previousTitle)
                .accessibilityValue("\(selectedIndex + 1) of \(items.count)")

                Button(nextTitle) {
                    if let target = nextHit, target.id != hit.id {
                        selectAndEnqueue(target)
                    }
                }
                .disabled(!canGoNext)
                .keyboardShortcut(.rightArrow, modifiers: [])
                .accessibilityLabel(nextTitle)
                .accessibilityValue("\(selectedIndex + 1) of \(items.count)")

                Text(statusCounterText(for: hit, count: items.count))
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
        }
    }

    @ViewBuilder
    private func thumbnailStrip(selectedHit: ManagedLibraryReply.Hit) -> some View {
        let items = focusItems
        if !items.isEmpty {
            ScrollView(.horizontal) {
                LazyHStack(alignment: .top, spacing: 10) {
                    ForEach(items) { sample in
                        let image = previewImages[sample.id]
                        let state = PersonalPreviewCardState.resolved(
                            hasCachedImage: image != nil,
                            recordedState: previewStates[sample.id]
                        )
                        let label = sample.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? sample.occurrence_id
                        Button { selectAndEnqueue(sample) } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                if let image {
                                    Image(nsImage: image)
                                        .resizable()
                                        .scaledToFit()
                                        .frame(width: 150, height: 86)
                                } else {
                                    Text(state.accessibilityDescription)
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                        .frame(width: 150, height: 86)
                                        .background(.quaternary, in: RoundedRectangle(cornerRadius: 5))
                                }
                                Text(verbatim: sample.windowTiming)
                                    .font(.caption2.monospaced())
                                    .lineLimit(2)
                            }
                            .padding(4)
                        }
                        .buttonStyle(.plain)
                        .personalSelectableSurface(
                            isSelected: sample.id == selectedHit.id,
                            focusValue: sample.id,
                            focused: $focusedSampleID,
                            cornerRadius: 7,
                            badgeStyle: .inlineTrailing,
                            unselectedFill: .clear,
                            selectedFill: Color.accentColor.opacity(0.16)
                        )
                        .accessibilityLabel("Select \(label) at PTS \(sample.start_pts)")
                        .accessibilityAddTraits(sample.id == selectedHit.id ? .isSelected : [])
                        .personalPreviewLifecycle(
                            hit: sample,
                            hasCachedImage: image != nil,
                            previewState: state,
                            onVisible: onPreviewVisible,
                            onHidden: onPreviewHidden
                        )
                    }
                }
                .padding(.vertical, 4)
            }
            .frame(height: 124)
        }
    }

    private func selectAndEnqueue(_ hit: ManagedLibraryReply.Hit) {
        onSelectHit(hit.id)
    }

    private func statusCounterText(for hit: ManagedLibraryReply.Hit, count: Int) -> String {
        if scope == .sameOccurrence && hit.stream_index == nil {
            return "Sample stream identity unavailable"
        }
        let prefix = scope == .sameOccurrence ? "Candidate-local samples" : "All ranked results"
        return "\(prefix) · selected \(selectedIndex + 1) of \(count)"
    }

    private func announceCurrentFocusItem() {
        let items = focusItems
        guard let hit = selectedHit,
              let index = items.firstIndex(where: { $0.id == hit.id }) else { return }
        let message = ResearchResultProjection.focusAnnouncement(
            for: hit,
            index: index,
            count: items.count,
            scope: scope
        )
        AccessibilityNotification.Announcement(message).post()
    }
}
