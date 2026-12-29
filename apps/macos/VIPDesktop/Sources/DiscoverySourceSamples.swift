import Foundation

extension DiscoveryModel {
    func loadMoreSourceMediaSamples(for source: BridgeSource) {
        let presentationIdentity = source.presentationIdentity
        guard selectedSource?.presentationIdentity == presentationIdentity,
              let offset = sourceMediaNextOffsets[presentationIdentity],
              let key = sourceMediaScopeKeys[presentationIdentity],
              let commitment = sourceMediaManifestCommitments[presentationIdentity],
              sourceMediaLoadingMoreIdentity == nil, !isWorking else { return }
        sourceMediaLoadingMoreIdentity = presentationIdentity
        sourceMediaRequestGeneration &+= 1
        let generation = sourceMediaRequestGeneration
        let contextID = startupContextID
        let settings = startupSettings
        Task {
            defer {
                if generation == sourceMediaRequestGeneration, contextID == startupContextID,
                   sourceMediaLoadingMoreIdentity == presentationIdentity {
                    sourceMediaLoadingMoreIdentity = nil
                }
            }
            do {
                let scope = MediaScope.source(key)
                let page = try await mediaExchange("media_manifest", arguments: [
                    "scope": try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope)),
                    "limit": 8, "offset": offset,
                ], settings: settings, as: MediaManifestPayload.self)
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
                guard let records = page.result?.samples else {
                    sourceMediaStatus = "Next SOURCE manifest page unavailable or invalid; current samples remain selected."
                    return
                }
                let (minimumNextOffset, overflow) = offset.addingReportingOverflow(records.count)
                guard page.status == "OK", page.result?.status == "OK", page.result?.scope == scope,
                      page.result?.limit == 8, page.result?.offset == offset,
                      page.result?.manifest_commitment_sha256 == commitment,
                      records.count <= 8, !overflow,
                      page.result?.next_offset.map({ $0 > offset && $0 >= minimumNextOffset }) ?? true else {
                    sourceMediaStatus = "Next SOURCE manifest page unavailable or invalid; current samples remain selected."
                    return
                }
                let selected = records.filter { $0.profile == "SELECTED" }
                let current = sourceMediaSamples[presentationIdentity] ?? []
                guard selected.allSatisfy({ $0.parentCommitmentSHA256 == commitment }),
                      Set((current + selected).map(\.sampleID)).count == current.count + selected.count,
                      selected.first.map({ first in current.last.map { $0.pts <= first.pts } ?? true }) ?? true,
                      zip(selected, selected.dropFirst()).allSatisfy({ pair in pair.0.pts <= pair.1.pts }) else {
                    sourceMediaStatus = "Next SOURCE manifest page did not continue verified order."
                    return
                }
                for sample in selected { try sample.validate(for: scope) }
                sourceMediaSamples[presentationIdentity] = current + selected
                sourceMediaNextOffsets[presentationIdentity] = page.result?.next_offset
                for (index, sample) in selected.enumerated() {
                    await loadSourceMediaImage(source: source, sample: sample,
                                              sampleIndex: current.count + index, scope: key,
                                              manifestCommitment: commitment, generation: generation,
                                              contextID: contextID, settings: settings, publishStatus: false)
                }
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity,
                      sourceMediaLoadingMoreIdentity == presentationIdentity else { return }
                sourceMediaStatus = "Loaded \(selected.count) more admitted SOURCE samples · source-native PTS order."
            } catch {
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
                sourceMediaStatus = "Next SOURCE manifest page unavailable: \(error.localizedDescription)"
            }
        }
    }

    func requestSourceMedia(for source: BridgeSource) async {
        guard mediaPresentationStartupConfiguration != nil,
              source.occurrence_identity_state == "VERIFIED",
              selectedSource?.presentationIdentity == source.presentationIdentity else { return }
        let generation = sourceMediaRequestGeneration
        let contextID = startupContextID
        let settings = startupSettings
        do {
            guard let key = try await catalogSourceKey(
                source, generation: generation, contextID: contextID, settings: settings
            ) else { return }
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            let presentationIdentity = source.presentationIdentity
            sourceMediaScopeKeys[presentationIdentity] = key
            let scope = MediaScope.source(key)
            let scopeObject = try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope))
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scopeObject, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard let (ordered, manifestCommitment) = try admitSourceManifest(
                manifest, scope: scope, presentationIdentity: presentationIdentity
            ) else { return }
            sourceMediaPendingSelectionIndex[presentationIdentity] = 0
            sourceMediaStatus = "Loading admitted SOURCE filmstrip…"
            for (index, sample) in ordered.enumerated() {
                await loadSourceMediaImage(source: source, sample: sample, sampleIndex: index,
                                           scope: key, manifestCommitment: manifestCommitment,
                                           generation: generation, contextID: contextID, settings: settings,
                                           publishStatus: false)
            }
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
            mediaImageCache.select(sourceMediaImageIdentities[presentationIdentity])
            if sourceMediaImageIdentity != nil, sourceMediaSelectionIndex[presentationIdentity] == 0 {
                let sample = ordered[0]
                sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
            } else {
                sourceMediaStatus = "Admitted SOURCE image unavailable at the first sample; select an available sample to retry."
            }
            if sourceMediaNextOffsets[presentationIdentity] != nil {
                sourceMediaStatus += " · first \(ordered.count) ordered SOURCE samples shown; more are available on request."
            }
        } catch {
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID else { return }
            sourceMediaStatus = "Admitted source visual unavailable: \(error.localizedDescription)"
        }
    }

    private func catalogSourceKey(
        _ source: BridgeSource, generation: UInt64, contextID: UUID, settings: BridgeStartupSettings
    ) async throws -> SourceKey? {
        var matchingKey: SourceKey?
        var offset = 0
        repeat {
            let page = try await mediaExchange("media_catalog", arguments: [
                "filter": [:], "limit": 50, "offset": offset,
            ], settings: settings, as: MediaCatalogPayload.self)
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings,
                  selectedSource?.presentationIdentity == source.presentationIdentity else { return nil }
            guard page.status == "OK", page.result?.status == "OK", let result = page.result else {
                sourceMediaStatus = "No verified SOURCE identity was available for this source."
                return nil
            }
            guard result.offset == offset, result.items.count <= 50 else {
                sourceMediaStatus = "SOURCE catalog page identity was invalid."
                return nil
            }
            matchingKey = result.items.compactMap(\.source_key).first(where: {
                $0.occurrenceID == source.occurrence_id &&
                $0.sourceRevisionID == source.revision_id &&
                $0.sourceSHA256 == source.source_sha256 &&
                $0.streamIndex == Int64(source.stream_index)
            })
            guard matchingKey == nil, let next = result.next_offset else { break }
            guard next > offset else {
                sourceMediaStatus = "SOURCE catalog pagination did not make forward progress."
                return nil
            }
            offset = next
        } while offset < 1_000_000
        guard let key = matchingKey else {
            sourceMediaStatus = "No verified SOURCE identity was available for this source."
            return nil
        }
        return key
    }

    private func admitSourceManifest(
        _ manifest: (status: String, requestID: String, result: MediaManifestPayload?), scope: MediaScope, presentationIdentity: LibrarySourcePresentationIdentity
    ) throws -> ([MediaSample], String)? {
        guard manifest.status == "OK", manifest.result?.status == "OK",
              manifest.result?.scope == scope, manifest.result?.limit == 8,
              manifest.result?.offset == 0,
              let manifestCommitment = manifest.result?.manifest_commitment_sha256,
              let samples = manifest.result?.samples, samples.count <= 8,
              manifest.result?.next_offset.map({ $0 > 0 && $0 >= samples.count }) ?? true else {
            sourceMediaStatus = "No selected source samples are available."
            return nil
        }
        guard isValidSHA256(manifestCommitment),
              samples.allSatisfy({ $0.parentCommitmentSHA256 == manifestCommitment }) else {
            sourceMediaStatus = "Source manifest commitment was invalid."
            return nil
        }
        sourceMediaManifestCommitments[presentationIdentity] = manifestCommitment
        sourceMediaNextOffsets[presentationIdentity] = manifest.result?.next_offset
        let ordered = samples.filter { $0.profile == "SELECTED" }
        guard ordered.count <= 8,
              Set(ordered.map(\.sampleID)).count == ordered.count,
              zip(ordered, ordered.dropFirst()).allSatisfy({ $0.pts <= $1.pts }) else {
            sourceMediaStatus = "Source manifest order or sample identity was invalid."
            return nil
        }
        for sample in ordered { try sample.validate(for: scope) }
        sourceMediaSamples[presentationIdentity] = ordered
        guard !ordered.isEmpty else {
            sourceMediaStatus = "No selected source samples are available."
            return nil
        }
        return (ordered, manifestCommitment)
    }
}
