import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

struct DiscoveryView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var researchFocusPresentation = ResearchFocusPresentation()
    @State private var shellSession = VIPShellSessionState()

    private var activeSelectionSummary: String {
        if let hit = model.selectedPersonalLocalHit {
            return "VIDEO_WINDOW #\(hit.rank) · \(hit.source_revision_id)"
        }
        if let hit = model.selectedVideoHit {
            return "VIDEO_WINDOW #\(hit.rank) · \(hit.revision_id)"
        }
        if let candidate = model.selectedCandidate {
            return candidate.source_revision_ref ?? candidate.candidate_ref ?? "Selected candidate"
        }
        return "No active selection"
    }

    var body: some View {
        GeometryReader { proxy in
            let widthClass = VIPShellWidthClass.classify(width: Double(proxy.size.width))
            let hasBlockedPrompt = model.reauthorizationPrompt != nil
            let headerConfig = VIPShellHeaderConfiguration(
                widthClass: widthClass,
                statusLabel: hasBlockedPrompt ? "ACCESS BLOCKED" : "LOCAL · EXPORT LOCKED",
                statusTone: hasBlockedPrompt ? .warning : .info,
                isEvidenceOpen: shellSession.evidenceDrawerOpen
            )
            let footerState = shellSession.footerState(
                environmentProvenance: "LOCAL · \(model.section.navigationTitle.uppercased())",
                processStatus: model.status
            )
            VStack(spacing: 0) {
                VIPShellHeaderBar(
                    configuration: headerConfig,
                    onToggleEvidence: { shellSession.toggleEvidenceDrawer() },
                    tabs: {
                        ForEach(WorkspaceSection.allCases) { section in
                            VIPNavigationTab(
                                title: section.navigationTitle,
                                isActive: model.section == section,
                                isDisabled: !WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking),
                                action: { model.navigate(to: section) }
                            )
                        }
                    },
                    contextMeta: {
                        if widthClass == .wide {
                            Text(activeSelectionSummary)
                                .font(VIPTypographyScale.cardMetadata.font)
                                .foregroundStyle(VIPThemeColors.secondaryText.color)
                                .lineLimit(1)
                        }
                    }
                )
                Divider()
                if let prompt = model.reauthorizationPrompt {
                    reauthorizationBanner(prompt)
                    Divider()
                }
                VIPEvidenceDrawerOverlay(
                    isOpen: shellSession.evidenceDrawerOpen,
                    onDismiss: { shellSession.evidenceDrawerOpen = false },
                    content: {
                        sectionContent
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                    },
                    drawer: {
                        VIPEvidenceDrawerPanel(
                            environmentLabel: model.configuredWorkspaceReleaseLabel,
                            statusSummary: model.status,
                            activeSelectionLabel: activeSelectionSummary,
                            onClose: { shellSession.evidenceDrawerOpen = false }
                        )
                    }
                )
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .safeAreaInset(edge: .bottom) {
                    VIPShellStatusFooter(
                        widthClass: widthClass,
                        footer: footerState,
                        isWorking: model.isWorking
                    )
                }
            }
        }
        .onChange(of: model.section) { _, section in
            enter(section)
        }
        .preferredColorScheme(model.workspacePresentation.appearance.colorScheme)
    }

    private func reauthorizationBanner(_ prompt: ReauthorizationPrompt) -> some View {
        HStack(spacing: 12) {
            VIPStatusPill(label: "SOURCE ACCESS BLOCKED", tone: .warning)
            Text(prompt.message)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
            Spacer()
            Button("Reauthorize…") {
                model.reauthorizeSlot(prompt.slot)
            }
            .controlSize(.small)
            .disabled(model.isReauthorizing)
            .accessibilityLabel("Reauthorize \(prompt.slot.displayName)")
            .accessibilityHint("Opens a folder picker to restore access.")
            Button("Dismiss") {
                model.dismissCurrentReauthorizationPrompt()
            }
            .controlSize(.small)
            .disabled(model.isReauthorizing)
            .accessibilityLabel("Dismiss reauthorization prompt for \(prompt.slot.displayName)")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
        .background(VIPThemeColors.warningSurface.color)
    }

    @ViewBuilder
    private var sectionContent: some View {
        switch model.section {
        case .search: searchWorkspace
        case .library: LibraryWorkspaceView(model: model)
        case .collections: CollectionsWorkspaceView(model: model)
        case .indexManager: IndexManagerWorkspaceView(model: model)
        case .settings:
            ScrollView {
                settingsForm
                    .frame(maxWidth: 760, alignment: .leading)
                    .padding(24)
            }
        }
    }

    private func enter(_ section: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking) else { return }
        model.clearPlayer()
        switch section.entryAction {
        case .none: break
        case .loadLibrary: model.loadLibraryCatalog()
        case .loadCollections: model.loadCollections()
        case .loadIndexStatus: model.loadIndexManager()
        }
    }

    private var settingsForm: some View {
        VStack(alignment: .leading, spacing: 10) {
            Divider()
            Text("Trusted local configuration").font(.caption.weight(.semibold))
            LabeledContent("Runtime release", value: model.configuredWorkspaceReleaseLabel)
            HStack(spacing: 8) {
                Button("Choose Workspace Folder…") { model.chooseWorkspaceFolder() }
                Button("Choose Manifest File…") { model.chooseManifestFile() }
                Button("Choose Index Folder…") { model.chooseIndexFolder() }
                Button("Grant Source Media Folder…") { model.chooseSourceDirectory() }
                Button("Choose Python Environment…") { model.choosePythonRuntime() }
            }
            .controlSize(.small)
            Text("The active release and existing local Python environment are checked before each bridge launch.")
                .font(.caption2).foregroundStyle(.secondary)
            TextField("Manifest path", text: $model.manifestPath).textFieldStyle(.roundedBorder)
            TextField("Index root", text: $model.indexRoot).textFieldStyle(.roundedBorder)
            TextField("Synthetic profile (optional)", text: $model.modelProfilePath).textFieldStyle(.roundedBorder)
            TextField(
                "Source manifests (comma-separated, optional)",
                text: Binding(
                    get: { model.sourceManifestPaths.joined(separator: ", ") },
                    set: { raw in
                        model.sourceManifestPaths = raw
                            .split(separator: ",")
                            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
                            .filter { !$0.isEmpty }
                    }
                )
            ).textFieldStyle(.roundedBorder)
            TextField("Expected attestation SHA-256 (optional)", text: $model.expectedAttestationSHA256).textFieldStyle(.roundedBorder)
            TextField("Allowed inventory root (optional)", text: $model.allowedInventoryRoot).textFieldStyle(.roundedBorder)
            Toggle("Attribute verified occurrences", isOn: $model.attributeVerifiedOccurrences)
                .font(.caption)
            TextField("Hybrid trust config (optional)", text: $model.hybridConfigPath).textFieldStyle(.roundedBorder)
            TextField("Video config (optional)", text: $model.videoConfigPath).textFieldStyle(.roundedBorder)
            Toggle("Select supervised local V2 serving", isOn: $model.localV2Selected)
                .font(.caption)
            TextField("Local V2 startup config path", text: $model.localV2ConfigPath).textFieldStyle(.roundedBorder)
            TextField("Expected local V2 config SHA-256", text: $model.expectedLocalV2ConfigSHA256).textFieldStyle(.roundedBorder)
            Text("Requests cannot replace these startup paths.")
                .font(.caption2).foregroundStyle(.secondary)
            DesktopSettingsFileControls(model: model)
        }
        .disabled(model.isWorking)
    }

    private var searchWorkspace: some View {
        VStack(spacing: 0) {
            HStack(spacing: 12) {
                Picker("Discover mode", selection: $model.discoverSearchMode) {
                    ForEach(DiscoverSearchMode.allCases) { mode in
                        Text(mode.rawValue).tag(mode)
                    }
                }
                .pickerStyle(.segmented)
                .frame(maxWidth: 270)
                .disabled(model.isWorking)
                if model.discoverSearchMode == .workspace {
                    Picker("Retrieval mode", selection: $model.retrievalMode) {
                        ForEach(RetrievalMode.allCases) { mode in
                            Text(mode.rawValue).tag(mode)
                        }
                    }
                    .pickerStyle(.segmented)
                    .frame(maxWidth: 240)
                    .disabled(model.isWorking)
                    TextField("Search synthetic archive", text: $model.query)
                        .textFieldStyle(.roundedBorder).onSubmit(model.search)
                    Button("Search", systemImage: "magnifyingglass", action: model.search)
                        .disabled(model.isWorking || model.query.isEmpty)
                } else {
                    TextField("Describe a moment", text: $model.personalLocalQuery)
                        .textFieldStyle(.roundedBorder)
                        .onSubmit { Task { await model.searchPersonalLocal() } }
                        .disabled(model.isWorking)
                    Stepper("Top \(model.personalLocalTopK)", value: $model.personalLocalTopK, in: 1...100)
                        .fixedSize()
                        .disabled(model.isWorking)
                    Button("Search", systemImage: "magnifyingglass") {
                        Task { await model.searchPersonalLocal() }
                    }
                    .disabled(model.isWorking || model.personalLocalQuery.isEmpty)
                }
            }
            .padding(18)
            if model.discoverSearchMode == .workspace {
                HybridMetadataBanner(
                    representationKind: model.activeRepresentationKind,
                    lexicalState: model.retrievalMode == .hybrid ? model.hybridLexicalState : nil,
                    terminology: model.retrievalMode == .hybrid ? model.hybridTerminology : nil
                )
                if let resultOriginLabel = model.resultOriginLabel {
                    Text(resultOriginLabel)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal, 18)
                        .accessibilityLabel(resultOriginLabel)
                }
            } else {
                Text(model.personalLocalStatus)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 18)
            }
            HStack {
                WorkspacePresentationControls(presentation: $model.workspacePresentation)
                if model.workspacePresentation.layout == .research {
                    ResearchFocusControl(isRequested: $researchFocusPresentation.isRequested)
                        .padding(.trailing, 18)
                }
            }
            Divider()
            ResearchFocusContainer(
                content: researchFocusPresentation.content(
                    section: model.section,
                    layout: model.workspacePresentation.layout,
                    hasSelection: model.discoverSearchMode == .personalLocal
                        ? model.selectedPersonalLocalHit != nil
                        : model.retrievalMode == .video
                            ? model.selectedVideoHit != nil
                            : model.selectedCandidate != nil
                ),
                standard: {
                    AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                        if model.discoverSearchMode == .personalLocal {
                            WorkspaceItems(
                                items: model.personalLocalHits,
                                display: model.workspacePresentation.display,
                                card: { personalLocalHitPresentation($0) },
                                row: { personalLocalHitPresentation($0) }
                            )
                        } else if model.retrievalMode == .video {
                            WorkspaceItems(
                                items: model.videoHits,
                                display: model.workspacePresentation.display,
                                card: { hitPresentation($0) },
                                row: { hitPresentation($0) }
                            )
                        } else {
                            WorkspaceItems(
                                items: model.candidates,
                                display: model.workspacePresentation.display,
                                card: { candidatePresentation($0) },
                                row: { candidatePresentation($0) }
                            )
                        }
                    } inspection: {
                        if model.discoverSearchMode == .personalLocal {
                            if let hit = model.selectedPersonalLocalHit {
                                personalLocalDetailPanel(hit)
                            } else {
                                ContentUnavailableView("Select a Personal Local result", systemImage: "film", description: Text("Source-attributed VIDEO_WINDOW evidence appears here."))
                            }
                        } else if model.retrievalMode == .video {
                            if let hit = model.selectedVideoHit {
                                VideoHitDetailPanel(
                                    hit: hit,
                                    previewImage: model.videoHitPreviewImage(for: hit),
                                    previewStatusText: model.videoHitPreviewStatus(for: hit),
                                    playbackStatus: model.previewStatus,
                                    player: model.player,
                                    playerIsOwned: model.ownsPlayer(for: .candidate("video-hit:\(hit.id)")),
                                    isWorking: model.isWorking,
                                    hasSelectedCollection: model.selectedCollection != nil,
                                    canSaveWindow: model.canSaveActualPilotVideoHit(hit),
                                    onLoadPreview: { kind in model.loadVideoHitPreview(for: hit, kind: kind, userInitiated: true) },
                                    onSaveWindow: { model.saveActualPilotVideoHit(hit) },
                                    onPlay: { model.playVideoHitOriginalSource(hit) }
                                )
                            } else {
                                ContentUnavailableView("Select a VIDEO_WINDOW hit", systemImage: "film", description: Text("Ordered-video hits are matched candidate windows."))
                            }
                        } else {
                            detailPanel
                        }
                    }
                    },
                detail: {
                    if model.discoverSearchMode == .personalLocal {
                        if let hit = model.selectedPersonalLocalHit {
                            personalLocalDetailPanel(hit, focusControls: true)
                        } else {
                            ContentUnavailableView("No selection", systemImage: "scope", description: Text("Select a Personal Local result to inspect source evidence."))
                        }
                    } else if model.retrievalMode == .video {
                        if let hit = model.selectedVideoHit {
                            VideoHitDetailPanel(
                                hit: hit,
                                previewImage: model.videoHitPreviewImage(for: hit),
                                previewStatusText: model.videoHitPreviewStatus(for: hit),
                                playbackStatus: model.previewStatus,
                                player: model.player,
                                playerIsOwned: model.ownsPlayer(for: .candidate("video-hit:\(hit.id)")),
                                isWorking: model.isWorking,
                                hasSelectedCollection: model.selectedCollection != nil,
                                canSaveWindow: model.canSaveActualPilotVideoHit(hit),
                                onLoadPreview: { kind in model.loadVideoHitPreview(for: hit, kind: kind, userInitiated: true) },
                                onSaveWindow: { model.saveActualPilotVideoHit(hit) },
                                onPlay: { model.playVideoHitOriginalSource(hit) }
                            )
                        } else {
                            ContentUnavailableView("No selection", systemImage: "scope", description: Text("Select a VIDEO_WINDOW hit to focus its details."))
                        }
                    } else {
                        detailPanel
                    }
                }
            )
            .onExitCommand {
                if researchFocusPresentation.isRequested { researchFocusPresentation.isRequested = false }
            }
        }
    }

    private func personalLocalHitPresentation(_ hit: PersonalLocalSearchHit) -> PersonalLocalHitPresentation {
        PersonalLocalHitPresentation(
            hit: hit,
            display: model.workspacePresentation.display,
            image: model.personalLocalCardImage(for: hit),
            isSelected: model.selectedPersonalLocalHit?.id == hit.id,
            isWorking: model.isWorking,
            onSelect: { model.selectPersonalLocalHit(hit) }
        )
    }

    @ViewBuilder private func personalLocalDetailPanel(_ hit: PersonalLocalSearchHit, focusControls: Bool = false) -> some View {
        PersonalLocalHitDetailPanel(
            hit: hit,
            selectedImage: model.selectedPersonalLocalImage(for: hit),
            samples: model.personalLocalMediaSamples[hit.id]?.filter { $0.profile == "SELECTED" } ?? [],
            selectedSampleIndex: model.personalLocalMediaSelectionIndex[hit.id] ?? 0,
            onSelectSample: { model.selectPersonalLocalSample($0, for: hit) },
            playbackStatus: model.previewStatus,
            player: model.player,
            playerIsOwned: model.ownsPlayer(for: .candidate("personal-local:\(hit.id)")),
            isWorking: model.isWorking,
            hasSelectedCollection: model.selectedCollection != nil,
            canSaveWindow: model.canSavePersonalLocalWindow(hit),
            onSaveWindow: { model.savePersonalLocalWindow(hit) },
            onPlay: { Task { await model.playPersonalLocalSource(for: hit) } }
        )
        .onMoveCommand { direction in
            guard focusControls else { return }
            moveSample(direction, for: hit)
        }
    }

    private func moveSample(_ direction: MoveCommandDirection, for hit: PersonalLocalSearchHit) {
        guard !model.isWorking else { return }
        switch direction {
        case .left: stepSample(for: hit, by: -1)
        case .right: stepSample(for: hit, by: 1)
        default: break
        }
    }

    private func stepSample(for hit: PersonalLocalSearchHit, by delta: Int) {
        let current = model.personalLocalMediaSelectionIndex[hit.id] ?? 0
        guard let samples = model.personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
              !samples.isEmpty,
              let next = ResearchFocusPresentation.steppedSampleIndex(
                  current: current, delta: delta, count: samples.count
              ) else { return }
        model.selectPersonalLocalSample(next, for: hit)
    }

    private func candidatePresentation(_ item: BridgeCandidate) -> CandidatePresentation {
        CandidatePresentation(
            context: model.startupContextID,
            loadPreview: { await model.galleryPreview(for: item, context: $0) },
            candidate: item,
            isSelected: model.selectedCandidate?.id == item.id,
            display: model.workspacePresentation.display,
            isWorking: model.isWorking,
            onSelect: { model.select(item) }
        )
    }

    private func hitPresentation(_ hit: BridgeVideoHit) -> VideoHitPresentation {
        VideoHitPresentation(
            hit: hit,
            isSelected: model.selectedVideoHit?.id == hit.id,
            isWorking: model.isWorking,
            preview: model.videoHitPreviewImage(for: hit),
            onSelect: { model.selectVideoHit(hit) }
        )
    }

    @ViewBuilder private var detailPanel: some View {
        if let item = model.selectedCandidate {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Label(item.candidate_type ?? "POINT", systemImage: "viewfinder")
                        .font(.title3.weight(.semibold))
                if let image = model.cachedPreviewImage {
                    Image(nsImage: image)
                        .resizable()
                        .scaledToFit()
                        .frame(maxWidth: 480, maxHeight: 240)
                        .accessibilityLabel("Cached visual preview; requested visual offsets are not native media timing")
                }
                    LabeledContent("Match score", value: item.score.map { String(format: "%.3f", $0) } ?? "Not observed")
                    if let channel = item.channelSummary {
                        LabeledContent("Channel evidence", value: channel)
                    }
                    if let exact = item.exact_term_matches, !exact.isEmpty {
                        LabeledContent("Exact terms", value: exact.joined(separator: ", "))
                    }
                    LabeledContent("Source timing", value: timing(item))
                    LabeledContent("Stream", value: item.selected_stream_index.map(String.init) ?? "Unverified")
                    LabeledContent("Occurrence", value: item.occurrence_identity_state ?? "Not observed")
                    LabeledContent("Indexed thumbnail", value: item.preview_availability ?? "Not observed")
                    if item.interval_availability == "AVAILABLE" {
                        LabeledContent("Interval", value: interval(item))
                        LabeledContent("Interval evidence", value: item.interval_provenance ?? "Not observed")
                    } else {
                        Label("Interval evidence unavailable", systemImage: "clock.badge.questionmark")
                            .foregroundStyle(.secondary)
                    }
                    let canInspectByRef = !(item.candidate_ref ?? "").isEmpty
                    let canInspectByIdentity = item.hasVerifiedSourceIdentity
                    let canPlayOrPreview = canInspectByRef || canInspectByIdentity
                    Button("Play original source", action: model.playPreview)
                        .disabled(model.isWorking || !canPlayOrPreview)
                    if model.selectedCollection != nil {
                        Button("Save to \(model.selectedCollection!.title)", systemImage: "bookmark") {
                            model.saveCurrentCandidate()
                        }
                        .disabled(model.isWorking || !model.canSaveCurrentCandidate(item))
                    }
                    Button("Load cached contact sheet") { model.loadCachedPreview(kind: "CONTACT_SHEET") }
                        .disabled(model.isWorking || !canPlayOrPreview)
                    Button("Load cached filmstrip") { model.loadCachedPreview(kind: "FILMSTRIP") }
                        .disabled(model.isWorking || !canPlayOrPreview)
                    Text(model.cachedPreviewStatus)
                        .font(.caption).foregroundStyle(.secondary)
                    if model.ownsPlayer(for: .candidate(item.playbackOwnerID)) {
                        if let player = model.player {
                            NativePlayerView(player: player).frame(minHeight: 220)
                        }
                        Text(model.previewStatus).font(.caption).foregroundStyle(.secondary)
                    } else if canPlayOrPreview {
                        Text(model.previewStatus == "Preview not requested." ? "Playback not requested for this result." : model.previewStatus)
                            .font(.caption).foregroundStyle(.secondary)
                    } else {
                        Text("Playback not requested for this result.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    HStack {
                        Button("Similar moments") { model.similar(mode: "moment") }
                        Button("Similar videos") { model.similar(mode: "video") }
                    }
                    .disabled(model.isWorking || !canInspectByRef)
                    if !canInspectByRef && canInspectByIdentity {
                        Text("Collection save and similarity require a session candidate reference.")
                            .font(.caption2).foregroundStyle(.secondary)
                    }
                }
                .padding(24)
            }
        } else {
            ContentUnavailableView("Select a search result", systemImage: "rectangle.stack", description: Text("Candidate details stay in the live local bridge context."))
        }
    }

    private func timing(_ item: BridgeCandidate) -> String {
        guard let pts = item.source_sample_pts,
              let n = item.source_timebase_num, let d = item.source_timebase_den else { return "Unavailable" }
        return "PTS \(pts) · \(n)/\(d) s"
    }

    private func interval(_ item: BridgeCandidate) -> String {
        guard let start = item.interval_start_pts, let end = item.interval_end_pts_exclusive,
              let n = item.interval_timebase_num, let d = item.interval_timebase_den else { return "Unavailable" }
        return "\(start)–\(end) PTS · \(n)/\(d) s"
    }
}

