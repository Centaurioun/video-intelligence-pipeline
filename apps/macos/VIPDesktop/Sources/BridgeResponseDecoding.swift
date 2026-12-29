import Foundation
import AVKit
import CryptoKit
import CoreFoundation

private struct PersonalLocalB22SearchPayload: Decodable {
    let query_id: String
    let snapshot_sha256: String
    let query_sha256: String
    let compatibility_sha256: String
    let hits: [PersonalLocalSearchHit]
}

func decodePersonalLocalSearchResponse(
    from data: Data, expectedRequestID: String, submittedQuery: String, requestedTopK: Int? = nil
) throws -> PersonalLocalSearchResponse {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard envelope.protocol_version == 1, envelope.request_id == expectedRequestID else {
        throw BridgeError.responseMismatch
    }
    guard ["OK", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
        throw BridgeError.invalidEnvelope
    }
    try checkSearchStatus(envelope, allowEmptyCode: true)
    guard let resultSpan else { throw BridgeError.invalidPayload }
    guard envelope.status == "OK",
          let resultValue = envelope.result,
          case let .object(resultObject) = resultValue,
          Set(resultObject.keys) == Set(["query_id", "snapshot_sha256", "query_sha256",
                                         "compatibility_sha256", "hits"]) else { throw BridgeError.invalidPayload }
    let rawResult = Data(Array(data)[resultSpan])
    try validatePersonalLocalIntegerFields(in: rawResult)
    let payload = try JSONDecoder().decode(PersonalLocalB22SearchPayload.self, from: rawResult)
    let response = PersonalLocalSearchResponse(
        status: "OK", error_code: nil, query: nil,
        query_id: payload.query_id, snapshot_sha256: payload.snapshot_sha256,
        query_sha256: payload.query_sha256, compatibility_sha256: payload.compatibility_sha256,
        hits: payload.hits
    )
    try validateSearchResponse(response, submittedDigest: querySHA256(submittedQuery), requestedTopK: requestedTopK)
    return response
}

private func validateSearchResponse(
    _ response: PersonalLocalSearchResponse, submittedDigest: String, requestedTopK: Int?
) throws {
    guard response.status == "OK",
          let queryID = response.query_id, !queryID.isEmpty,
          isValidSHA256(response.snapshot_sha256 ?? ""),
          isValidSHA256(response.compatibility_sha256 ?? ""),
          response.query_sha256 == submittedDigest,
          isValidSHA256(response.query_sha256 ?? ""),
          response.hits.count <= (requestedTopK ?? 100) else {
        throw BridgeError.invalidPayload
    }
    for (index, hit) in response.hits.enumerated() {
        guard hit.rank == index + 1, hit.score.isFinite, (-1...1).contains(hit.score),
              !hit.generation_id.isEmpty, !hit.revision_id.isEmpty, hit.row_id >= 0,
              hit.expected_ordinal >= 0, !hit.window_fingerprint.isEmpty,
              !hit.occurrence_id.isEmpty, !hit.source_revision_id.isEmpty,
              isValidSHA256(hit.source_sha256), hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive, hit.timebase_num > 0, hit.timebase_den > 0,
              !hit.processor_receipt.isEmpty, !hit.policy.isEmpty,
              ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"].contains(hit.evidence_class) else {
            throw BridgeError.invalidPayload
        }
    }
}

private func searchHits(in resultData: Data) throws -> [[String: Any]] {
    guard let object = try JSONSerialization.jsonObject(with: resultData) as? [String: Any],
          let hits = object["hits"] as? [[String: Any]] else { throw BridgeError.invalidPayload }
    return hits
}

private func requireIntegerFields(_ fields: [String], in hit: [String: Any]) throws {
    for field in fields {
        guard let number = hit[field] as? NSNumber,
              CFGetTypeID(number) != CFBooleanGetTypeID(),
              !["f", "d"].contains(String(cString: number.objCType)) else {
            throw BridgeError.invalidPayload
        }
    }
}

