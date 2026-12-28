import AppKit
import SwiftUI

enum ComparisonSteppingScope: String, CaseIterable, Identifiable, Equatable, Sendable {
    case allRanked = "All ranked hits"
    case sameOccurrence = "Same source"

    var id: Self { self }
}

enum MomentComparisonStepping {
    static func candidates(
        from hits: [ManagedLibraryReply.Hit],
        anchor: ManagedLibraryReply.Hit?,
        scope: ComparisonSteppingScope
    ) -> [ManagedLibraryReply.Hit] {
        switch scope {
        case .allRanked:
            return hits
        case .sameOccurrence:
            guard let anchor else { return [] }
            return ResearchResultProjection.orderedCandidateLocalSamples(
                hits,
                selectedOccurrenceID: anchor.occurrence_id,
                selectedStreamIndex: anchor.stream_index
            )
        }
    }

    static func steppedHit(
        in candidates: [ManagedLibraryReply.Hit],
        currentID: String?,
        delta: Int
    ) -> ManagedLibraryReply.Hit? {
        guard !candidates.isEmpty else { return nil }
        let currentIndex = currentID.flatMap { id in candidates.firstIndex(where: { $0.id == id }) } ?? 0
        guard let nextIndex = ResearchFocusPresentation.steppedSampleIndex(
            current: currentIndex,
            delta: delta,
            count: candidates.count
        ), nextIndex != currentIndex else {
            return nil
        }
        return candidates[nextIndex]
    }
}

struct MomentComparisonDiff: Equatable, Sendable {
    enum SourceRelation: Equatable, Sendable {
        case sameSourceAndStream(streamIndex: Int)
        case sameSourceDifferentStream(primaryStream: Int, secondaryStream: Int)
        case sameSourceStreamUnavailable
        case differentSources
    }

    enum TimingOffset: Equatable, Sendable {
        case sameTimebasePTS(deltaPTS: Int64, timebaseNum: Int64, timebaseDen: Int64)
        case crossTimebaseSeconds(deltaSeconds: Double)
        case unavailable
    }

    let sourceRelation: SourceRelation
    let scoreDelta: Double?
    let timingOffset: TimingOffset

    init(primary: ManagedLibraryReply.Hit, secondary: ManagedLibraryReply.Hit) {
        self.sourceRelation = Self.resolveSourceRelation(primary: primary, secondary: secondary)
        let rawScoreDelta = secondary.score - primary.score
        self.scoreDelta = rawScoreDelta.isFinite ? rawScoreDelta : nil
        self.timingOffset = Self.resolveTimingOffset(primary: primary, secondary: secondary)
    }

    var sourceRelationBadge: String {
        switch sourceRelation {
        case .sameSourceAndStream(let streamIndex):
            "Same source · stream \(streamIndex)"
        case .sameSourceDifferentStream(let primaryStream, let secondaryStream):
            "Same source · streams \(primaryStream) vs \(secondaryStream)"
        case .sameSourceStreamUnavailable:
            "Same source · stream unavailable"
        case .differentSources:
            "Different sources"
        }
    }

    var scoreDeltaBadge: String {
        guard let scoreDelta else { return "Score Δ unavailable" }
        return String(format: "Score Δ %+.3f (B − A)", scoreDelta)
    }

    var timingOffsetBadge: String? {
        switch timingOffset {
        case .sameTimebasePTS(let deltaPTS, let num, let den):
            let sign = deltaPTS >= 0 ? "+" : ""
            let seconds = Double(deltaPTS) * Double(num) / Double(den)
            let formattedSeconds = String(format: "%+.2f s", seconds)
            return "PTS Δ \(sign)\(deltaPTS) @ \(num)/\(den) (\(formattedSeconds))"
        case .crossTimebaseSeconds(let deltaSeconds):
            return String(format: "Window offset %+.2f s", deltaSeconds)
        case .unavailable:
            if case .differentSources = sourceRelation { return nil }
            return "PTS offset unavailable"
        }
    }

    var accessibilitySummary: String {
        var parts = [sourceRelationBadge, scoreDeltaBadge]
        if let timingOffsetBadge { parts.append(timingOffsetBadge) }
        return parts.joined(separator: ", ")
    }

    private static func resolveSourceRelation(
        primary: ManagedLibraryReply.Hit,
        secondary: ManagedLibraryReply.Hit
    ) -> SourceRelation {
        guard primary.occurrence_id == secondary.occurrence_id else { return .differentSources }
        guard let primaryStream = primary.stream_index,
              let secondaryStream = secondary.stream_index else {
            return .sameSourceStreamUnavailable
        }
        return primaryStream == secondaryStream
            ? .sameSourceAndStream(streamIndex: primaryStream)
            : .sameSourceDifferentStream(primaryStream: primaryStream, secondaryStream: secondaryStream)
    }

