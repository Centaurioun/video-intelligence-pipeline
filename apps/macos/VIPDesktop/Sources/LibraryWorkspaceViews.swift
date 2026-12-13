import SwiftUI

struct LibraryWorkspaceView: View {
    @ObservedObject var model: DiscoveryModel
    var body: some View {
        VStack(spacing: 0) {
            WorkspacePresentationControls(presentation: $model.workspacePresentation)
            AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Text("Video Library").font(.title2.weight(.semibold))
                        Spacer()
                        Button("Refresh", systemImage: "arrow.clockwise") { model.loadLibrary() }
                            .disabled(model.isWorking)
                    }
                    Text("Manifest-backed browsing works independently of AI search.")
                        .font(.caption).foregroundStyle(.secondary)
                    WorkspaceItems(
                        items: model.sources,
                        display: model.workspacePresentation.display,
                        card: { sourcePresentation($0) },
                        row: { sourcePresentation($0) }
                    )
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
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            } inspection: {
                VStack(alignment: .leading, spacing: 14) {
                    Text("Inspector").font(.title3.weight(.semibold))
                    Text("Visual preview").font(.headline)
                    if let source = model.selectedSource {
                        Text("Revision \(source.revision_id)").font(.caption).textSelection(.enabled)
                        Text("Source \(source.source_availability) · index \(source.index_evidence_state)")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if let image = model.libraryPreviewImage {
                        Image(nsImage: image).resizable().scaledToFit()
                            .accessibilityLabel("Cached visual preview; requested offsets are not native PTS")
                    } else {
                        ContentUnavailableView("No cached preview", systemImage: "photo", description: Text("A preview appears only when the selected source revision has an admitted cache."))
                    }
                    Text(model.libraryPreviewStatus).font(.caption).foregroundStyle(.secondary)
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
            }
        }
    }

    private func sourcePresentation(_ source: BridgeSource) -> LibrarySourcePresentation {
        LibrarySourcePresentation(
            source: source,
            isSelected: model.selectedSource?.id == source.id,
            isWorking: model.isWorking,
            display: model.workspacePresentation.display,
            onSelect: { model.selectLibrarySource(source) },
            onPreview: { model.loadLibraryPreview(source) },
            onPlay: { model.playLibrarySource(source) }
        )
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
                    List(model.savedSelections) { selection in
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
            if model.indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY" {
                Button("Run authorized synthetic reconcile / resume", systemImage: "arrow.triangle.2.circlepath") {
                    model.reconcileIndex()
                }
                .disabled(model.isWorking)
            } else {
                Label("Synthetic reconcile/recovery execution is unavailable without valid trusted startup authorization.", systemImage: "lock.circle")
                    .foregroundStyle(.secondary)
                Text("Set VIP_FVS_SYNTHETIC_RECOVERY_CONFIG before launch. It binds the previous/current manifests, recovery plan, journal and permitted index root.")
                    .font(.caption).foregroundStyle(.secondary)
            }
            Label("Activation and rollback are status-only.", systemImage: "checkmark.shield")
                .foregroundStyle(.secondary)
            Spacer()
        }
        .padding(24)
    }
}