private func validatePersonalLocalIntegerFields(in resultData: Data) throws {
    let exactHitFields: Set<String> = [
        "rank", "score", "generation_id", "revision_id", "row_id", "expected_ordinal",
        "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256",
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
        "processor_receipt", "policy", "evidence_class", "binding_eligible",
    ]
    let integerFields = ["rank", "row_id", "expected_ordinal", "stream_index", "start_pts",
                         "end_pts_exclusive", "timebase_num", "timebase_den"]
    for hit in try searchHits(in: resultData) {
        guard Set(hit.keys) == exactHitFields else { throw BridgeError.invalidPayload }
        try requireIntegerFields(integerFields, in: hit)
    }
}

func decodeActualPilotVideoSearchResponse(
    from data: Data, expectedRequestID: String, requestedTopK: Int? = nil
) throws -> BridgeEnvelope {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let rawEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard rawEnvelope.protocol_version == 1, rawEnvelope.request_id == expectedRequestID,
          ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(rawEnvelope.status) else {
        throw BridgeError.responseMismatch
    }
    try checkSearchStatus(rawEnvelope, allowEmptyCode: false)
    guard let resultSpan else { throw BridgeError.invalidPayload }
    let rawResult = Data(Array(data)[resultSpan])
    try validateActualPilotVideoIntegerFields(in: rawResult)
    let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
    guard let hits = envelope.result?.hits, hits.count <= (requestedTopK ?? 100) else {
        throw BridgeError.invalidPayload
    }
    let validEvidenceClasses: Set<String> = [
        "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE",
    ]
    for (index, hit) in hits.enumerated() {
        let effectiveGenerationID = hit.generation_id.isEmpty ? (envelope.result?.generation_id ?? "") : hit.generation_id
        let effectiveRevisionID = hit.revision_id.isEmpty ? (envelope.result?.revision_id ?? "") : hit.revision_id
        guard hit.rank == index + 1,
              hit.score.isFinite,
              !effectiveGenerationID.isEmpty,
              !effectiveRevisionID.isEmpty,
              !hit.window_fingerprint.isEmpty,
              isValidSHA256(hit.source_sha256),
              hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive,
              hit.timebase_num > 0,
              hit.timebase_den > 0,
              validEvidenceClasses.contains(hit.evidence_class) else {
            throw BridgeError.invalidPayload
        }
    }
    return envelope
}

private func validateActualPilotVideoIntegerFields(in resultData: Data) throws {
    let requiredIntegerFields = [
        "rank", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    ]
    let optionalIntegerFields = ["vector_row_id", "row_id", "expected_ordinal"]
    for hit in try searchHits(in: resultData) {
        try requireIntegerFields(requiredIntegerFields + optionalIntegerFields.filter { hit[$0] != nil }, in: hit)
    }
}

func decodePersonalLocalPlaybackResponse(
    from data: Data, expectedRequestID: String, occurrenceID: String, sourceRevisionID: String
) throws -> PersonalLocalPlaybackResponse {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard envelope.protocol_version == 1, envelope.request_id == expectedRequestID,
          ["OK", "UNAVAILABLE", "ERROR"].contains(envelope.status) else {
        throw BridgeError.responseMismatch
    }
    if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }
    guard let resultSpan else { throw BridgeError.transportFailure(envelope.status) }
    let response = try JSONDecoder().decode(
        PersonalLocalPlaybackResponse.self, from: Data(Array(data)[resultSpan])
    )
    try validatePlayback(response, status: envelope.status, occurrenceID: occurrenceID, revision: sourceRevisionID)
    return response
}

private func validatePlayback(
    _ response: PersonalLocalPlaybackResponse, status: String, occurrenceID: String, revision: String
) throws {
    guard response.status == status else { throw BridgeError.invalidPayload }
    if response.status == "ERROR" || response.status == "UNAVAILABLE" {
        throw BridgeError.operationFailure(response.error_code ?? response.status)
    }
    guard response.status == "OK", response.availability == "AVAILABLE",
          response.error_code == nil,
          response.occurrence_id == occurrenceID,
          response.occurrence_identity_state == "VERIFIED",
          response.custody_state == "PRESERVED",
          response.source_revision_id == revision,
          response.playback_identity_continuity == "NOT_ESTABLISHED",
          let locator = response.source_locator, locator.hasPrefix("/") else {
        throw BridgeError.invalidPayload
    }
}

func sourceIdentityPlaybackArguments(occurrenceID: String, sourceRevisionID: String) -> [String: String] {
    ["occurrence_id": occurrenceID, "source_revision_id": sourceRevisionID]
}