    private static func resolveTimingOffset(
        primary: ManagedLibraryReply.Hit,
        secondary: ManagedLibraryReply.Hit
    ) -> TimingOffset {
        guard primary.occurrence_id == secondary.occurrence_id,
              primary.timebase_num > 0, primary.timebase_den > 0,
              secondary.timebase_num > 0, secondary.timebase_den > 0 else {
            return .unavailable
        }
        if primary.timebase_num == secondary.timebase_num && primary.timebase_den == secondary.timebase_den {
            let (deltaPTS, overflow) = secondary.start_pts.subtractingReportingOverflow(primary.start_pts)
            guard !overflow else { return .unavailable }
            return .sameTimebasePTS(
                deltaPTS: deltaPTS,
                timebaseNum: primary.timebase_num,
                timebaseDen: primary.timebase_den
            )
        }
        let primarySec = Double(primary.start_pts) * Double(primary.timebase_num) / Double(primary.timebase_den)
        let secondarySec = Double(secondary.start_pts) * Double(secondary.timebase_num) / Double(secondary.timebase_den)
        let delta = secondarySec - primarySec
        return delta.isFinite ? .crossTimebaseSeconds(deltaSeconds: delta) : .unavailable
    }
}

func effectivePreviewCardState(
    image: NSImage?,
    rawState: PersonalPreviewCardState?
) -> PersonalPreviewCardState {
    if image != nil { return .available }
    guard let rawState else { return .notRequested }
    return rawState == .available ? .notRequested : rawState
}

@MainActor
struct HitComparisonControl {
    let assignedSlot: ComparisonSlot?
    let onAssign: (ComparisonSlot) -> Void
}

@MainActor
struct ResultsComparisonConfig {
    let pair: ComparisonPair
    let onAssign: (ManagedLibraryReply.Hit, ComparisonSlot) -> Void

    func control(for hit: ManagedLibraryReply.Hit) -> HitComparisonControl {
        HitComparisonControl(
            assignedSlot: pair.slot(for: DiscoveryHitID(hit)),
            onAssign: { slot in onAssign(hit, slot) }
        )
    }
}

@MainActor
struct MomentComparisonContext {
    let pair: ComparisonPair
    let hits: [ManagedLibraryReply.Hit]
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]

    func hit(for slot: ComparisonSlot) -> ManagedLibraryReply.Hit? {
        guard let id = pair.hitID(for: slot) else { return nil }
        return hits.first(where: { $0.id == id.rawValue })
    }

    var diff: MomentComparisonDiff? {
        guard let primary = hit(for: .primary), let secondary = hit(for: .secondary) else { return nil }
        return MomentComparisonDiff(primary: primary, secondary: secondary)
    }
}

@MainActor
struct MomentComparisonActions {
    let onSelectSlot: (ComparisonSlot) -> Void
    let onToggleSlot: () -> Void
    let onSwapSlots: () -> Void
    let onClearSlot: (ComparisonSlot) -> Void
    let onStepActiveSlot: (Int, ComparisonSteppingScope) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSave: (ManagedLibraryReply.Hit) -> Void
    let onPreviewVisible: (ManagedLibraryReply.Hit) -> Void
    let onPreviewHidden: (String) -> Void
    let onClose: () -> Void
}

struct PersonalMomentComparisonDrawer: View {
    let context: MomentComparisonContext
    let actions: MomentComparisonActions
    @Binding var steppingScope: ComparisonSteppingScope
    @AccessibilityFocusState private var focusedSlot: ComparisonSlot?

    private var activeHit: ManagedLibraryReply.Hit? {
        context.hit(for: context.pair.activeSlot)
    }

    private var stepCandidates: [ManagedLibraryReply.Hit] {
        MomentComparisonStepping.candidates(from: context.hits, anchor: activeHit, scope: steppingScope)
    }

    private var canStepPrevious: Bool {
        MomentComparisonStepping.steppedHit(in: stepCandidates, currentID: activeHit?.id, delta: -1) != nil
    }

