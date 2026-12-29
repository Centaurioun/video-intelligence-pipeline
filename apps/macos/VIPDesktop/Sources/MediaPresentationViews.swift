import SwiftUI

struct MediaHitCardView: View {
    let hit: PresentedMediaHit
    let isSelected: Bool
    let image: CGImage?
    let onSelect: () -> Void
    @FocusState private var focusedControl: Bool?
    private var rankLabel: String { String(format: "Rank %d · %.3f", hit.rank, hit.score) }
    var body: some View {
        Button(action: onSelect) {
            VStack(alignment: .leading, spacing: 8) {
                if let image { Image(decorative: image, scale: 1).resizable().scaledToFit().frame(maxHeight: 150) }
                else { ContentUnavailableView("Preview \(hit.sample.mediaState.rawValue.lowercased())", systemImage: "photo") .frame(height: 110) }
                Text(rankLabel).font(.caption2).foregroundStyle(.secondary)
                Text(hit.title).font(.headline).lineLimit(2)
                Text(hit.detail).font(.caption).foregroundStyle(.secondary)
                Text(verbatim: SourceTimingFormatting.sampleTiming(
                    pts: hit.sample.pts, timebaseNumerator: hit.sample.timebaseNum, timebaseDenominator: hit.sample.timebaseDen
                ))
                    .font(.caption2).foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, alignment: .leading).padding(10)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: 10,
            badgeStyle: .topTrailing,
            unselectedFill: Color.secondary.opacity(0.08),
            selectedFill: Color.accentColor.opacity(0.14)
        )
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

struct MediaHitListRow: View {
    let hit: PresentedMediaHit
    let isSelected: Bool
    let image: CGImage?
    let onSelect: () -> Void
    @FocusState private var focusedControl: Bool?
    private var rankLabel: String { String(format: "Rank %d · %.3f", hit.rank, hit.score) }
    var body: some View {
        Button(action: onSelect) {
            HStack(spacing: 12) {
                if let image { Image(decorative: image, scale: 1).resizable().scaledToFill().frame(width: 112, height: 64).clipped() }
                else { Image(systemName: "film").frame(width: 112, height: 64) }
                VStack(alignment: .leading, spacing: 4) {
                    Text(rankLabel).font(.caption2).foregroundStyle(.secondary)
                    Text(hit.title).font(.headline)
                    Text(hit.detail).font(.caption).foregroundStyle(.secondary)
                    Text(verbatim: "\(hit.sample.mediaState.rawValue) · \(SourceTimingFormatting.sampleTiming(pts: hit.sample.pts, timebaseNumerator: hit.sample.timebaseNum, timebaseDenominator: hit.sample.timebaseDen, includeTimebaseLabel: false))").font(.caption2).foregroundStyle(.secondary)
                }
                Spacer()
            }
            .padding(8)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .personalSelectableSurface(
            isSelected: isSelected,
            focusValue: true,
            focused: $focusedControl,
            cornerRadius: 8,
            badgeStyle: .inlineTrailing,
            unselectedFill: .clear,
            selectedFill: Color.accentColor.opacity(0.14)
        )
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
}

struct MediaHitStrip: View {
    let hits: [PresentedMediaHit]
    let selectedKey: HitKey?
    let imageFor: (PresentedMediaHit) -> CGImage?
    let onSelect: (HitKey) -> Void
    var body: some View {
        ScrollView(.horizontal) {
            HStack(alignment: .top, spacing: 10) {
                ForEach(hits) { hit in
                    MediaHitCardView(hit: hit, isSelected: hit.key == selectedKey, image: imageFor(hit), onSelect: { onSelect(hit.key) })
                        .frame(width: 190)
                }
            }.padding(.vertical, 4)
        }
    }
}

struct MediaHitContactSheet: View {
    let hits: [PresentedMediaHit]
    let selectedKey: HitKey?
    let columns: Int
    let imageFor: (PresentedMediaHit) -> CGImage?
    let onSelect: (HitKey) -> Void
    private var grid: [GridItem] { Array(repeating: GridItem(.flexible(), spacing: 10), count: max(1, columns)) }
    var body: some View {
        LazyVGrid(columns: grid, alignment: .leading, spacing: 10) {
            ForEach(hits) { hit in
                MediaHitCardView(hit: hit, isSelected: hit.key == selectedKey, image: imageFor(hit), onSelect: { onSelect(hit.key) })
            }
        }
    }
}

struct MediaPresentationStatusView: View {
    let status: String
    let isSearching: Bool
    var body: some View {
        HStack(spacing: 8) {
            if isSearching { ProgressView().controlSize(.small) }
            Text(status).font(.caption).foregroundStyle(.secondary)
        }.accessibilityElement(children: .combine)
    }
}
