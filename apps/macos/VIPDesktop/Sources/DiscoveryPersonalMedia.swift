import Foundation

extension DiscoveryModel {
    func mediaExchange<Result: Decodable>(_ operation: String, arguments: [String: Any],
                               settings: BridgeStartupSettings, as resultType: Result.Type) async throws
        -> (status: String, requestID: String, result: Result?) {
        ensureBridgeAccessLease()
        let bridge = self.bridge
        let argumentBox = BridgeRequestArgumentsBox(arguments)
        let exchange = try await Task.detached {
            try await bridge.performOnIOWorker {
                try bridge.runCorrelated(settings: settings, operation: operation, arguments: argumentBox.arguments)
            }
        }.value
        let envelope = try JSONDecoder().decode(RawMediaEnvelope.self, from: exchange.data)
        guard envelope.protocol_version == 1, envelope.request_id == exchange.requestID,
              let requestID = envelope.request_id, !requestID.isEmpty else {
            throw BridgeError.invalidPayload
        }
        let result: Result?
        if let wireResult = envelope.result {
            let resultData = try JSONEncoder().encode(wireResult)
            result = try JSONDecoder().decode(Result.self, from: resultData)
        } else { result = nil }
        return (envelope.status, requestID, result)
    }

    func requestVisibleMedia(for hits: [PersonalLocalSearchHit],
                                     acceptance: PersonalLocalSearchAcceptance,
                                     settings: BridgeStartupSettings, contextID: UUID) async {
        guard mediaPresentationStartupConfiguration != nil,
              livePersonalLocalMediaAcceptance == acceptance else { return }
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        let visibleHits = Array(hits.prefix(8))
        personalLocalMediaStatus = "Loading cached visuals for visible ranked results…"
        for hit in visibleHits {
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, personalLocalAcceptance == acceptance,
                  personalLocalHits.contains(where: { $0.id == hit.id }) else { return }
            await loadMedia(for: hit, acceptance: acceptance, settings: settings,
                            contextID: contextID, generation: generation, profile: "CARD")
        }
        if generation == mediaRequestGeneration {
            personalLocalMediaStatus = personalLocalCardImageIdentities.isEmpty
                ? "Ranked source-window results are preserved; cached visual media is unavailable."
                : "Cached visuals are bound to each accepted source window."
        }
    }

    func requestSelectedMedia(for hit: PersonalLocalSearchHit,
                                      acceptance: PersonalLocalSearchAcceptance, sampleID: String? = nil,
                                      generation: UInt64, settings: BridgeStartupSettings, contextID: UUID,
                                      requestedIndex: Int? = nil) async {
        guard mediaPresentationStartupConfiguration != nil,
              livePersonalLocalMediaAcceptance == acceptance,
              generation == mediaRequestGeneration else { return }
        await loadMedia(for: hit, acceptance: acceptance, settings: settings,
                        contextID: contextID, generation: generation,
                        profile: "SELECTED", sampleID: sampleID, requestedIndex: requestedIndex)
    }

    private func publishMediaImage(
        _ identity: MediaImageRequestIdentity, for hit: PersonalLocalSearchHit,
        sample: MediaSample, requestedIndex: Int?
    ) {
        if sample.profile == "CARD" {
            personalLocalCardImageIdentities[hit.id] = identity
        } else {
            selectedPersonalLocalImageHitID = hit.id
            selectedPersonalLocalImageIdentity = identity
            if let requestedIndex { personalLocalMediaSelectionIndex[hit.id] = requestedIndex }
            else if let selectedSamples = personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
                    let admittedIndex = selectedSamples.firstIndex(of: sample) {
                personalLocalMediaSelectionIndex[hit.id] = admittedIndex
            }
            personalLocalMediaStatus = "Admitted selected visual · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
        }
    }

    private func loadMedia(for hit: PersonalLocalSearchHit, acceptance: PersonalLocalSearchAcceptance,
                           settings: BridgeStartupSettings, contextID: UUID, generation: UInt64,
                           profile: String, sampleID: String? = nil, requestedIndex: Int? = nil) async {
        let request = VisualRequest(generation: generation, contextID: contextID, settings: settings, acceptance: acceptance)
        do {
            let scope = try mediaScope(for: hit, acceptance: acceptance)
            let scopeData = try JSONEncoder().encode(scope)
            let scopeObject = try JSONSerialization.jsonObject(with: scopeData)
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scopeObject, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard acceptsVisual(request, profile: profile, hit: hit) else { return }
            guard manifest.status == "OK", let result = manifest.result,
                  let admittedSamples = try result.admittedWindows(in: scope) else {
                reportUnavailable(profile)
                return
            }
            personalLocalMediaSamples[hit.id] = admittedSamples
            guard let (sample, derivativeID) = availableSample(
                admittedSamples, profile: profile, sampleID: sampleID, hit: hit
            ) else { return }
            let imageResponse = try await mediaExchange("media_image", arguments: [
                "scope": scopeObject, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard acceptsVisual(request, profile: profile, hit: hit) else { return }
            guard imageResponse.status == "OK",
                  let data = imageResponse.result?.admittedBytes(
                      scope: scope, sample: sample, commitment: result.manifest_commitment_sha256
                  ),
                  personalLocalHits.contains(where: { $0.id == hit.id }) else {
                reportUnavailable(profile)
                return
            }
            guard case .window(let key) = scope else { return }
            let identity = MediaImageRequestIdentity(hit: key, sample: sample, generation: generation)
            mediaImageCache.select(identity)
            let decoded = await mediaImageCache.image(for: identity, descriptor: MediaImageDescriptor(sample: sample), data: data)
            guard visualIsCurrent(request) else { return }
            guard decoded != nil else {
                reportUnavailable(profile)
                return
            }
            publishMediaImage(identity, for: hit, sample: sample, requestedIndex: requestedIndex)
        } catch {
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedPersonalLocalHit?.id == hit.id else { return }
            personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
        }
    }

    private struct VisualRequest {
        let generation: UInt64
        let contextID: UUID
        let settings: BridgeStartupSettings
        let acceptance: PersonalLocalSearchAcceptance
    }

    private func visualIsCurrent(_ request: VisualRequest) -> Bool {
        guard request.generation == mediaRequestGeneration, request.contextID == startupContextID
           , request.settings == startupSettings, personalLocalAcceptance == request.acceptance
           , livePersonalLocalMediaAcceptance == request.acceptance else { return false }
        return true
    }

    private func acceptsVisual(_ request: VisualRequest, profile: String, hit: PersonalLocalSearchHit) -> Bool {
        visualIsCurrent(request) && (profile == "CARD" || selectedPersonalLocalHit?.id == hit.id)
    }

    private func reportUnavailable(_ profile: String) {
        if profile == "SELECTED" {
            personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
        }
    }

    private func availableSample(
        _ admittedSamples: [MediaSample], profile: String, sampleID: String?, hit: PersonalLocalSearchHit
    ) -> (MediaSample, String)? {
        guard let sample = admittedSamples.first(where: {
            $0.profile == profile && $0.mediaState == .ready && (sampleID == nil || $0.sampleID == sampleID)
        }),
              let derivativeID = sample.derivativeID else {
            if profile == "SELECTED",
               selectedPersonalLocalHit?.id == hit.id {
                personalLocalMediaStatus = "Selected visual sample is unavailable; previous admitted image remains selected."
            }
            return nil
        }
        return (sample, derivativeID)
    }
}
