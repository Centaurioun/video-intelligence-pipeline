import CoreGraphics
import Foundation

extension DiscoveryModel {
    var sourceMediaImageIdentity: MediaImageRequestIdentity? {
        guard let identity = selectedSource?.presentationIdentity else { return nil }
        return sourceMediaImageIdentities[identity]
    }

    var sourceMediaLoadingMore: Bool {
        sourceMediaLoadingMoreIdentity == selectedSource?.presentationIdentity
    }

    func personalLocalCardImage(for hit: PersonalLocalSearchHit) -> CGImage? {
        guard let identity = personalLocalCardImageIdentities[hit.id] else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func selectedPersonalLocalImage(for hit: PersonalLocalSearchHit) -> CGImage? {
        guard selectedPersonalLocalImageHitID == hit.id,
              let identity = selectedPersonalLocalImageIdentity else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaImage(for source: BridgeSource) -> CGImage? {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let identity = sourceMediaImageIdentity,
              case .source(let key) = identity.scope,
              key.streamIndex == Int64(source.stream_index),
              key.occurrenceID == source.occurrence_id,
              key.sourceRevisionID == source.revision_id,
              key.sourceSHA256 == source.source_sha256 else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaThumbnail(for source: BridgeSource, sample: MediaSample) -> CGImage? {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              sourceMediaManifestCommitments[source.presentationIdentity] == sample.parentCommitmentSHA256,
              let identity = sourceMediaSampleImageIdentities[source.presentationIdentity]?[sample.sampleID],
              case .source(let key) = identity.scope,
              key.streamIndex == Int64(source.stream_index), key.occurrenceID == source.occurrence_id,
              key.sourceRevisionID == source.revision_id, key.sourceSHA256 == source.source_sha256 else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaHasMoreSamples(for source: BridgeSource) -> Bool {
        sourceMediaNextOffsets[source.presentationIdentity] != nil
    }

    func sourceMediaVisibleGroup(for source: BridgeSource) -> Int {
        sourceMediaVisibleGroupIndices[source.presentationIdentity] ?? 0
    }

    func sourceMediaVisibleGroupRevision(for source: BridgeSource) -> UInt64 {
        sourceMediaVisibleGroupRevisions[source.presentationIdentity] ?? 0
    }

    func sourceMediaVisibleTiles(for source: BridgeSource) -> [LibrarySourceSampleTile] {
        LibrarySourceSampleGroups.project(
            samples: sourceMediaSamples[source.presentationIdentity] ?? [],
            sourceIdentity: source.presentationIdentity,
            groupIndex: sourceMediaVisibleGroup(for: source)
        )
    }

    func sourceMediaGroupCount(for source: BridgeSource) -> Int {
        let count = sourceMediaSamples[source.presentationIdentity]?.count ?? 0
        return max(1, (count + LibrarySourceSampleGroups.maximumVisibleSamples - 1) / LibrarySourceSampleGroups.maximumVisibleSamples)
    }

    func moveSourceMediaGroup(_ delta: Int, for source: BridgeSource) {
        let identity = source.presentationIdentity
        let next = min(max(0, sourceMediaVisibleGroup(for: source) + delta), sourceMediaGroupCount(for: source) - 1)
        setSourceMediaVisibleGroup(next, for: identity)
    }

    func setSourceMediaVisibleGroup(_ next: Int, for identity: LibrarySourcePresentationIdentity) {
        let current = sourceMediaVisibleGroupIndices[identity] ?? 0
        guard next != current else { return }
        hoveredSourceSampleIdentity = nil
        var visibleGroups = sourceMediaVisibleGroupIndices
        visibleGroups[identity] = next
        sourceMediaVisibleGroupIndices = visibleGroups
        var revisions = sourceMediaVisibleGroupRevisions
        revisions[identity] = (revisions[identity] ?? 0) &+ 1
        sourceMediaVisibleGroupRevisions = revisions
    }

    func selectedSourceMediaSampleIdentity(for source: BridgeSource) -> LibrarySourceSamplePresentationIdentity? {
        guard let samples = sourceMediaSamples[source.presentationIdentity],
              let index = sourceMediaSelectionIndex[source.presentationIdentity], samples.indices.contains(index) else { return nil }
        return LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: samples[index].sampleID)
    }

    func selectSourceMediaSample(_ tile: LibrarySourceSampleTile, for source: BridgeSource) {
        guard tile.identity.source == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity],
              samples.indices.contains(tile.globalIndex), samples[tile.globalIndex] == tile.sample,
              tile.identity.sampleID == tile.sample.sampleID,
              LibrarySourceSampleGroups.visibleRange(sampleCount: samples.count, groupIndex: sourceMediaVisibleGroup(for: source)).contains(tile.globalIndex) else { return }
        selectSourceMediaSample(tile.globalIndex, for: source)
    }

    func moveSourceMediaSelection(by delta: Int, for source: BridgeSource) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity], !samples.isEmpty else { return }
        let current = sourceMediaSelectionIndex[source.presentationIdentity] ?? 0
        guard let next = ResearchFocusPresentation.steppedSampleIndex(current: current, delta: delta, count: samples.count) else { return }
        selectSourceMediaSample(next, for: source)
    }

    func setHoveredSourceSample(
        _ tile: LibrarySourceSampleTile?, groupIndex: Int, groupRevision: UInt64,
        interactionRevision: UInt64, for source: BridgeSource
    ) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              groupIndex == sourceMediaVisibleGroup(for: source),
              groupRevision == sourceMediaVisibleGroupRevision(for: source),
              interactionRevision == sourceMediaInteractionRevision else { return }
        guard let tile else {
            hoveredSourceSampleIdentity = nil
            return
        }
        guard sourceMediaVisibleTiles(for: source).contains(tile),
              sourceMediaThumbnail(for: source, sample: tile.sample) != nil else {
            hoveredSourceSampleIdentity = nil
            return
        }
        hoveredSourceSampleIdentity = tile.identity
    }

    func sourceMediaDisplayPresentation(for source: BridgeSource) -> LibrarySourceMediaDisplayPresentation? {
        if let hoveredSourceSampleIdentity, hoveredSourceSampleIdentity.source == source.presentationIdentity,
           let sample = sourceMediaSamples[source.presentationIdentity]?.first(where: { $0.sampleID == hoveredSourceSampleIdentity.sampleID }),
           let image = sourceMediaThumbnail(for: source, sample: sample) {
            return LibrarySourceMediaDisplayPresentation(image: image,
                identity: hoveredSourceSampleIdentity, sample: sample, isHover: true)
        }
        if let samples = sourceMediaSamples[source.presentationIdentity],
           let index = sourceMediaSelectionIndex[source.presentationIdentity], samples.indices.contains(index),
           let image = sourceMediaThumbnail(for: source, sample: samples[index]) {
            return LibrarySourceMediaDisplayPresentation(image: image,
                identity: LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: samples[index].sampleID),
                sample: samples[index], isHover: false)
        }
        guard let image = sourceMediaImage(for: source) else { return nil }
        let samples = sourceMediaSamples[source.presentationIdentity] ?? []
        let selectedIndex = sourceMediaSelectionIndex[source.presentationIdentity]
        let sample = selectedIndex.flatMap { samples.indices.contains($0) ? samples[$0] : nil }
        let identity = sample.map { LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: $0.sampleID) }
        return LibrarySourceMediaDisplayPresentation(image: image, identity: identity, sample: sample, isHover: false)
    }

    func sourceMediaDisplayImage(for source: BridgeSource) -> CGImage? {
        sourceMediaDisplayPresentation(for: source)?.image
    }
}
