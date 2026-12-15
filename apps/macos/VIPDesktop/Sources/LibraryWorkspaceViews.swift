import SwiftUI

struct LibraryWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var filter = LibraryPageFilter()
    private var filteredSources: [BridgeSource] { model.sources.filter(filter.matches) }
    var body: some View {
        VStack(spacing: 0) {
            WorkspacePresentationControls(presentation: $model.workspacePresentation)
            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                ScrollView {
                    VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Text("Video Library").font(.title2.weight(.semibold))
                        Spacer()
                        Button("Refresh", systemImage: "arrow.clockwise") { model.loadLibrary() }
                            .disabled(model.isWorking)
                    }
                    Text("Manifest-backed browsing works independently of AI search.")
                        .font(.caption).foregroundStyle(.secondary)
                    Text(model.librarySnapshot.scope.disclosure)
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
                    TextField("Filter current page by occurrence or revision", text: $filter.text)
                        .textFieldStyle(.roundedBorder)
                    HStack {
                        availabilityMenu("Source", selection: $filter.sourceAvailability, values: Array(Set(model.sources.map(\.source_availability))).sorted())
                        availabilityMenu("Index", selection: $filter.indexEvidenceState, values: Array(Set(model.sources.map(\.index_evidence_state))).sorted())
                        availabilityMenu("Cached contact sheet", selection: $filter.contactSheetAvailability, values: Array(Set(model.sources.map(\.preview_availability))).sorted())
                        Button("Clear filters") { filter = LibraryPageFilter() }.disabled(filter.isEmpty)
                        Spacer()
                        Text("\(filteredSources.count) of \(model.sources.count) rows on this page")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if filteredSources.isEmpty {
                        ContentUnavailableView(
                            filter.isEmpty ? "No sources on this page" : "No sources match current page filters",
                            systemImage: "line.3.horizontal.decrease.circle",
                            description: Text("Filters apply only to the currently loaded page.")
                        )
                    } else {
                        WorkspaceItems(
                            items: filteredSources,
                            display: model.workspacePresentation.display,
                            identity: { AnyHashable($0.presentationIdentity) },
                            card: { sourcePresentation($0) },
                            row: { sourcePresentation($0) }
                        )
                    }
                    HStack {
                        Button("Previous") { model.loadLibrary(direction: .previous) }
                            .disabled(model.libraryPage.requestedOffset(.previous) == nil || model.isWorking)
                        Button("Next") { model.loadLibrary(direction: .next) }
                            .disabled(model.libraryPage.requestedOffset(.next) == nil || model.isWorking)
                        Text(model.libraryPage.rangeLabel)
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    }
                    .padding(14)
                    .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            } inspection: {
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                    Text("Inspector").font(.title3.weight(.semibold))
                    Text("Visual preview").font(.headline)
                    if model.selectedSource.map({ !filter.matches($0) }) == true {
                        Text("Selected source is outside current page filter")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if let source = model.selectedSource {
                        Text("Revision \(source.revision_id)").font(.caption).textSelection(.enabled)
                        Text("Source \(source.source_availability) · index \(source.index_evidence_state)")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if let source = model.selectedSource {
                        if let display = model.sourceMediaDisplayPresentation(for: source) {
                            Image(decorative: display.image, scale: 1).resizable().scaledToFit()
                                .accessibilityLabel("Admitted visual for the exact SOURCE catalog identity")
                            if display.isHover, let sample = display.sample {
                                Text("Hover preview · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen) · committed selection unchanged")
                                    .font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                            }
                        } else if model.sourceMediaStatus.hasPrefix("Requesting")
                                    || model.sourceMediaStatus.hasPrefix("Loading") {
                            ProgressView(model.sourceMediaStatus)
                        } else {
                            ContentUnavailableView("Admitted SOURCE imagery unavailable", systemImage: "photo",
                                                  description: Text(model.sourceMediaStatus))
                        }
                        if let samples = model.sourceMediaSamples[source.presentationIdentity], !samples.isEmpty {
                            let index = model.sourceMediaSelectionIndex[source.presentationIdentity] ?? 0
                            let groupIndex = model.sourceMediaVisibleGroup(for: source)
                            let groupRevision = model.sourceMediaVisibleGroupRevision(for: source)
                            let interactionRevision = model.sourceMediaInteractionRevision
                            let visibleTiles = model.sourceMediaVisibleTiles(for: source)
                            sourceSampleOverview(source: source, tiles: visibleTiles,
                                                 selectedIdentity: model.selectedSourceMediaSampleIdentity(for: source),
                                                 groupIndex: groupIndex, groupRevision: groupRevision,
                                                 interactionRevision: interactionRevision)
                            let groupCount = model.sourceMediaGroupCount(for: source)
                            if groupCount > 1 {
                                HStack {
                                    Button("Previous sample group") { model.moveSourceMediaGroup(-1, for: source) }
                                        .disabled(groupIndex == 0)
                                    let range = LibrarySourceSampleGroups.visibleRange(sampleCount: samples.count, groupIndex: groupIndex)
                                    Text("Samples \(range.lowerBound + 1)…\(range.upperBound) of \(samples.count)")
                                        .font(.caption.monospacedDigit())
                                    Button("Next sample group") { model.moveSourceMediaGroup(1, for: source) }
                                        .disabled(groupIndex + 1 >= groupCount)
                                }
                            }
                            if samples.indices.contains(index) {
                                HStack {
                                    Button("Previous sample") { model.selectSourceMediaSample(index - 1, for: source) }
                                        .disabled(index == 0 || model.isWorking)
                                    Text("PTS \(samples[index].pts) · timebase \(samples[index].timebaseNum)/\(samples[index].timebaseDen)")
                                        .font(.caption.monospacedDigit())
                                    Button("Next sample") { model.selectSourceMediaSample(index + 1, for: source) }
                                        .disabled(index + 1 >= samples.count || model.isWorking)
                                }
                            }
                            if model.sourceMediaHasMoreSamples(for: source) {
                                Button(model.sourceMediaLoadingMore ? "Loading next samples…" : "Load next 8 SOURCE samples") {
                                    model.loadMoreSourceMediaSamples(for: source)
                                }
                                .disabled(model.sourceMediaLoadingMore || model.isWorking)
                            }
                        }
                        Text(model.sourceMediaStatus).font(.caption).foregroundStyle(.secondary)
                    }
                    if let image = model.libraryPreviewImage {
                        Image(nsImage: image).resizable().scaledToFit()
                            .accessibilityLabel("Cached visual preview; requested offsets are not native PTS")
                    } else if model.selectedSource == nil {
                        ContentUnavailableView("No cached preview", systemImage: "photo", description: Text("A preview appears only when the selected source revision has an admitted cache."))
                    }
                    if let metadata = model.libraryPreviewPresentation.metadata {
                        Text("\(metadata.kind == "FILMSTRIP" ? "Filmstrip" : "Contact sheet") · requested offsets: \(metadata.requestedOffsets.map { String(format: "%.2f", $0) }.joined(separator: ", ")) s · not native PTS")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Text(model.libraryPreviewStatus).font(.caption).foregroundStyle(.secondary)
                    HStack {
                        Button("Contact sheet") { if let source = model.selectedSource { model.loadLibraryPreview(source, kind: "CONTACT_SHEET") } }
                            .disabled(model.isWorking || model.selectedSource?.occurrence_id == nil || model.selectedSource?.occurrence_identity_state != "VERIFIED")
                        Button("Filmstrip") { if let source = model.selectedSource { model.loadLibraryPreview(source, kind: "FILMSTRIP") } }
                            .disabled(model.isWorking || model.selectedSource?.occurrence_id == nil || model.selectedSource?.occurrence_identity_state != "VERIFIED")
                    }
                    if let source = model.selectedSource,
                       model.ownsPlayer(for: .library(source.presentationIdentity)) {
                        if let player = model.player { NativePlayerView(player: player).frame(minHeight: 220) }
                        Text(model.previewStatus).font(.caption).foregroundStyle(.secondary)
                    } else {
                        Text("Playback not requested for this source.").font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    }
                    .padding(16)
                    .frame(maxWidth: .infinity, alignment: .topLeading)
                }
            }
        }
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
        return Button { model.selectSourceMediaSample(tile, for: source) } label: {
            VStack(spacing: 4) {
                if let image = model.sourceMediaThumbnail(for: source, sample: sample) {
                    Image(decorative: image, scale: 1).resizable().scaledToFit().frame(height: 58)
                } else {
                    Label("Unavailable", systemImage: "photo")
                        .font(.caption2).frame(maxWidth: .infinity, minHeight: 58)
                }
                Text("PTS \(sample.pts) · \(sample.timebaseNum)/\(sample.timebaseDen)")
                    .font(.caption2.monospacedDigit())
            }
            .padding(5)
            .overlay(RoundedRectangle(cornerRadius: 5)
                .stroke(tile.identity == selectedIdentity ? Color.accentColor : Color.clear, lineWidth: 2))
        }
        .buttonStyle(.plain)
        .accessibilityLabel("SOURCE sample PTS \(sample.pts), timebase \(sample.timebaseNum) over \(sample.timebaseDen)")
        .accessibilityAddTraits(tile.identity == selectedIdentity ? .isSelected : [])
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
    var body: some View {
        HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 12) {
                Text("Collections").font(.title2.weight(.semibold))
                HStack {
                    TextField("Collection name", text: $model.collectionTitle)
                        .textFieldStyle(.roundedBorder)
                    Button("Save") { model.createCollection() }
                        .disabled(model.isWorking || model.collectionTitle.trimmingCharacters(in: .whitespaces).isEmpty)
                }
                List(model.collections) { item in
                    Button {
                        model.openCollection(item)
                    } label: {
                        Label(item.title, systemImage: "rectangle.stack")
                    }
                    .buttonStyle(.plain)
                }
                Button("Refresh collections", systemImage: "arrow.clockwise") { model.loadCollections() }
                    .disabled(model.isWorking)
            }
            .padding(20).frame(minWidth: 300)
            Divider()
            VStack(alignment: .leading, spacing: 14) {
                if model.selectedCollection != nil {
                    HStack {
                        TextField("Collection name", text: $model.collectionTitle).textFieldStyle(.roundedBorder)
                        Button("Rename") { model.renameCollection() }.disabled(model.isWorking)
                    }
                    Text("Saved occurrence, revision, content digest, stream and native PTS remain unchanged when source or index availability changes.")
                        .font(.caption).foregroundStyle(.secondary)
                    List {
                        Section("Saved WINDOW references · historical") {
                            ForEach(model.savedWindowReferences) { reference in
                                VStack(alignment: .leading, spacing: 5) {
                                    Text("\(reference.original_query) · rank \(reference.original_rank) · score \(reference.score)")
                                        .font(.subheadline.weight(.medium))
                                    Text("Occurrence \(reference.hit_key.occurrenceID) · revision \(reference.hit_key.sourceRevisionID) · SHA-256 \(reference.hit_key.sourceSHA256) · stream \(reference.hit_key.streamIndex)")
                                        .font(.caption.monospaced()).textSelection(.enabled)
                                    Text("PTS \(reference.hit_key.startPTS)..<\(reference.hit_key.endPTSExclusive) · timebase \(reference.hit_key.timebaseNum)/\(reference.hit_key.timebaseDen) · \(reference.evidence_class)")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Text("Historical source identity; current availability and seek eligibility are not established.")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Button("Remove saved WINDOW reference", systemImage: "bookmark.slash") {
                                        model.removeWindowReference(reference)
                                    }
                                    .buttonStyle(.borderless).disabled(model.isWorking)
                                }
                                .padding(.vertical, 5)
                            }
                        }
                        Section("Point selections") {
                            ForEach(model.savedSelections) { selection in
                                VStack(alignment: .leading, spacing: 5) {
                                    Text("PTS \(selection.pts) · timebase \(selection.timebase_num)/\(selection.timebase_den) · stream \(selection.stream_index)")
                                        .font(.subheadline.weight(.medium))
                                    Text("Source \(selection.source_availability ?? "NOT_OBSERVED") · saved identity \(selection.current_identity_state ?? "NOT_OBSERVED") · index \(selection.index_evidence_state ?? "NOT_OBSERVED")")
                                        .font(.caption).foregroundStyle(.secondary)
                                    Button("Remove from collection", systemImage: "bookmark.slash") {
                                        model.removeSelection(selection)
                                    }
                                    .buttonStyle(.borderless).disabled(model.isWorking)
                                }
                                .padding(.vertical, 5)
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
