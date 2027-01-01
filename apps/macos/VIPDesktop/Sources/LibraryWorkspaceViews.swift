import SwiftUI

enum LibraryCatalogPageProjection {
    // The catalog operation applies filters across the complete manifest before pagination.
    // Re-filtering this page locally can change server semantics and hide previously accepted rows.
    static func visibleRows(_ serverAcceptedPage: [LibraryCatalogRow]) -> [LibraryCatalogRow] {
        serverAcceptedPage
    }
}

struct LibraryWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    @FocusState private var focusedCatalogRowID: Int?
    @FocusState private var focusedSampleIdentity: LibrarySourceSamplePresentationIdentity?
    private var filteredCatalogRows: [LibraryCatalogRow] {
        LibraryCatalogPageProjection.visibleRows(model.libraryCatalogItems)
    }
    var body: some View {
        VStack(spacing: 0) {
            WorkspacePresentationControls(presentation: $model.workspacePresentation)
            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Text("Video Library").font(.title2.weight(.semibold))
                        Spacer()
                        Button("Refresh", systemImage: "arrow.clockwise") {
                            model.loadLibraryCatalog(filter: model.libraryCatalogFilterState.draft)
                        }
                            .disabled(model.isWorking)
                    }
                    if model.startupSettings.developmentRuntimeOverride, generatedQualificationFixture(in: ProcessInfo.processInfo.environment) != nil {
                        PersonalLibraryManagementView(model: model)
                    }
                    Text("Metadata catalog browsing is independent of AI search and does not request media imagery.")
                        .font(.caption).foregroundStyle(.secondary)
                    Text(model.libraryCatalogScope.disclosure)
                        .font(.caption).foregroundStyle(.secondary)
                    HStack(alignment: .top) {
                        Button("Check media status", systemImage: "info.circle") { model.loadMediaStatus() }
                            .disabled(model.isWorking)
                        VStack(alignment: .leading, spacing: 3) {
                            Text(model.mediaStatusSummary).font(.caption).foregroundStyle(.secondary)
                            if !model.mediaStatusPresenceCounts.isEmpty || model.mediaStatusSummary.contains("0 declared") {
                                Text("Presence: \(formattedCounts(model.mediaStatusPresenceCounts))")
                                    .font(.caption2.monospaced()).foregroundStyle(.secondary)
                                Text("Index: \(formattedCounts(model.mediaStatusIndexCounts))")
                                    .font(.caption2.monospaced()).foregroundStyle(.secondary)
                                Text("Preview: \(formattedCounts(model.mediaStatusPreviewCounts))")
                                    .font(.caption2.monospaced()).foregroundStyle(.secondary)
                            }
                            if !model.mediaOperationEligibility.isEmpty {
                                ForEach(model.mediaOperationEligibility.keys.sorted(), id: \.self) { operation in
                                    Text("\(operation): \(model.mediaOperationEligibility[operation] ?? "UNAVAILABLE")")
                                        .font(.caption2.monospaced()).foregroundStyle(.secondary)
                                }
                                Text("Eligibility describes metadata capability only; it does not initiate source access, preparation, search or playback.")
                                    .font(.caption2).foregroundStyle(.secondary)
                            }
                        }
                    }
                    TextField("Filter catalog display name", text: $model.libraryCatalogFilterState.draft.text)
                        .textFieldStyle(.roundedBorder)
                    HStack {
                        availabilityMenu("Presence", selection: $model.libraryCatalogFilterState.draft.sourceAvailability, values: ["PRESENT", "MISSING", "UNKNOWN"])
                        availabilityMenu("Index", selection: $model.libraryCatalogFilterState.draft.indexEvidenceState, values: ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"])
                        availabilityMenu("Preview metadata", selection: $model.libraryCatalogFilterState.draft.contactSheetAvailability, values: ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"])
                        Button("Clear filters") { clearFilters() }
                            .disabled(!model.libraryCatalogFilterState.canClear)
                        Spacer()
                        Text("\(filteredCatalogRows.count) shown · \(model.libraryCatalogFilteredCount.map(String.init) ?? "unknown") filtered · \(model.libraryCatalogDeclaredCount.map(String.init) ?? "unknown") declared")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if filteredCatalogRows.isEmpty {
                        ContentUnavailableView(
                            model.libraryCatalogFilterState.applied.isEmpty ? "No catalog entries on this page" : "No catalog entries match the filter",
                            systemImage: "line.3.horizontal.decrease.circle",
                            description: Text("Text filtering matches catalog display names only. Counts describe the declared current manifest, not archive coverage.")
                        )
                    } else {
                        WorkspaceItems(
                            items: filteredCatalogRows,
                            display: model.workspacePresentation.display,
                            identity: { AnyHashable($0.id) },
                            card: { catalogRowPresentation($0) },
                            row: { catalogRowPresentation($0) }
                        )
                    }
                    HStack {
                        Button("Previous") { model.loadLibraryCatalog(direction: .previous) }
                            .disabled(model.libraryCatalogPage.requestedOffset(.previous) == nil || model.isWorking)
                        Button("Next") { model.loadLibraryCatalog(direction: .next) }
                            .disabled(model.libraryCatalogPage.requestedOffset(.next) == nil || model.isWorking)
                        Text(model.libraryCatalogPage.rangeLabel)
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    }
                    .padding(14)
                    .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            } inspection: {
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                    Text("Inspector · metadata only").font(.title3.weight(.semibold))
                    if let key = model.selectedLibraryCatalogKey,
                       let row = model.libraryCatalogItems.first(where: { $0.source_key == key }) {
                        Text(row.label).font(.headline).textSelection(.enabled)
                        Text("Occurrence \(key.occurrenceID) · revision \(key.sourceRevisionID) · stream \(key.streamIndex)")
                            .font(.caption.monospaced()).textSelection(.enabled)
                        Text("Source presence \(row.presence_state) · index \(row.index_state) · preview metadata \(row.preview_state)")
                            .font(.caption).foregroundStyle(.secondary)
                        Text("Catalog identity \(key.catalogSHA256) · source digest \(key.sourceSHA256)")
                            .font(.caption2.monospaced()).textSelection(.enabled)
                        Text("Preview imagery, image manifests, and playback are not requested from this metadata browser.")
                            .font(.caption).foregroundStyle(.secondary)
                    } else {
                        ContentUnavailableView("Select a verified catalog identity", systemImage: "checkmark.circle",
                                              description: Text("Rows with ambiguous or unknown identity remain visible but cannot be selected for identity-bound actions."))
                    }
                    Spacer()
                    }
                    .padding(16)
                    .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            }
        }
        .onAppear {
            if model.shouldLoadLibraryCatalogOnAppear {
                model.loadLibraryCatalog(filter: model.libraryCatalogFilterState.draft)
            }
        }
        .onChange(of: model.libraryCatalogFilterState.draft) { _, value in
            model.loadLibraryCatalog(filter: value)
        }
    }

    private func clearFilters() {
        let empty = LibraryPageFilter()
        let draftChanged = model.libraryCatalogFilterState.draft != empty
        model.libraryCatalogFilterState.draft = empty
        if !draftChanged {
            model.loadLibraryCatalog(filter: empty)
        }
    }

    private func catalogRowPresentation(_ row: LibraryCatalogRow) -> some View {
        let isSelected = row.source_key == model.selectedLibraryCatalogKey
        return Button {
            model.selectLibraryCatalogRow(row)
        } label: {
            VStack(alignment: .leading, spacing: 6) {
                Text(row.label).font(.subheadline.weight(.medium))
                Text("Presence \(row.presence_state) · identity \(row.identity_state) · index \(row.index_state) · preview metadata \(row.preview_state)")
                    .font(.caption).foregroundStyle(.secondary)
                if let key = row.source_key {
                    Text("Occurrence \(key.occurrenceID) · revision \(key.sourceRevisionID) · stream \(key.streamIndex)")
                        .font(.caption2.monospaced()).foregroundStyle(.secondary)
                } else {
                    Text("No unique source identity; metadata only")
                        .font(.caption2).foregroundStyle(.secondary)
                }
                if let duration = row.duration_seconds {
                    Text("Declared duration \(duration) s\(row.time_basis.map { " · \($0)" } ?? "")")
                        .font(.caption2).foregroundStyle(.secondary)
                }
                if let geometry = row.geometry {
                    Text("Declared geometry \(geometry.width) × \(geometry.height)")
                        .font(.caption2).foregroundStyle(.secondary)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(10)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: row.id,
            focused: $focusedCatalogRowID,
            cornerRadius: 8,
            badgeStyle: .topTrailing,
            unselectedFill: .clear,
            selectedFill: Color.accentColor.opacity(0.12)
        )
        .disabled(!row.isActionable || model.isWorking)
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }

    private func sourcePresentation(_ source: BridgeSource) -> LibrarySourcePresentation {
        let sourceImage = model.sourceMediaDisplayImage(for: source)
            .map { NSImage(cgImage: $0, size: .zero) }
        let legacyPreview = model.selectedSource?.presentationIdentity == source.presentationIdentity
            ? model.libraryPreviewImage : nil
        return LibrarySourcePresentation(
            source: source,
            isSelected: model.selectedSource?.presentationIdentity == source.presentationIdentity,
            isWorking: model.isWorking,
            display: model.workspacePresentation.display,
            preview: sourceImage ?? legacyPreview,
            previewLabel: sourceImage == nil
                ? "Cached visual preview; requested offsets are not native PTS"
                : "Admitted SOURCE visual; source-native PTS is shown in the inspector",
            onSelect: { model.selectLibrarySource(source) },
            onPreview: { model.loadLibraryPreview(source) },
            onPlay: { model.playLibrarySource(source) }
        )
    }

    @ViewBuilder
    private func sourceSampleOverview(source: BridgeSource, tiles: [LibrarySourceSampleTile],
                                      selectedIdentity: LibrarySourceSamplePresentationIdentity?, groupIndex: Int,
                                      groupRevision: UInt64, interactionRevision: UInt64) -> some View {
        Group {
            if model.workspacePresentation.display == .contactSheet {
                LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 6), count: 4), spacing: 6) {
                    ForEach(tiles) { item in
                        sourceSampleButton(source: source, tile: item, selectedIdentity: selectedIdentity,
                                           groupIndex: groupIndex, groupRevision: groupRevision,
                                           interactionRevision: interactionRevision)
                    }
                }
                .accessibilityLabel("Chronological admitted SOURCE sample contact sheet")
            } else {
                ScrollView(.horizontal) {
                    HStack(alignment: .top, spacing: 8) {
                        ForEach(tiles) { item in
                            sourceSampleButton(source: source, tile: item, selectedIdentity: selectedIdentity,
                                               groupIndex: groupIndex, groupRevision: groupRevision,
                                               interactionRevision: interactionRevision)
                        }
                    }
                }
                .accessibilityLabel("Chronological admitted SOURCE sample filmstrip")
            }
        }
        .focusable()
        .onMoveCommand { direction in
            switch direction {
            case .left: model.moveSourceMediaSelection(by: -1, for: source)
            case .right: model.moveSourceMediaSelection(by: 1, for: source)
            default: break
            }
        }
    }

    private func sourceSampleButton(source: BridgeSource, tile: LibrarySourceSampleTile,
                                    selectedIdentity: LibrarySourceSamplePresentationIdentity?, groupIndex: Int,
                                    groupRevision: UInt64, interactionRevision: UInt64) -> some View {
        let sample = tile.sample
        let isSelected = tile.identity == selectedIdentity
        return Button { model.selectSourceMediaSample(tile, for: source) } label: {
            VStack(spacing: 4) {
                if let image = model.sourceMediaThumbnail(for: source, sample: sample) {
                    Image(decorative: image, scale: 1).resizable().scaledToFit().frame(height: 58)
                } else {
                    Label("Unavailable", systemImage: "photo")
                        .font(.caption2).frame(maxWidth: .infinity, minHeight: 58)
                }
                Text(verbatim: SourceTimingFormatting.sampleTiming(
                    pts: sample.pts, timebaseNumerator: sample.timebaseNum,
                    timebaseDenominator: sample.timebaseDen, includeTimebaseLabel: false
                ))
                    .font(.caption2.monospacedDigit())
            }
            .padding(5)
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: tile.identity,
            focused: $focusedSampleIdentity,
            cornerRadius: 5,
            badgeStyle: .topTrailing,
            unselectedFill: .clear,
            selectedFill: Color.accentColor.opacity(0.12)
        )
        .accessibilityLabel("SOURCE sample PTS \(sample.pts), timebase \(sample.timebaseNum) over \(sample.timebaseDen)")
        .accessibilityAddTraits(isSelected ? .isSelected : [])
        .disabled(sample.mediaState != .ready || model.isWorking)
        .onHover {
            model.setHoveredSourceSample($0 ? tile : nil, groupIndex: groupIndex,
                                         groupRevision: groupRevision, interactionRevision: interactionRevision,
                                         for: source)
        }
    }

    private func availabilityMenu(_ title: String, selection: Binding<String?>, values: [String]) -> some View {
        Menu("\(title) \(selection.wrappedValue ?? "All")") {
            Button("All") { selection.wrappedValue = nil }
            ForEach(values, id: \.self) { value in Button(value) { selection.wrappedValue = value } }
        }
    }

    private func formattedCounts(_ counts: [String: Int]) -> String {
        counts.isEmpty ? "0" : counts.keys.sorted().map { "\($0)=\(counts[$0] ?? 0)" }.joined(separator: " · ")
    }
}