struct CandidateRow: View {
    let candidate: BridgeCandidate
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(candidate.candidate_type ?? "POINT").font(.caption.weight(.semibold))
                Spacer()
                Text(candidate.score.map { String(format: "%.3f", $0) } ?? "")
                    .monospacedDigit().foregroundStyle(.secondary)
            }
            Text("Revision \(candidate.source_revision_ref ?? "unavailable")")
                .font(.subheadline)
            Text("PTS \(candidate.source_sample_pts.map(String.init) ?? "—") · indexed thumbnail: \(candidate.preview_availability ?? "not observed")")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(.vertical, 5)
        .accessibilityElement(children: .combine)
    }
}


struct NativePlayerView: NSViewRepresentable {
    let player: AVPlayer

    func makeNSView(context: Context) -> AVPlayerView {
        let view = AVPlayerView()
        view.controlsStyle = .inline
        view.player = player
        return view
    }

    func updateNSView(_ view: AVPlayerView, context: Context) {
        if view.player !== player { view.player = player }
    }
}

struct DesktopSettingsFileControls: View {
    @ObservedObject var model: DiscoveryModel

    @State private var confirmingClear = false

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(model.hasUnsavedPresentationChanges
                 ? "Save these changes to use them the next time you open VIP."
                 : "View preferences are remembered locally. A saved settings file takes priority at launch.")
                .foregroundStyle(model.hasUnsavedPresentationChanges ? Color.orange : Color.secondary)
            HStack {
                Button("Save Settings") { model.saveDesktopSettings() }
                    .buttonStyle(.borderedProminent)
                Button("Reload File") { model.reloadDesktopSettings() }
                Button("Show in Finder") { model.revealDesktopSettings() }
                Spacer()
                Button("Clear Saved File", role: .destructive) { confirmingClear = true }
                    .confirmationDialog("Remove settings.json?", isPresented: $confirmingClear) {
                        Button("Remove File", role: .destructive) { model.clearDesktopSettings() }
                    } message: {
                        Text("Current values stay in use. Saved paths will no longer load at startup.")
                    }
            }
            Text("Saving includes configured paths. Folder access is managed separately.")
                .font(.caption).foregroundStyle(.secondary)
            if !model.settingsFileStatus.isEmpty {
                Text(model.settingsFileStatus).font(.callout).textSelection(.enabled)
            }
        }
        .padding(10)
        .disabled(model.isWorking)
    }
}