    private var canStepNext: Bool {
        MomentComparisonStepping.steppedHit(in: stepCandidates, currentID: activeHit?.id, delta: 1) != nil
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            headerBar
            diffBanner
            ViewThatFits(in: .horizontal) {
                HStack(alignment: .top, spacing: 12) {
                    slotCard(.primary)
                    slotCard(.secondary)
                }
                VStack(alignment: .leading, spacing: 10) {
                    slotCard(.primary)
                    slotCard(.secondary)
                }
            }
        }
        .padding(12)
        .background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 10))
        .overlay(RoundedRectangle(cornerRadius: 10).stroke(Color.secondary.opacity(0.24), lineWidth: 1))
        .onChange(of: context.pair.activeSlot) { _, nextSlot in
            focusedSlot = nextSlot
        }
    }

    private var headerBar: some View {
        ViewThatFits(in: .horizontal) {
            HStack(spacing: 8) {
                headerTitle
                Spacer(minLength: 8)
                headerControls
            }
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    headerTitle
                    Spacer()
                    closeButton
                }
                headerControls
            }
        }
    }

    private var headerTitle: some View {
        Label("Moment Comparison", systemImage: "rectangle.split.2x1")
            .font(.headline)
    }

    private var headerControls: some View {
        HStack(spacing: 6) {
            Picker("Step scope", selection: $steppingScope) {
                ForEach(ComparisonSteppingScope.allCases) { scope in
                    Text(scope.rawValue).tag(scope)
                }
            }
            .pickerStyle(.segmented)
            .fixedSize()
            .accessibilityLabel("Comparison stepping scope")

            Button("Prev") {
                actions.onStepActiveSlot(-1, steppingScope)
            }
            .disabled(!canStepPrevious)
            .keyboardShortcut("[", modifiers: .command)
            .help("Step \(context.pair.activeSlot.displayLabel) to previous hit (⌘[)")
            .accessibilityLabel("Step \(context.pair.activeSlot.displayLabel) to previous hit")

            Button("Next") {
                actions.onStepActiveSlot(1, steppingScope)
            }
            .disabled(!canStepNext)
            .keyboardShortcut("]", modifiers: .command)
            .help("Step \(context.pair.activeSlot.displayLabel) to next hit (⌘])")
            .accessibilityLabel("Step \(context.pair.activeSlot.displayLabel) to next hit")

            Button("Switch A/B") {
                actions.onToggleSlot()
            }
            .keyboardShortcut("b", modifiers: [.command, .shift])
            .help("Toggle active focus between Slot A and Slot B (⇧⌘B)")
            .accessibilityLabel("Switch active comparison slot between Slot A and Slot B")

            Button("Swap", systemImage: "arrow.left.arrow.right") {
                actions.onSwapSlots()
            }
            .disabled(!context.pair.hasAnyHit)
            .keyboardShortcut("x", modifiers: [.command, .shift])
            .help("Swap Slot A and Slot B (⇧⌘X)")
            .accessibilityLabel("Swap Slot A and Slot B")

            closeButton
        }
        .controlSize(.small)
    }

    private var closeButton: some View {
        Button("Close", systemImage: "xmark") {
            actions.onClose()
        }
        .keyboardShortcut(.cancelAction)
        .accessibilityLabel("Close Moment Comparison drawer")
    }

    @ViewBuilder
    private var diffBanner: some View {
        if let diff = context.diff {
            HStack(spacing: 8) {
                badgePill(diff.sourceRelationBadge, systemImage: "film.stack")
                badgePill(diff.scoreDeltaBadge, systemImage: "chart.bar.xaxis")
                if let timing = diff.timingOffsetBadge {
                    badgePill(timing, systemImage: "clock")
                }
            }
            .accessibilityElement(children: .combine)
            .accessibilityLabel("Comparison summary: \(diff.accessibilitySummary)")
        } else {
            Text("Assign hits to Slot A and Slot B to inspect provenance, score, and PTS timing differences.")
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }

    private func badgePill(_ text: String, systemImage: String) -> some View {
        Label(text, systemImage: systemImage)
            .font(.caption.monospaced())
            .padding(.horizontal, 8)
            .padding(.vertical, 4)
            .background(Color.secondary.opacity(0.12), in: Capsule())
    }

    private func slotCard(_ slot: ComparisonSlot) -> some View {
        MomentComparisonSlotCard(slot: slot, context: context, actions: actions)
            .accessibilityFocused($focusedSlot, equals: slot)
    }
}

private struct MomentComparisonSlotCard: View {
    let slot: ComparisonSlot
    let context: MomentComparisonContext
    let actions: MomentComparisonActions