struct CollectionsWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    @FocusState private var focusedCollectionID: String?
    var body: some View {
        HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 12) {
                Text("Collections").font(.title2.weight(.semibold))
                HStack {
                    TextField("Collection name", text: $model.newCollectionTitle)
                        .textFieldStyle(.roundedBorder)
                        .accessibilityLabel("New collection name")
                    Button("Save") { model.createCollection() }
                        .disabled(model.isWorking || model.newCollectionTitle.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 4) {
                        ForEach(model.collections) { item in
                            let isSelected = model.selectedCollection?.collection_id == item.collection_id
                            Button {
                                model.openCollection(item)
                            } label: {
                                Label(item.title, systemImage: "rectangle.stack")
                                    .padding(8)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .personalSelectableSurface(
                                isSelected: isSelected,
                                focusValue: item.collection_id,
                                focused: $focusedCollectionID,
                                cornerRadius: 8,
                                badgeStyle: .inlineTrailing,
                                unselectedFill: .clear,
                                selectedFill: Color.accentColor.opacity(0.15)
                            )
                            .accessibilityAddTraits(isSelected ? .isSelected : [])
                            .disabled(model.isWorking)
                        }
                    }
                }
                .frame(minHeight: 120)
                if !model.isWorking { Text(model.status).font(.caption).foregroundStyle(.secondary) }
                Button("Refresh collections", systemImage: "arrow.clockwise") { model.loadCollections() }
                    .disabled(model.isWorking)
            }
            .padding(20).frame(minWidth: 300)
            Divider()
            VStack(alignment: .leading, spacing: 14) {
                if model.selectedCollection != nil {
                    HStack {
                        TextField("Collection name", text: $model.renameCollectionTitle)
                            .textFieldStyle(.roundedBorder)
                            .accessibilityLabel("Rename selected collection")
                        Button("Rename") { model.renameCollection() }
                            .disabled(model.isWorking || model.renameCollectionTitle.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    }
                    Text("Saved occurrence, revision, content digest, stream and native PTS remain unchanged when source or index availability changes.")
                        .font(.caption).foregroundStyle(.secondary)
                    ScrollView {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Saved WINDOW references · historical").font(.headline)
                            ForEach(model.savedWindowReferences) { reference in
                                VStack(alignment: .leading, spacing: 5) {
                                    Text("\(reference.original_query) · rank \(reference.original_rank) · score \(reference.score)")
                                        .font(.subheadline.weight(.medium))
                                    Text("Occurrence \(reference.hit_key.occurrenceID) · revision \(reference.hit_key.sourceRevisionID) · SHA-256 \(reference.hit_key.sourceSHA256) · stream \(reference.hit_key.streamIndex)")
                                        .font(.caption.monospaced()).textSelection(.enabled)
                                    Text(verbatim: SourceTimingFormatting.windowSummary(
                                        startPTS: reference.hit_key.startPTS,
                                        endPTSExclusive: reference.hit_key.endPTSExclusive,
                                        timebaseNumerator: reference.hit_key.timebaseNum,
                                        timebaseDenominator: reference.hit_key.timebaseDen,
                                        evidenceClass: reference.evidence_class
                                    ))
                                        .font(.caption).foregroundStyle(.secondary)
                                    Text("Historical source identity; current availability and seek eligibility are not established.")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Button("Authorize and seek to WINDOW start", systemImage: "location", action: model.resolveSavedSeekAction(reference)).disabled(model.isWorking)
                                        .accessibilityIdentifier("collection-window-resolve-seek-\(reference.selection_id)")
                                    if let seekStatus = model.collectionSeekStatus[reference.selection_id] { Text(seekStatus).font(.caption).foregroundStyle(.secondary) }
                                    if model.ownsPlayer(for: .candidate("collection:\(reference.collection_id):\(reference.selection_id)")), let player = model.player {
                                        NativePlayerView(player: player).frame(minHeight: 220)
                                    }
                                    Button("Remove saved WINDOW reference", systemImage: "bookmark.slash") {
                                        model.removeWindowReference(reference)
                                    }
                                    .buttonStyle(.borderless).disabled(model.isWorking)
                                }
                                .padding(.vertical, 5)
                                .accessibilityElement(children: .contain)
                            }
                        }
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Point selections").font(.headline)
                            ForEach(model.savedSelections) { selection in
                                VStack(alignment: .leading, spacing: 5) {
                                    Text(verbatim: SourceTimingFormatting.pointSummary(
                                        pts: selection.pts,
                                        timebaseNumerator: selection.timebase_num,
                                        timebaseDenominator: selection.timebase_den,
                                        streamIndex: selection.stream_index
                                    ))
                                        .font(.subheadline.weight(.medium))
                                    Text("Source \(selection.source_availability ?? "NOT_OBSERVED") · saved identity \(selection.current_identity_state ?? "NOT_OBSERVED") · index \(selection.index_evidence_state ?? "NOT_OBSERVED")")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Button("Authorize and seek to saved POINT", systemImage: "location", action: model.resolveSavedSeekAction(selection)).disabled(model.isWorking)
                                        .accessibilityIdentifier("collection-point-resolve-seek-\(selection.selection_id)")
                                    if let seekStatus = model.collectionSeekStatus[selection.selection_id] {
                                        Text(seekStatus).font(.caption).foregroundStyle(.secondary)
                                    }
                                    if model.ownsPlayer(for: .candidate("collection:\(selection.collection_id):\(selection.selection_id)")), let player = model.player {
                                        NativePlayerView(player: player).frame(minHeight: 220)
                                    }
                                    Button("Remove from collection", systemImage: "bookmark.slash") {
                                        model.removeSelection(selection)
                                    }
                                    .buttonStyle(.borderless).disabled(model.isWorking)
                                }
                                .padding(.vertical, 5)
                                .accessibilityElement(children: .contain)
                            }
                        }
                    }
                } else {
                    ContentUnavailableView("Open a collection", systemImage: "rectangle.stack", description: Text("Create a collection or select one to reopen its saved evidence."))
                }
                Spacer()
            }
            .padding(20).frame(maxWidth: .infinity)
        }
    }
}

struct IndexManagerWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack {
                Text("Index Manager").font(.title2.weight(.semibold))
                Spacer()
                Button("Refresh status", systemImage: "arrow.clockwise") { model.loadIndexManager() }
                    .disabled(model.isWorking)
            }
            Text(model.indexSummary).textSelection(.enabled)
            Label("Reconciliation preview is read-only. Disconnected or unverified sources are not removals.", systemImage: "info.circle")
                .foregroundStyle(.secondary)
            if model.indexReconciliationAuthorizedAtStartup
                && model.indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY" {
                Button("Run authorized synthetic reconcile / resume", systemImage: "arrow.triangle.2.circlepath") {
                    model.reconcileIndex()
                }
                .disabled(model.isWorking)
            } else {
                Label("Status is informational; reconciliation remains unavailable without independently validated startup authorization.", systemImage: "lock.circle")
                    .foregroundStyle(.secondary)
                Text("Index counts and capabilities never grant permission to mutate the index.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Label("Activation and rollback are status-only.", systemImage: "checkmark.shield")
                .foregroundStyle(.secondary)
            Spacer()
        }
        .padding(24)
    }
}