/// Converts source-native PTS to seconds using the declared rational timebase.
/// This does not infer nominal frame rate or alter the source coordinates.
func sourcePTSAsCMTime(pts: Int, timebaseNumerator: Int, timebaseDenominator: Int) -> CMTime? {
    guard timebaseNumerator > 0, timebaseDenominator > 0,
          timebaseNumerator <= Int(Int32.max), timebaseDenominator <= Int(Int32.max) else { return nil }
    let ticks = CMTime(value: Int64(pts), timescale: Int32(timebaseDenominator))
    let time = CMTimeMultiplyByRatio(ticks, multiplier: Int32(timebaseNumerator), divisor: 1)
    return CMTIME_IS_NUMERIC(time) ? time : nil
}

@MainActor
final class PythonBridgePersonalLocalDiscoveryClient: PersonalLocalDiscoveryClient {
    private let bridge: PythonBridge
    private let settings: BridgeStartupSettings
    private let startupContextID: UUID
    private let onSearchStarted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration) -> Void)?
    private let onSearchAccepted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String, String) -> Void)?
    private let onSearchUnavailable: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String) -> Void)?

    init(
        bridge: PythonBridge,
        settings: BridgeStartupSettings,
        startupContextID: UUID = UUID(),
        onSearchStarted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration) -> Void)? = nil,
        onSearchAccepted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String, String) -> Void)? = nil,
        onSearchUnavailable: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String) -> Void)? = nil
    ) {
        self.bridge = bridge
        self.settings = settings
        self.startupContextID = startupContextID
        self.onSearchStarted = onSearchStarted
        self.onSearchAccepted = onSearchAccepted
        self.onSearchUnavailable = onSearchUnavailable
    }

    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
        guard let configuration = settings.personalLocalLibrarySearchConfiguration else { throw BridgeError.invalidPayload }
        let operationID = UUID()
        onSearchStarted?(operationID, startupContextID, configuration)
        let bridge = self.bridge
        let settings = self.settings
        do {
            let (requestID, data) = try await Task.detached {
                return try await bridge.performOnIOWorker {
                    try bridge.searchPersonalLocalLibrary(query: query, topK: topK, settings: settings)
                }
            }.value
            let response = try decodePersonalLocalSearchResponse(
                from: data, expectedRequestID: requestID, submittedQuery: query, requestedTopK: topK
            )
            let queryDigest = querySHA256(query)
            guard response.query_sha256 == queryDigest else { throw BridgeError.invalidPayload }
            onSearchAccepted?(operationID, startupContextID, configuration, requestID, queryDigest)
            return response
        } catch {
            onSearchUnavailable?(operationID, startupContextID, configuration, String(describing: error))
            throw error
        }
    }

    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
        guard settings.personalLocalLibrarySearchConfiguration != nil else { throw BridgeError.invalidPayload }
        let bridge = self.bridge
        let settings = self.settings
        let (requestID, data) = try await Task.detached {
            return try await bridge.performOnIOWorker {
                try bridge.sourceIdentityPlayback(
                    occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID, settings: settings
                )
            }
        }.value
        return try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: requestID, occurrenceID: occurrenceID,
            sourceRevisionID: sourceRevisionID
        )
    }
}

func querySHA256(_ query: String) -> String {
    SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
}

func isValidSHA256(_ value: String) -> Bool {
    value.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
}

private func checkSearchStatus(_ envelope: RawBridgeTransportEnvelope, allowEmptyCode: Bool) throws {
    if let code = envelope.error_code { throw BridgeError.transportFailure(code) }
    guard ["ERROR", "UNAVAILABLE"].contains(envelope.status) else { return }
    guard case let .object(result)? = envelope.result,
          case let .string(status)? = result["status"], status == envelope.status else {
        throw BridgeError.transportFailure(envelope.status)
    }
    throw BridgeError.operationFailure(searchErrorCode(result["error_code"], fallback: status, allowEmpty: allowEmptyCode))
}

private func searchErrorCode(_ value: PersonalLocalJSONValue?, fallback: String, allowEmpty: Bool) -> String {
    guard case let .string(code)? = value, allowEmpty || !code.isEmpty else { return fallback }
    return code
}