    private var hit: ManagedLibraryReply.Hit? { context.hit(for: slot) }
    private var isActive: Bool { context.pair.activeSlot == slot }
    private var previewImage: NSImage? { hit.flatMap { context.previewImages[$0.id] } }
    private var previewState: PersonalPreviewCardState {
        effectivePreviewCardState(image: previewImage, rawState: hit.flatMap { context.previewStates[$0.id] })
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Button {
                    actions.onSelectSlot(slot)
                } label: {
                    HStack(spacing: 6) {
                        Text(slot.displayLabel).font(.subheadline.weight(.semibold))
                        if isActive {
                            Text("Active")
                                .font(.caption2.weight(.semibold))
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(Color.accentColor.opacity(0.2), in: Capsule())
                        }
                    }
                }
                .buttonStyle(.plain)
                .accessibilityLabel("\(slot.displayLabel)\(isActive ? ", active comparison slot" : "")")
                .accessibilityAddTraits(isActive ? .isSelected : [])
                Spacer()
                if hit != nil {
                    Button("Clear") {
                        actions.onClearSlot(slot)
                    }
                    .controlSize(.small)
                    .accessibilityLabel("Clear \(slot.displayLabel)")
                }
            }
            if let hit {
                slotPreview(for: hit)
                slotMetadata(for: hit)
                HStack(spacing: 8) {
                    Button("Play original", systemImage: "play.fill") {
                        actions.onSelectSlot(slot)
                        actions.onPlay(hit)
                    }
                    .accessibilityLabel("Play original for \(slot.displayLabel)")
                    Button("Save", systemImage: "bookmark") {
                        actions.onSelectSlot(slot)
                        actions.onSave(hit)
                    }
                    .accessibilityLabel("Save \(slot.displayLabel) to collection")
                }
                .controlSize(.small)
            } else {
                Text("No moment assigned to \(slot.displayLabel). Use Compare \(slot.shortLabel) on any ranked hit.")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, minHeight: 130, alignment: .center)
            }
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .topLeading)
        .background(Color(nsColor: .textBackgroundColor).opacity(0.6), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(isActive ? Color.accentColor : Color.secondary.opacity(0.2), lineWidth: isActive ? 2 : 1)
        )
        .accessibilityElement(children: .contain)
    }

    @ViewBuilder
    private func slotPreview(for hit: ManagedLibraryReply.Hit) -> some View {
        Group {
            if let previewImage {
                Image(nsImage: previewImage)
                    .resizable()
                    .scaledToFit()
                    .frame(maxWidth: .infinity, height: 120)
                    .clipShape(RoundedRectangle(cornerRadius: 6))
                    .accessibilityLabel("\(slot.displayLabel) cached preview frame")
            } else {
                previewPlaceholder
            }
        }
        .id(hit.id)
        .onAppear { actions.onPreviewVisible(hit) }
        .onDisappear { actions.onPreviewHidden(hit.id) }
    }

    private var previewPlaceholder: some View {
        let icon: String = switch previewState {
        case .loading: "hourglass"
        case .unavailable: "photo.badge.exclamationmark"
        case .failed: "exclamationmark.triangle"
        case .notRequested, .available: "photo"
        }
        return Label(previewState.accessibilityDescription, systemImage: icon)
            .font(.caption)
            .foregroundStyle(.secondary)
            .frame(maxWidth: .infinity, height: 120)
            .background(.quaternary, in: RoundedRectangle(cornerRadius: 6))
            .accessibilityLabel("\(slot.displayLabel): \(previewState.accessibilityDescription)")
    }

    private func slotMetadata(for hit: ManagedLibraryReply.Hit) -> some View {
        let sourceName = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
        let streamLabel = hit.stream_index.map { "Stream \($0)" } ?? "Stream unavailable"
        return VStack(alignment: .leading, spacing: 3) {
            Text(sourceName).font(.caption.weight(.semibold)).lineLimit(1)
            Text("Occurrence \(hit.occurrence_id) · \(streamLabel)")
                .font(.caption2).foregroundStyle(.secondary).lineLimit(1)
            Text(String(format: "Score %.3f", hit.score)).font(.caption2.monospaced())
            Text(verbatim: hit.windowTiming).font(.caption2.monospaced()).lineLimit(2)
        }
    }
}

@MainActor
struct PersonalFocusSheetContext {
    let hits: [ManagedLibraryReply.Hit]
    let selectedHit: ManagedLibraryReply.Hit?
    let previewImages: [String: NSImage]
    let previewStates: [String: PersonalPreviewCardState]
}

@MainActor
struct PersonalFocusSheetActions {
    let onSelect: (String) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onPreviewVisible: (ManagedLibraryReply.Hit) -> Void
    let onClose: () -> Void
}

