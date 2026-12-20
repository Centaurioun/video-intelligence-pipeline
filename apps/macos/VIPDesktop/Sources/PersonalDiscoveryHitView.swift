import AppKit
import SwiftUI

struct PersonalDiscoveryResults: View {
    let hits: [ManagedLibraryReply.Hit]
    let presentation: WorkspacePresentation
    let selected: String?
    let hasSearched: Bool
    let previewImages: [String: NSImage]
    let onSelect: (String) -> Void
    let onPlay: (ManagedLibraryReply.Hit) -> Void
    let onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)?

    init(
        hits: [ManagedLibraryReply.Hit],
        presentation: WorkspacePresentation,
        selected: String?,
        hasSearched: Bool,
        previewImages: [String: NSImage] = [:],
        onSelect: @escaping (String) -> Void,
        onPlay: @escaping (ManagedLibraryReply.Hit) -> Void,
        onSaveToCollection: ((ManagedLibraryReply.Hit) -> Void)? = nil
    ) {
        self.hits = hits
        self.presentation = presentation
        self.selected = selected
        self.hasSearched = hasSearched
        self.previewImages = previewImages
        self.onSelect = onSelect
        self.onPlay = onPlay
        self.onSaveToCollection = onSaveToCollection
    }

    private func item(_ hit: ManagedLibraryReply.Hit, compact: Bool) -> some View {
        PersonalDiscoveryHitView(
            hit: hit,
            compact: compact,
            layout: presentation.layout,
            selected: selected == hit.id,
            previewImage: previewImages[hit.id],
            onSelect: { onSelect(hit.id) },
            onPlay: { onPlay(hit) },
            onSaveToCollection: onSaveToCollection.map { handler in { handler(hit) } }
        )
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(presentation.layout == .gallery ? "Visual browsing" :
                 presentation.layout == .research ? "Evidence results" : "Search results")
                .font(.headline).padding(.horizontal, 12)
            if hits.isEmpty {
                Text(hasSearched ? "No matching moments found. Try a different search." : "Search this library to find matching moments.")
                    .foregroundStyle(.secondary).padding(12)
            } else {
                WorkspaceItems(items: hits, display: presentation.display) { hit in
                    item(hit, compact: false)
                } row: { hit in
                    item(hit, compact: true)
                }
            }
        }
    }
}

struct PersonalDiscoveryHitView: View {
    let hit: ManagedLibraryReply.Hit
    let compact: Bool
    let layout: WorkspaceLayout
    let selected: Bool
    let previewImage: NSImage?
    let onSelect: () -> Void
    let onPlay: () -> Void
    let onSaveToCollection: (() -> Void)?

    init(
        hit: ManagedLibraryReply.Hit,
        compact: Bool,
        layout: WorkspaceLayout,
        selected: Bool,
        previewImage: NSImage? = nil,
        onSelect: @escaping () -> Void,
        onPlay: @escaping () -> Void,
        onSaveToCollection: (() -> Void)? = nil
    ) {
        self.hit = hit
        self.compact = compact
        self.layout = layout
        self.selected = selected
        self.previewImage = previewImage
        self.onSelect = onSelect
        self.onPlay = onPlay
        self.onSaveToCollection = onSaveToCollection
    }

    private var seconds: Double? {
        guard hit.timebase_den > 0, hit.timebase_num > 0 else { return nil }
        return Double(hit.start_pts) * Double(hit.timebase_num) / Double(hit.timebase_den)
    }

    private var title: String {
        seconds.map { String(format: "Candidate at %.1f s", $0) } ?? "Candidate moment"
    }

    var body: some View {
        VStack(alignment: .leading, spacing: compact ? 3 : 9) {
            Button(action: onSelect) {
                VStack(alignment: .leading, spacing: 6) {
                    if !compact && (layout == .gallery || layout == .discovery || layout == .research) {
                        if let previewImage {
                            Image(nsImage: previewImage)
                                .resizable()
                                .scaledToFit()
                                .frame(maxWidth: .infinity, maxHeight: 120)
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                        } else if layout == .gallery {
                            Label("Source preview unavailable", systemImage: "photo")
                                .font(.caption).foregroundStyle(.secondary)
                                .frame(maxWidth: .infinity, minHeight: 72)
                                .background(.quaternary, in: RoundedRectangle(cornerRadius: 8))
                        }
                    }
                    Text(title).font(.headline)
                    Text(hit.occurrence_id).font(.caption).lineLimit(1)
                    if layout == .research {
                        Text("Score \(hit.score, specifier: "%.3f")")
                        Text("PTS \(hit.start_pts)–\(hit.end_pts_exclusive) · \(hit.timebase_num)/\(hit.timebase_den)")
                            .font(.caption.monospaced())
                    }
                }.frame(maxWidth: .infinity, alignment: .leading).contentShape(Rectangle())
            }.buttonStyle(.plain)
            HStack(spacing: 8) {
                Button("Play original", systemImage: "play.fill", action: onPlay)
                if let onSaveToCollection {
                    Button("Save", systemImage: "bookmark", action: onSaveToCollection)
                        .controlSize(.small)
                }
            }
        }
        .padding(compact ? 5 : 12)
        .background(selected ? Color.accentColor.opacity(0.12) : Color.secondary.opacity(0.06),
                    in: RoundedRectangle(cornerRadius: 8))
    }
}