struct PersonalFocusSheetView: View {
    let context: PersonalFocusSheetContext
    let actions: PersonalFocusSheetActions
    @Binding var steppingScope: ComparisonSteppingScope

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                Text("Focus").font(.title2)
                Spacer()
                Picker("Step scope", selection: $steppingScope) {
                    ForEach(ComparisonSteppingScope.allCases) { scope in
                        Text(scope.rawValue).tag(scope)
                    }
                }
                .pickerStyle(.segmented)
                .fixedSize()
                Button("Back to results", action: actions.onClose).keyboardShortcut(.cancelAction)
            }
            if let hit = context.selectedHit {
                focusedContent(for: hit)
            } else {
                Text("Cached visual unavailable.").foregroundStyle(.secondary)
            }
        }
        .padding(24)
        .frame(minWidth: 520, minHeight: 340)
    }

    @ViewBuilder
    private func focusedContent(for hit: ManagedLibraryReply.Hit) -> some View {
        let samples = MomentComparisonStepping.candidates(from: context.hits, anchor: hit, scope: steppingScope)
        let selectedIndex = samples.firstIndex(where: { $0.id == hit.id }) ?? 0
        if let image = context.previewImages[hit.id] {
            Image(nsImage: image).resizable().scaledToFit().frame(maxHeight: 430)
                .accessibilityLabel("Selected cached candidate sample")
        } else {
            let state = effectivePreviewCardState(image: nil, rawState: context.previewStates[hit.id])
            Text(state.accessibilityDescription)
                .frame(maxWidth: .infinity, minHeight: 180)
        }
        let sourceLabel = hit.relative_path.flatMap { $0.isEmpty ? nil : $0 } ?? "Source occurrence"
        Text("\(sourceLabel) · \(steppingScope.rawValue)")
            .font(.subheadline.weight(.medium))
        Text(verbatim: hit.windowTiming).font(.caption.monospaced())
        if samples.isEmpty {
            Text("Chronological sample order unavailable.")
                .font(.caption).foregroundStyle(.secondary)
        } else {
            steppingControls(samples: samples, selectedIndex: selectedIndex, hit: hit)
            sampleStrip(samples: samples, selectedID: hit.id)
        }
        Button("Play original") {
            actions.onClose()
            actions.onPlay(hit)
        }
    }

    private func steppingControls(
        samples: [ManagedLibraryReply.Hit],
        selectedIndex: Int,
        hit: ManagedLibraryReply.Hit
    ) -> some View {
        let prevHit = MomentComparisonStepping.steppedHit(in: samples, currentID: hit.id, delta: -1)
        let nextHit = MomentComparisonStepping.steppedHit(in: samples, currentID: hit.id, delta: 1)
        return HStack {
            Button("Previous sample") {
                if let prevHit { actions.onSelect(prevHit.id) }
            }
            .disabled(prevHit == nil)
            .keyboardShortcut("[", modifiers: .command)
            Button("Next sample") {
                if let nextHit { actions.onSelect(nextHit.id) }
            }
            .disabled(nextHit == nil)
            .keyboardShortcut("]", modifiers: .command)
            Text("\(steppingScope.rawValue) · selected \(selectedIndex + 1) of \(samples.count)")
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private func sampleStrip(samples: [ManagedLibraryReply.Hit], selectedID: String) -> some View {
        ScrollView(.horizontal) {
            LazyHStack(alignment: .top, spacing: 10) {
                ForEach(samples) { sample in
                    Button { actions.onSelect(sample.id) } label: {
                        VStack(alignment: .leading, spacing: 4) {
                            if let preview = context.previewImages[sample.id] {
                                Image(nsImage: preview).resizable().scaledToFit()
                                    .frame(width: 150, height: 86)
                            } else {
                                let state = effectivePreviewCardState(image: nil, rawState: context.previewStates[sample.id])
                                Text(state.accessibilityDescription)
                                    .font(.caption).frame(width: 150, height: 86)
                            }
                            Text(verbatim: sample.windowTiming)
                                .font(.caption2.monospaced()).lineLimit(2)
                        }
                        .padding(4)
                        .background(sample.id == selectedID ? Color.accentColor.opacity(0.16) : Color.clear,
                                    in: RoundedRectangle(cornerRadius: 7))
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel("Select candidate sample at PTS \(sample.start_pts)")
                    .onAppear { actions.onPreviewVisible(sample) }
                }
            }.padding(.vertical, 4)
        }.frame(height: 124)
    }
}
