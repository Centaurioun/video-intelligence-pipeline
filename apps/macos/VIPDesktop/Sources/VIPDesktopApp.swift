import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit

private let maximumBridgeLineBytes = 65_536

protocol BridgeChildController: AnyObject {
    var isRunning: Bool { get }
    func start(configuration: BridgeLaunchConfiguration) throws -> UUID
    func writeRequest(_ request: Data, generation: UUID) throws
    func readChunk(generation: UUID) throws -> Data
    func interruptAndWait(timeout: TimeInterval, generation: UUID?) -> Bool
    func cleanupAfterExit(generation: UUID?)
}

private final class ProcessBridgeChildController: BridgeChildController {
    private let lock = NSLock()
    private var process: Process?
    private var input: FileHandle?
    private var output: FileHandle?
    private var stderrPipe: Pipe?
    private var launchConfiguration: BridgeLaunchConfiguration?
    private var generation: UUID?

    var isRunning: Bool {
        lock.lock(); defer { lock.unlock() }
        return process?.isRunning == true
    }

    func start(configuration: BridgeLaunchConfiguration) throws -> UUID {
        lock.lock()
        let existing = process
        let reusable = existing?.isRunning == true && launchConfiguration == configuration
        let existingGeneration = generation
        lock.unlock()
        if reusable, let existingGeneration { return existingGeneration }
        if existing?.isRunning == true, !interruptAndWait(timeout: 5, generation: existingGeneration) { throw BridgeError.childExitTimedOut }
        cleanupAfterExit(generation: existingGeneration)

        let child = Process()
        child.executableURL = URL(fileURLWithPath: configuration.executable)
        child.arguments = configuration.arguments
        child.environment = configuration.environment
        let stdin = Pipe(), stdout = Pipe(), stderr = Pipe()
        child.standardInput = stdin
        child.standardOutput = stdout
        child.standardError = stderr
        try child.run()
        lock.lock()
        process = child
        input = stdin.fileHandleForWriting
        output = stdout.fileHandleForReading
        stderrPipe = stderr
        launchConfiguration = configuration
        generation = UUID()
        let startedGeneration = generation!
        lock.unlock()
        let stderrReader = stderr.fileHandleForReading
        DispatchQueue.global(qos: .utility).async { while !stderrReader.availableData.isEmpty { } }
        return startedGeneration
    }

    func writeRequest(_ request: Data, generation expectedGeneration: UUID) throws {
        lock.lock()
        let child = process, writer = input, currentGeneration = generation
        lock.unlock()
        guard currentGeneration == expectedGeneration else { throw BridgeError.staleOperation }
        guard child?.isRunning == true, let writer else { throw BridgeError.notRunning }
        try writer.write(contentsOf: request)
    }

    func readChunk(generation expectedGeneration: UUID) throws -> Data {
        lock.lock(); let child = process, reader = output, currentGeneration = generation; lock.unlock()
        guard currentGeneration == expectedGeneration else { throw BridgeError.staleOperation }
        guard child?.isRunning == true, let reader else { throw BridgeError.notRunning }
        return reader.availableData
    }

    func interruptAndWait(timeout: TimeInterval, generation expectedGeneration: UUID? = nil) -> Bool {
        lock.lock()
        let child = process, currentGeneration = generation
        lock.unlock()
        if let expectedGeneration, expectedGeneration != currentGeneration { return true }
        guard let child else { return true }
        guard child.isRunning else { cleanupAfterExit(generation: currentGeneration); return true }
        let exited = DispatchSemaphore(value: 0)
        child.terminationHandler = { _ in exited.signal() }
        if child.isRunning { child.terminate() }
        guard exited.wait(timeout: .now() + timeout) == .success || !child.isRunning else { return false }
        guard !child.isRunning else { return false }
        cleanupAfterExit(generation: currentGeneration)
        return true
    }

    func cleanupAfterExit(generation expectedGeneration: UUID? = nil) {
        lock.lock()
        if let expectedGeneration, expectedGeneration != generation { lock.unlock(); return }
        let oldInput = input, oldOutput = output, oldStderr = stderrPipe
        process = nil; input = nil; output = nil; stderrPipe = nil; launchConfiguration = nil; generation = nil
        lock.unlock()
        try? oldInput?.close(); try? oldOutput?.close(); try? oldStderr?.fileHandleForReading.close()
    }
}

struct BridgeStartupSettings: Equatable, Sendable {
    var pythonPath: String = ""
    var projectRoot: String = ""
    var manifestPath: String = ""
    var indexRoot: String = ""
    var modelProfilePath: String = ""
    var sourceManifestPaths: [String] = []
    var expectedAttestationSHA256: String = ""
    var allowedInventoryRoot: String = ""
    var attributeVerifiedOccurrences: Bool = true
    var hybridConfigPath: String = ""
    var videoConfigPath: String = ""
    var realEG2ModelRoot: String = ""
    var realEG2ReceiptPath: String = ""
    var expectedRealEG2ReceiptSHA256: String = ""
    var localV2Selected: Bool = false
    var localV2ConfigPath: String = ""
    var expectedLocalV2ConfigSHA256: String = ""
    var personalLocalLibrarySearchConfiguration: PersonalLocalLibrarySearchStartupConfiguration?
}

struct PersonalLocalLibrarySearchStartupConfiguration: Equatable, Sendable {
    let authorizationRecord: String
    let authorizationSHA256: String
    let modelRoot: String
    let modelRevision: String
    let weightsSHA256: String
    let processorDigest: String

    fileprivate var arguments: [(String, String)] {
        [
            ("--personal-local-library-search-authorization-record", authorizationRecord),
            ("--expected-personal-local-library-search-authorization-sha256", authorizationSHA256),
            ("--personal-local-library-model-root", modelRoot),
            ("--personal-local-library-model-revision", modelRevision),
            ("--personal-local-library-weights-sha256", weightsSHA256),
            ("--personal-local-library-processor-digest", processorDigest),
        ]
    }

    static func parse(arguments: [String]) -> PersonalLocalLibrarySearchCapability {
        let recognized: Set<String> = [
            "--personal-local-library-search-authorization-record",
            "--expected-personal-local-library-search-authorization-sha256",
            "--personal-local-library-model-root",
            "--personal-local-library-model-revision",
            "--personal-local-library-weights-sha256",
            "--personal-local-library-processor-digest",
        ]
        var values: [String: String] = [:]
        var index = 0
        while index < arguments.count {
            let name = arguments[index]
            guard recognized.contains(name) else { index += 1; continue }
            guard index + 1 < arguments.count, !arguments[index + 1].hasPrefix("--"),
                  values[name] == nil else { return .invalid }
            values[name] = arguments[index + 1]
            index += 2
        }
        guard !values.isEmpty else { return .unconfigured }
        guard values.count == recognized.count,
              let authorizationRecord = values["--personal-local-library-search-authorization-record"],
              let authorizationSHA256 = values["--expected-personal-local-library-search-authorization-sha256"],
              let modelRoot = values["--personal-local-library-model-root"],
              let modelRevision = values["--personal-local-library-model-revision"],
              let weightsSHA256 = values["--personal-local-library-weights-sha256"],
              let processorDigest = values["--personal-local-library-processor-digest"],
              !authorizationRecord.isEmpty, !modelRoot.isEmpty, !modelRevision.isEmpty, !processorDigest.isEmpty,
              isSHA256(authorizationSHA256), isSHA256(weightsSHA256) else { return .invalid }
        return .configured(PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: authorizationRecord,
            authorizationSHA256: authorizationSHA256,
            modelRoot: modelRoot,
            modelRevision: modelRevision,
            weightsSHA256: weightsSHA256,
            processorDigest: processorDigest
        ))
    }

    private static func isSHA256(_ value: String) -> Bool {
        value.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}

enum PersonalLocalLibrarySearchCapability: Equatable, Sendable {
    case unconfigured
    case invalid
    case configured(PersonalLocalLibrarySearchStartupConfiguration)
    case operationallyAccepted(
        PersonalLocalLibrarySearchStartupConfiguration,
        requestID: String,
        startupContextID: UUID,
        querySHA256: String
    )
    case unavailableOrError(String, PersonalLocalLibrarySearchStartupConfiguration?)

    var startupConfiguration: PersonalLocalLibrarySearchStartupConfiguration? {
        switch self {
        case .configured(let configuration), .operationallyAccepted(let configuration, _, _, _): configuration
        case .unavailableOrError(_, let configuration): configuration
        case .unconfigured, .invalid: nil
        }
    }
}

struct BridgeLaunchConfiguration: Equatable, Sendable {
    let executable: String
    let arguments: [String]
    let environment: [String: String]
}

func makeBridgeLaunchConfiguration(settings: BridgeStartupSettings,
                                   parentEnvironment: [String: String]) -> BridgeLaunchConfiguration {
    let collections = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("collections.sqlite3").path
    let previewCache = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("preview-cache").path
    let playbackPolicy = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("source-playback-policy.json").path
    var arguments = ["-m", "vip_fvs.bridge", "--manifest", settings.manifestPath,
                     "--index-root", settings.indexRoot]
    let usesRealEG2 = !settings.realEG2ModelRoot.isEmpty
        || !settings.realEG2ReceiptPath.isEmpty
        || !settings.expectedRealEG2ReceiptSHA256.isEmpty
    if usesRealEG2 {
        if !settings.realEG2ModelRoot.isEmpty {
            arguments += ["--real-eg2-model-root", settings.realEG2ModelRoot]
        }
        if !settings.realEG2ReceiptPath.isEmpty {
            arguments += ["--real-eg2-receipt-json", settings.realEG2ReceiptPath]
        }
        if !settings.expectedRealEG2ReceiptSHA256.isEmpty {
            arguments += ["--expected-real-eg2-receipt-sha256", settings.expectedRealEG2ReceiptSHA256]
        }
    } else {
        arguments += ["--fake-embedder"]
    }
    if settings.localV2Selected { arguments.append("--local-v2-selected") }
    if !settings.localV2ConfigPath.isEmpty {
        arguments += ["--local-v2-config", settings.localV2ConfigPath]
    }
    if !settings.expectedLocalV2ConfigSHA256.isEmpty {
        arguments += ["--expected-local-v2-config-sha256", settings.expectedLocalV2ConfigSHA256]
    }
    if let personalLocalLibrarySearch = settings.personalLocalLibrarySearchConfiguration {
        for (name, value) in personalLocalLibrarySearch.arguments { arguments += [name, value] }
    }
    arguments += ["--collections-db", collections,
                  "--source-playback-policy", playbackPolicy,
                  "--preview-cache-root", previewCache]
    if settings.attributeVerifiedOccurrences {
        arguments += ["--attribute-verified-occurrences"]
    }
    if !settings.modelProfilePath.isEmpty {
        arguments += ["--model-profile-json", settings.modelProfilePath]
    }
    for sourceManifestPath in settings.sourceManifestPaths where !sourceManifestPath.isEmpty {
        arguments += ["--source-manifest-json", sourceManifestPath]
    }
    if !settings.expectedAttestationSHA256.isEmpty {
        arguments += ["--expected-attestation-sha256", settings.expectedAttestationSHA256]
    }
    if !settings.allowedInventoryRoot.isEmpty {
        arguments += ["--allowed-inventory-root", settings.allowedInventoryRoot]
    }
    if !settings.hybridConfigPath.isEmpty {
        arguments += ["--hybrid-config-json", settings.hybridConfigPath]
    }
    if !settings.videoConfigPath.isEmpty {
        arguments += ["--video-config-json", settings.videoConfigPath]
    }
    var environment = [
        "PYTHONPATH": ["\(settings.projectRoot)/src", "\(settings.projectRoot)/experiments"].joined(separator: ":"),
        "PYTHONNOUSERSITE": "1",
    ]
    for key in ["PATH", "TMPDIR", "LANG", "LC_ALL"] {
        if let value = parentEnvironment[key] { environment[key] = value }
    }
    return BridgeLaunchConfiguration(executable: settings.pythonPath, arguments: arguments, environment: environment)
}

func makeBridgeLaunchConfiguration(python: String, projectRoot: String, manifest: String,
                                   indexRoot: String, modelProfile: String,
                                   hybridConfigPath: String = "",
                                   videoConfigPath: String = "",
                                   parentEnvironment: [String: String]) -> BridgeLaunchConfiguration {
    makeBridgeLaunchConfiguration(
        settings: BridgeStartupSettings(
            pythonPath: python,
            projectRoot: projectRoot,
            manifestPath: manifest,
            indexRoot: indexRoot,
            modelProfilePath: modelProfile,
            hybridConfigPath: hybridConfigPath,
            videoConfigPath: videoConfigPath
        ),
        parentEnvironment: parentEnvironment
    )
}

struct BridgeEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: BridgeResult?
}

private struct RawBridgeTransportEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: PersonalLocalJSONValue?
}

private enum BridgeJSONValidationError: Error {
    case duplicateKey
    case malformed
}

private struct BridgeJSONSpanScanner {
    private static let maximumNestingDepth = 64
    private let bytes: [UInt8]
    private var index = 0

    init(_ data: Data) { bytes = Array(data) }

    mutating func resultSpan(required: Bool = true) throws -> Range<Int>? {
        skipWhitespace()
        guard peek == 0x7b else { throw BridgeJSONValidationError.malformed }
        let span = try object(capturingResult: true, depth: 0).result
        skipWhitespace()
        guard index == bytes.count else { throw BridgeJSONValidationError.malformed }
        if required && span == nil { throw BridgeJSONValidationError.malformed }
        return span
    }

    private var peek: UInt8? { index < bytes.count ? bytes[index] : nil }

    private mutating func skipWhitespace() {
        while let byte = peek, byte == 0x20 || byte == 0x09 || byte == 0x0a || byte == 0x0d { index += 1 }
    }

    private mutating func object(capturingResult: Bool = false, depth: Int) throws -> (end: Int, result: Range<Int>?) {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        guard consume(0x7b) else { throw BridgeJSONValidationError.malformed }
        skipWhitespace()
        var keys = Set<String>()
        var resultSpan: Range<Int>?
        if consume(0x7d) { return (index, nil) }
        while true {
            skipWhitespace()
            let keyBytes = try stringToken()
            let key = try JSONDecoder().decode(String.self, from: Data(keyBytes))
            guard keys.insert(key).inserted else { throw BridgeJSONValidationError.duplicateKey }
            skipWhitespace()
            guard consume(0x3a) else { throw BridgeJSONValidationError.malformed }
            skipWhitespace()
            let start = index
            let end = try value(depth: depth + 1)
            if capturingResult && key == "result" { resultSpan = start..<end }
            skipWhitespace()
            if consume(0x7d) { return (index, resultSpan) }
            guard consume(0x2c) else { throw BridgeJSONValidationError.malformed }
        }
    }

    private mutating func array(depth: Int) throws -> Int {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        guard consume(0x5b) else { throw BridgeJSONValidationError.malformed }
        skipWhitespace()
        if consume(0x5d) { return index }
        while true {
            _ = try value(depth: depth + 1)
            skipWhitespace()
            if consume(0x5d) { return index }
            guard consume(0x2c) else { throw BridgeJSONValidationError.malformed }
        }
    }

    private mutating func value(depth: Int) throws -> Int {
        skipWhitespace()
        switch peek {
        case 0x7b: return try object(depth: depth).end
        case 0x5b: return try array(depth: depth)
        case 0x22: _ = try stringToken(); return index
        case nil: throw BridgeJSONValidationError.malformed
        default:
            let start = index
            while let byte = peek,
                  byte != 0x20 && byte != 0x09 && byte != 0x0a && byte != 0x0d
                    && byte != 0x2c && byte != 0x5d && byte != 0x7d { index += 1 }
            guard index > start,
                  (try? JSONDecoder().decode(PersonalLocalJSONValue.self, from: Data(bytes[start..<index]))) != nil else {
                throw BridgeJSONValidationError.malformed
            }
            return index
        }
    }

    private mutating func stringToken() throws -> [UInt8] {
        let start = index
        guard consume(0x22) else { throw BridgeJSONValidationError.malformed }
        while let byte = peek {
            index += 1
            if byte == 0x5c {
                guard peek != nil else { throw BridgeJSONValidationError.malformed }
                index += 1
            } else if byte == 0x22 {
                return Array(bytes[start..<index])
            } else if byte < 0x20 {
                throw BridgeJSONValidationError.malformed
            }
        }
        throw BridgeJSONValidationError.malformed
    }

    private mutating func consume(_ byte: UInt8) -> Bool {
        guard peek == byte else { return false }
        index += 1
        return true
    }
}

func decodePersonalLocalSearchResponse(
    from data: Data, expectedRequestID: String, submittedQuery: String
) throws -> PersonalLocalSearchResponse {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard envelope.protocol_version == 1, envelope.request_id == expectedRequestID else {
        throw BridgeError.responseMismatch
    }
    guard ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
        throw BridgeError.invalidEnvelope
    }
    if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }
    if envelope.status == "ERROR" || envelope.status == "UNAVAILABLE" {
        if case let .object(resultObject)? = envelope.result,
           case let .string(operationStatus)? = resultObject["status"],
           operationStatus == envelope.status {
            if case let .string(code)? = resultObject["error_code"] { throw BridgeError.operationFailure(code) }
            throw BridgeError.operationFailure(operationStatus)
        }
        throw BridgeError.transportFailure(envelope.status)
    }
    guard let resultSpan else { throw BridgeError.invalidPayload }
    guard let resultValue = envelope.result,
          case let .object(resultObject) = resultValue,
          case let .string(operation)? = resultObject["operation"],
          operation == "personal-local-library-search" else {
        throw BridgeError.invalidPayload
    }
    let rawResult = Data(Array(data)[resultSpan])
    let response = try JSONDecoder().decode(PersonalLocalSearchResponse.self, from: rawResult)
    let submittedDigest = SHA256.hash(data: Data(submittedQuery.utf8))
        .map { String(format: "%02x", $0) }.joined()
    guard response.status == envelope.status,
          response.status == "OK" || response.status == "NO_MATCH",
          response.error_code == nil,
          response.status != "OK" || !response.hits.isEmpty,
          let queryID = response.query_id, !queryID.isEmpty,
          let snapshot = response.snapshot_sha256, !snapshot.isEmpty,
          let compatibility = response.compatibility_sha256, !compatibility.isEmpty,
          response.query_sha256 == submittedDigest,
          response.status != "NO_MATCH" || response.hits.isEmpty else {
        throw BridgeError.invalidPayload
    }
    return response
}

func decodePersonalLocalPlaybackResponse(
    from data: Data, expectedRequestID: String, occurrenceID: String, sourceRevisionID: String? = nil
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
    guard response.status == envelope.status else { throw BridgeError.invalidPayload }
    if response.status == "ERROR" || response.status == "UNAVAILABLE" {
        throw BridgeError.operationFailure(response.error_code ?? response.status)
    }
    guard response.status == "OK", response.availability == "AVAILABLE",
          response.error_code == nil,
          response.occurrence_id == occurrenceID,
          response.occurrence_identity_state == "VERIFIED",
          response.custody_state == "PRESERVED",
          sourceRevisionID == nil || response.source_revision_id == sourceRevisionID,
          let locator = response.source_locator, locator.hasPrefix("/") else {
        throw BridgeError.invalidPayload
    }
    return response
}

func sourceIdentityPlaybackArguments(occurrenceID: String, sourceRevisionID: String) -> [String: String] {
    ["occurrence_id": occurrenceID, "source_revision_id": sourceRevisionID]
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
                try bridge.searchPersonalLocalLibrary(query: query, topK: topK, settings: settings)
            }.value
            let response = try decodePersonalLocalSearchResponse(
                from: data, expectedRequestID: requestID, submittedQuery: query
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
            try bridge.sourceIdentityPlayback(
                occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID, settings: settings
            )
        }.value
        return try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: requestID, occurrenceID: occurrenceID,
            sourceRevisionID: sourceRevisionID
        )
    }
}

private func querySHA256(_ query: String) -> String {
    SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
}

private func isValidSHA256(_ value: String) -> Bool {
    value.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
}

enum DiscoveryResultOrigin: Equatable {
    case submittedQuery(DiscoverySubmission)
    case similarity(mode: String)
}

enum CachedPreviewByteAdmission {
    static let maximumBytes = 40 * 1024

    static func admittedData(_ encoded: String?) -> Data? {
        guard let encoded,
              let bytes = Data(base64Encoded: encoded),
              bytes.count <= maximumBytes else { return nil }
        return bytes
    }

    static func decodedImage(_ encoded: String?) -> NSImage? {
        guard let bytes = admittedData(encoded) else { return nil }
        return NSImage(data: bytes)
    }
}

struct BridgeResult: Decodable {
    let status: String?
    let index_availability: String?
    let error_code: String?
    let candidates: [BridgeCandidate]?
    let candidate: BridgeCandidate?
    let availability: String?
    let source_locator: String?
    let source_verification_state: String?
    let playback_identity_continuity: String?
    let preview_bytes_base64: String?
    let preview_kind: String?
    let requested_sample_offsets_seconds: [Double]?
    let timing_basis: String?
    let sources: [BridgeSource]?
    let collections: [BridgeCollection]?
    let collection: BridgeCollection?
    let selections: [BridgeSavedSelection]?
    let total: Int?
    let offset: Int?
    let index_evidence_state: String?
    let generation_id: String?
    let semantic_space_id: String?
    let source_count: Int?
    let reconciliation_preview: [[String: String]]?
    let mutation_capability: String?
    let activation_state: String?
    let frame_count: Int?
    let stream_index: Int?
    let layout: String?
    let representation_kind: String?
    let lexical_state: String?
    let metadata_snapshot_id: String?
    let original_query: String?
    let terminology: BridgeTerminology?
    let queries: [String]?
    let hits: [BridgeVideoHit]?
}

enum WorkspaceSection: String, CaseIterable, Identifiable {
    case search = "AI Search", library = "Video Library", collections = "Collections"
    case indexManager = "Index Manager", settings = "Settings"
    var id: String { rawValue }
    var symbol: String {
        switch self {
        case .search: "sparkle.magnifyingglass"
        case .library: "film.stack"
        case .collections: "rectangle.stack"
        case .indexManager: "externaldrive"
        case .settings: "gearshape"
        }
    }
}

struct BridgeSource: Decodable, Identifiable {
    let occurrence_id: String?
    let occurrence_identity_state: String?
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let source_availability: String
    let index_evidence_state: String
    let generation_id: String?
    let semantic_space_id: String?
    let preview_availability: String
    let playback_state: String
    var id: String { occurrence_id ?? revision_id }
    var presentationIdentity: LibrarySourcePresentationIdentity {
        LibrarySourcePresentationIdentity(
            occurrenceID: occurrence_id,
            occurrenceIdentityState: occurrence_identity_state,
            revisionID: revision_id,
            sourceSHA256: source_sha256,
            streamIndex: stream_index
        )
    }
}

struct BridgeCollection: Decodable, Identifiable {
    let collection_id: String
    let title: String
    let created_at: String
    let updated_at: String
    var id: String { collection_id }
}

struct BridgeSavedSelection: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let occurrence_id: String
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let generation_id: String?
    let semantic_space_id: String?
    let source_availability: String?
    let current_identity_state: String?
    let index_evidence_state: String?
    var id: String { selection_id }
}

struct BridgeCandidate: Decodable, Identifiable {
    let candidate_ref: String?
    let source_revision_ref: String?
    let source_occurrence_ref: String?
    let query: String?
    let rank: Int?
    let score: Double?
    let candidate_type: String?
    let evidence_class: String?
    let source_sample_pts: Int?
    let source_timebase_num: Int?
    let source_timebase_den: Int?
    let selected_stream_index: Int?
    let stream_attribution_state: String?
    let occurrence_identity_state: String?
    let source_availability: String?
    let preview_availability: String?
    let interval_availability: String?
    let interval_start_pts: Int?
    let interval_end_pts_exclusive: Int?
    let interval_timebase_num: Int?
    let interval_timebase_den: Int?
    let interval_provenance: String?
    let point_key: String?
    let has_dense_evidence: Bool?
    let has_lexical_evidence: Bool?
    let dense_score: Double?
    let exact_term_matches: [String]?
    let source_revision_id: String?
    let occurrence_id: String?
    let binding_eligible: Bool?
    let location_kind: String?

    var id: String { candidate_ref ?? point_key ?? "candidate-\(rank ?? 0)" }

    var channelSummary: String? {
        guard let dense = has_dense_evidence, let lexical = has_lexical_evidence else { return nil }
        switch (dense, lexical) {
        case (true, true): return "Dense + Lexical (FTS5)"
        case (true, false): return "Dense only"
        case (false, true): return "Lexical only (FTS5)"
        case (false, false): return "No channel evidence"
        }
    }
}

/// Serializes all IO so a live reference context cannot be used concurrently or out of order.
final class PythonBridge: @unchecked Sendable {
    private let controller: BridgeChildController
    private let stateLock = NSLock()
    private var activeConfiguration: BridgeLaunchConfiguration?
    private var activeChildGeneration: UUID?
    private var responseBuffer = Data()
    private var responseBufferGeneration: UUID?
    private var requestCounter: UInt64 = 0
    private let operationOwnership = BridgeOperationOwnership()
    private let operationTimeout: TimeInterval
    private let childExitTimeout: TimeInterval

    init(
        controller: BridgeChildController = ProcessBridgeChildController(),
        operationTimeout: TimeInterval = 5,
        childExitTimeout: TimeInterval = 5
    ) {
        self.controller = controller
        self.operationTimeout = operationTimeout
        self.childExitTimeout = childExitTimeout
    }

    func start(settings: BridgeStartupSettings) throws {
        let configuration = makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ProcessInfo.processInfo.environment
        )
        try start(configuration: configuration)
    }

    func start(configuration: BridgeLaunchConfiguration) throws {
        let transition = try beginTransition()
        do {
            let generation = try controller.start(configuration: configuration)
            stateLock.lock()
            if responseBufferGeneration != generation { responseBuffer.removeAll(keepingCapacity: true) }
            responseBufferGeneration = generation
            activeConfiguration = configuration; activeChildGeneration = generation
            stateLock.unlock()
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
        } catch {
            if case BridgeError.childExitTimedOut = error {
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            }
            _ = operationOwnership.finishTransition(
                transition, configuration: nil, childRunning: controller.isRunning, success: false
            )
            throw error
        }
    }

    func run(settings: BridgeStartupSettings, operation: String, arguments: [String: Any]) throws -> Data {
        try withConfigurationBoundExchange(settings: settings, operation: operation, arguments: arguments).data
    }

    func search(query: String, topK: Int) throws -> Data {
        try exchange(operation: "search", arguments: ["query": query, "top_k": topK])
    }

    func searchHybrid(query: String, topK: Int = 10, perQueryTopK: Int = 10) throws -> Data {
        try exchange(operation: "search_hybrid", arguments: [
            "query": query, "top_k": topK, "per_query_top_k": perQueryTopK,
        ])
    }

    func searchVideo(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video", arguments: ["query": query, "top_k": topK])
    }

    func searchVideoV2(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video_v2", arguments: ["query": query, "top_k": topK])
    }

    func detail(candidateRef: String) throws -> Data {
        try exchange(operation: "candidate_detail", arguments: ["candidate_ref": candidateRef])
    }

    func sourcePlayback(candidateRef: String) throws -> Data {
        try exchange(operation: "source_playback", arguments: ["candidate_ref": candidateRef])
    }

    func cachedPreview(candidateRef: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview", arguments: [
            "candidate_ref": candidateRef, "preview_kind": kind,
        ])
    }

    func similarity(candidateRef: String, mode: String, topK: Int) throws -> Data {
        try exchange(operation: "similarity", arguments: [
            "candidate_ref": candidateRef, "mode": mode, "top_k": topK,
        ])
    }

    func library(limit: Int = 50, offset: Int = 0) throws -> Data {
        try exchange(operation: "library", arguments: ["limit": limit, "offset": offset])
    }

    func collectionList() throws -> Data {
        try exchange(operation: "collection_list", arguments: ["limit": 100, "offset": 0])
    }

    func collectionCreate(title: String) throws -> Data {
        try exchange(operation: "collection_create", arguments: ["title": title])
    }

    func collectionDetail(id: String) throws -> Data {
        try exchange(operation: "collection_detail", arguments: ["collection_id": id])
    }

    func collectionRename(id: String, title: String) throws -> Data {
        try exchange(operation: "collection_rename", arguments: ["collection_id": id, "title": title])
    }

    func collectionAddCandidate(collectionID: String, candidateRef: String) throws -> Data {
        try exchange(operation: "collection_add_candidate", arguments: [
            "collection_id": collectionID, "candidate_ref": candidateRef,
        ])
    }

    func collectionRemoveSelection(collectionID: String, selectionID: String) throws -> Data {
        try exchange(operation: "collection_remove_selection", arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func indexManager() throws -> Data {
        try exchange(operation: "index_manager", arguments: [:])
    }

    func indexManagerReconcile() throws -> Data {
        try exchange(operation: "index_manager_reconcile", arguments: [:])
    }

    func searchPersonalLocalLibrary(query: String, topK: Int, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "search_personal_local_library", arguments: [
            "query": query, "top_k": topK,
        ])
    }

    func sourceIdentityPlayback(occurrenceID: String) throws -> Data {
        try exchange(operation: "source_identity_playback", arguments: ["occurrence_id": occurrenceID])
    }

    func sourceIdentityPlayback(occurrenceID: String, sourceRevisionID: String, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "source_identity_playback", arguments: sourceIdentityPlaybackArguments(
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID
        ))
    }

    func cachedPreviewIdentity(occurrenceID: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview_identity", arguments: [
            "occurrence_id": occurrenceID, "preview_kind": kind,
        ])
    }

    func invalidatePresentation() { operationOwnership.invalidatePresentation() }

    func stop() -> BridgeShutdownDisposition {
        guard let transition = operationOwnership.beginTransition(seconds: operationTimeout) else {
            if operationOwnership.hasActiveExchange || operationOwnership.blockedDisposition != nil {
                return recoverAfterDrainTimeout()
            }
            return .drainTimedOut
        }
        let generation = currentChildGeneration()
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        guard exited else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
            return .childExitTimedOut
        }
        controller.cleanupAfterExit(generation: generation)
        clearActiveConfiguration()
        _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
        return .stopped
    }

    private func exchange(operation: String, arguments: [String: Any]) throws -> Data {
        try exchangeWithRequestID(operation: operation, arguments: arguments).data
    }

    private func exchangeWithRequestID(operation: String, arguments: [String: Any]) throws -> (requestID: String, data: Data) {
        guard let ownershipToken = operationOwnership.beginExchange(seconds: operationTimeout) else { throw BridgeError.notRunning }
        let generation = currentChildGeneration()
        do {
            let response = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(ownershipToken) else { throw BridgeError.staleOperation }
            return response
        } catch {
            let corrupt = isBridgeCorruption(error)
            let current = operationOwnership.finishExchange(ownershipToken, terminal: corrupt)
            if current && corrupt { quarantineIfCorrupt(error, generation: generation, alreadyTerminal: true) }
            throw error
        }
    }

    private func withConfigurationBoundExchange(
        settings: BridgeStartupSettings,
        operation: String,
        arguments: [String: Any]
    ) throws -> (requestID: String, data: Data) {
        let configuration = makeBridgeLaunchConfiguration(
            settings: settings, parentEnvironment: ProcessInfo.processInfo.environment
        )
        let transition = try beginTransition()
        var operationToken: BridgeOperationOwnership.ExchangeToken?
        do {
            let generation = try controller.start(configuration: configuration)
            stateLock.lock()
            if responseBufferGeneration != generation { responseBuffer.removeAll(keepingCapacity: true) }
            responseBufferGeneration = generation
            activeConfiguration = configuration; activeChildGeneration = generation
            stateLock.unlock()
            guard operationOwnership.bindTransition(transition, configuration: configuration, childRunning: controller.isRunning),
                  let token = operationOwnership.beginTransitionExchange(transition, configuration: configuration) else {
                throw BridgeError.notRunning
            }
            operationToken = token
            let outcome = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(token) else { throw BridgeError.staleOperation }
            operationToken = nil
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
            return outcome
        } catch {
            if let operationToken {
                let corrupt = isBridgeCorruption(error)
                _ = operationOwnership.finishExchange(operationToken, terminal: corrupt)
                if corrupt { quarantineIfCorrupt(error, generation: currentChildGeneration(), alreadyTerminal: true) }
            }
            if case BridgeError.childExitTimedOut = error { operationOwnership.markTransitionUnresolved(.childExitTimedOut) }
            if isNonCorruptOperationError(error), controller.isRunning {
                _ = operationOwnership.finishTransition(
                    transition, configuration: configuration, childRunning: true, success: true
                )
            } else {
                _ = operationOwnership.finishTransition(
                    transition, configuration: nil, childRunning: controller.isRunning, success: false
                )
            }
            throw error
        }
    }

    private func exchangeOnController(
        operation: String, arguments: [String: Any], generation: UUID?
    ) throws -> (requestID: String, data: Data) {
        guard controller.isRunning else { throw BridgeError.notRunning }
        guard let generation else { throw BridgeError.notRunning }
        requestCounter &+= 1
        let requestID = "vip-\(requestCounter)"
        let bytes = try encodeBridgeRequest(requestID: requestID, operation: operation, arguments: arguments)
        try controller.writeRequest(bytes, generation: generation)
        let response = try readResponse(generation: generation)
        guard response.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
        var scanner = BridgeJSONSpanScanner(response)
        _ = try scanner.resultSpan(required: false)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: response)
        guard envelope.protocol_version == 1, envelope.request_id == requestID,
              ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
            throw BridgeError.responseMismatch
        }
        guard envelope.error_code == nil || envelope.status == "ERROR" || envelope.status == "UNAVAILABLE" else {
            throw BridgeError.invalidEnvelope
        }
        if operation == "search_personal_local_library" {
            guard let query = arguments["query"] as? String else { throw BridgeError.invalidPayload }
            _ = try decodePersonalLocalSearchResponse(from: response, expectedRequestID: requestID, submittedQuery: query)
        }
        if operation == "source_identity_playback" {
            guard let occurrenceID = arguments["occurrence_id"] as? String else { throw BridgeError.invalidPayload }
            let sourceRevisionID = arguments["source_revision_id"] as? String
            _ = try decodePersonalLocalPlaybackResponse(
                from: response, expectedRequestID: requestID, occurrenceID: occurrenceID,
                sourceRevisionID: sourceRevisionID
            )
        }
        return (requestID, response)
    }

    private func recoverAfterDrainTimeout() -> BridgeShutdownDisposition {
        let generation = currentChildGeneration()
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        guard exited else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            return .childExitTimedOut
        }
        controller.cleanupAfterExit(generation: generation)
        clearActiveConfiguration()
        operationOwnership.reconcileChildExit()
        return .drainTimedOut
    }

    private func beginTransition() throws -> UUID {
        if let transition = operationOwnership.beginTransition(seconds: operationTimeout) { return transition }
        guard operationOwnership.hasActiveExchange || operationOwnership.blockedDisposition != nil else {
            throw BridgeError.drainTimedOut
        }
        let recovery = recoverAfterDrainTimeout()
        guard recovery == .drainTimedOut,
              let retry = operationOwnership.beginTransition(seconds: 0) else { throw recovery.bridgeError }
        return retry
    }

    private func quarantineIfCorrupt(_ error: Error, generation: UUID?, alreadyTerminal: Bool = false) {
        if case BridgeError.requestTooLarge = error { return }
        if case BridgeError.staleOperation = error { return }
        if case BridgeError.notRunning = error { return }
        stateLock.lock(); let currentGeneration = activeChildGeneration; stateLock.unlock()
        guard generation == currentGeneration else { return }
        guard !(error is BridgeError && {
            if case BridgeError.operationFailure = error { return true }
            if case BridgeError.transportFailure = error { return true }
            return false
        }()) else { return }
        if !alreadyTerminal { operationOwnership.markTransitionUnresolved() }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        if exited {
            controller.cleanupAfterExit(generation: generation)
            clearActiveConfiguration()
            operationOwnership.reconcileChildExit()
        } else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
        }
    }

    private func isBridgeCorruption(_ error: Error) -> Bool {
        switch error {
        case BridgeError.responseTooLarge, BridgeError.responseMismatch, BridgeError.invalidEnvelope, BridgeError.invalidPayload:
            return true
        case is DecodingError, is BridgeJSONValidationError:
            return true
        default:
            return false
        }
    }

    private func isNonCorruptOperationError(_ error: Error) -> Bool {
        guard let bridgeError = error as? BridgeError else { return false }
        switch bridgeError {
        case .requestTooLarge, .transportFailure, .operationFailure:
            return true
        default:
            return false
        }
    }

    private func clearActiveConfiguration() {
        stateLock.lock()
        activeConfiguration = nil; activeChildGeneration = nil; responseBufferGeneration = nil
        responseBuffer.removeAll(keepingCapacity: false)
        stateLock.unlock()
    }

    private func currentChildGeneration() -> UUID? {
        stateLock.lock(); defer { stateLock.unlock() }
        return activeChildGeneration
    }

    private func readResponse(generation: UUID) throws -> Data {
        while true {
            stateLock.lock()
            guard responseBufferGeneration == generation else { stateLock.unlock(); throw BridgeError.staleOperation }
            do { try validateBufferedResponseLines() }
            catch { stateLock.unlock(); throw error }
            if let newline = responseBuffer.firstIndex(of: 0x0a) {
                let line = responseBuffer[..<newline]
                responseBuffer.removeSubrange(...newline)
                let hasObservedTrailingBytes = !responseBuffer.isEmpty
                stateLock.unlock()
                guard !line.isEmpty else { throw BridgeError.invalidEnvelope }
                guard !hasObservedTrailingBytes else { throw BridgeError.invalidEnvelope }
                return Data(line)
            }
            stateLock.unlock()
            let chunk = try controller.readChunk(generation: generation)
            guard !chunk.isEmpty else { throw BridgeError.processExited }
            stateLock.lock()
            guard responseBufferGeneration == generation else { stateLock.unlock(); throw BridgeError.staleOperation }
            responseBuffer.append(chunk)
            stateLock.unlock()
        }
    }

    private func validateBufferedResponseLines() throws {
        var cursor = responseBuffer.startIndex
        while cursor < responseBuffer.endIndex,
              let newline = responseBuffer[cursor...].firstIndex(of: 0x0a) {
            guard responseBuffer.distance(from: cursor, to: newline) + 1 <= maximumBridgeLineBytes else {
                throw BridgeError.responseTooLarge
            }
            cursor = responseBuffer.index(after: newline)
        }
        guard responseBuffer.distance(from: cursor, to: responseBuffer.endIndex) < maximumBridgeLineBytes else {
            throw BridgeError.responseTooLarge
        }
    }
}

func encodeBridgeRequest(requestID: String, operation: String, arguments: [String: Any]) throws -> Data {
    let request: [String: Any] = [
        "protocol_version": 1, "request_id": requestID, "operation": operation, "arguments": arguments,
    ]
    var bytes = try JSONSerialization.data(withJSONObject: request, options: [.sortedKeys])
    guard bytes.count + 1 <= maximumBridgeLineBytes else { throw BridgeError.requestTooLarge }
    bytes.append(0x0a)
    return bytes
}

enum BridgeError: LocalizedError {
    case notRunning, requestTooLarge, responseTooLarge, responseMismatch, processExited
    case invalidEnvelope, invalidPayload, transportFailure(String), operationFailure(String)
    case drainTimedOut, childExitTimedOut, staleOperation, lifecycleUnresolved
    var errorDescription: String? {
        switch self {
        case .notRunning: "The local search bridge is not running."
        case .requestTooLarge: "The request exceeded the bridge limit."
        case .responseTooLarge: "The bridge response exceeded the limit."
        case .responseMismatch: "The bridge response did not match this request."
        case .processExited: "The local search bridge stopped. Start it again to search."
        case .invalidEnvelope: "The bridge returned an invalid transport envelope."
        case .invalidPayload: "The Personal Local bridge returned an invalid result."
        case .transportFailure(let code): "The bridge transport failed: \(code)."
        case .operationFailure(let code): "The Personal Local operation failed: \(code)."
        case .drainTimedOut: "The current bridge operation did not drain within five seconds."
        case .childExitTimedOut: "The bridge process did not exit within five seconds."
        case .staleOperation: "The bridge operation completed after its presentation was invalidated."
        case .lifecycleUnresolved: "The bridge lifecycle is unresolved and remains closed to new operations."
        }
    }
}

enum BridgeShutdownDisposition: Equatable {
    case running
    case stopped
    case drainTimedOut
    case childExitTimedOut
    case unresolved
}

private extension BridgeShutdownDisposition {
    var bridgeError: BridgeError {
        switch self {
        case .drainTimedOut: .drainTimedOut
        case .childExitTimedOut: .childExitTimedOut
        case .unresolved: .lifecycleUnresolved
        case .running, .stopped: .notRunning
        }
    }
}

final class BridgeOperationOwnership: @unchecked Sendable {
    struct ExchangeToken {
        fileprivate let id: UUID
        fileprivate let presentationGeneration: UInt64
    }

    private let condition = NSCondition()
    private var activeExchange: ExchangeToken?
    private var activeTransition: UUID?
    private var presentationGeneration: UInt64 = 0
    private var admissionOpen = false
    private var childRunning = false
    private var unresolved = false
    private var terminalChildExited = false
    private var activeConfiguration: BridgeLaunchConfiguration?
    private var shutdownState: BridgeShutdownDisposition = .stopped

    var canBeginExchange: Bool {
        condition.lock()
        defer { condition.unlock() }
        return admissionOpen && childRunning && activeTransition == nil && activeExchange == nil && !unresolved
    }

    var shutdownDisposition: BridgeShutdownDisposition {
        condition.lock()
        defer { condition.unlock() }
        return shutdownState
    }

    var blockedDisposition: BridgeShutdownDisposition? {
        condition.lock()
        defer { condition.unlock() }
        return unresolved ? shutdownState : nil
    }

    var hasActiveExchange: Bool {
        condition.lock(); defer { condition.unlock() }
        return activeExchange != nil
    }

    var transitionInProgress: Bool {
        condition.lock(); defer { condition.unlock() }
        return activeTransition != nil
    }

    func beginTransition(seconds: TimeInterval) -> UUID? {
        condition.lock()
        defer { condition.unlock() }
        if activeTransition == nil { presentationGeneration &+= 1 }
        admissionOpen = false
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil) && !unresolved {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard !unresolved else { return nil }
        let token = UUID()
        activeTransition = token
        return token
    }

    @discardableResult
    func finishTransition(
        _ token: UUID,
        configuration: BridgeLaunchConfiguration?,
        childRunning: Bool,
        success: Bool
    ) -> Bool {
        condition.lock()
        defer { condition.unlock() }
        guard activeTransition == token else { return false }
        activeTransition = nil
        if success && !unresolved {
            activeConfiguration = configuration
            self.childRunning = childRunning
            admissionOpen = childRunning
            shutdownState = childRunning ? .running : .stopped
        } else {
            admissionOpen = false
            self.childRunning = childRunning
            if !childRunning { activeConfiguration = nil }
            if !unresolved { shutdownState = .unresolved }
        }
        if terminalChildExited && activeExchange == nil {
            unresolved = false
            terminalChildExited = false
            admissionOpen = false
            self.childRunning = false
            activeConfiguration = nil
            shutdownState = .stopped
        }
        condition.broadcast()
        return success && !unresolved
    }

    func beginTransitionExchange(_ transition: UUID, configuration: BridgeLaunchConfiguration) -> ExchangeToken? {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, !unresolved, childRunning,
              activeConfiguration == configuration, activeExchange == nil else { return nil }
        let token = ExchangeToken(id: UUID(), presentationGeneration: presentationGeneration)
        activeExchange = token
        return token
    }

    func bindTransition(_ transition: UUID, configuration: BridgeLaunchConfiguration, childRunning: Bool) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, !unresolved else { return false }
        activeConfiguration = configuration
        self.childRunning = childRunning
        return true
    }

    func beginExchange(seconds: TimeInterval = 5, expectedConfiguration: BridgeLaunchConfiguration? = nil) -> ExchangeToken? {
        condition.lock()
        defer { condition.unlock() }
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil) && !unresolved {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard admissionOpen, childRunning, activeTransition == nil, activeExchange == nil, !unresolved,
              activeConfiguration != nil,
              expectedConfiguration == nil || expectedConfiguration == activeConfiguration else { return nil }
        let token = ExchangeToken(id: UUID(), presentationGeneration: presentationGeneration)
        activeExchange = token
        return token
    }

    @discardableResult
    func finishExchange(_ token: ExchangeToken?, terminal: Bool = false) -> Bool {
        guard let token else { return false }
        condition.lock()
        defer { condition.unlock() }
        guard activeExchange?.id == token.id else { return false }
        if terminal {
            unresolved = true
            admissionOpen = false
            shutdownState = .unresolved
        }
        activeExchange = nil
        if terminalChildExited && activeTransition == nil {
            unresolved = false
            terminalChildExited = false
            admissionOpen = false
            childRunning = false
            activeConfiguration = nil
            shutdownState = .stopped
        }
        condition.broadcast()
        return terminal || (!unresolved && token.presentationGeneration == presentationGeneration)
    }

    func invalidatePresentation() {
        condition.lock()
        presentationGeneration &+= 1
        condition.unlock()
    }

    func markTransitionUnresolved(_ disposition: BridgeShutdownDisposition = .unresolved) {
        condition.lock()
        admissionOpen = false
        unresolved = true
        shutdownState = disposition
        condition.broadcast()
        condition.unlock()
    }

    func reconcileChildExit() {
        condition.lock()
        presentationGeneration &+= 1
        admissionOpen = false
        childRunning = false
        activeConfiguration = nil
        let outstandingOperation = activeExchange != nil || activeTransition != nil
        terminalChildExited = outstandingOperation
        unresolved = outstandingOperation
        shutdownState = unresolved ? .unresolved : .stopped
        condition.broadcast()
        condition.unlock()
    }
}

@MainActor
final class DiscoveryModel: ObservableObject {
    @Published var section: WorkspaceSection = .search
    @Published var workspacePresentation = WorkspacePresentation()
    @Published var projectRoot = "" { didSet { if oldValue != projectRoot { handleStartupSettingsChange() } } }
    @Published var pythonPath = "" { didSet { if oldValue != pythonPath { handleStartupSettingsChange() } } }
    @Published var manifestPath = "" { didSet { if oldValue != manifestPath { handleStartupSettingsChange() } } }
    @Published var indexRoot = "" { didSet { if oldValue != indexRoot { handleStartupSettingsChange() } } }
    @Published var modelProfilePath = "" { didSet { if oldValue != modelProfilePath { handleStartupSettingsChange() } } }
    @Published var sourceManifestPaths: [String] = [] { didSet { if oldValue != sourceManifestPaths { handleStartupSettingsChange() } } }
    @Published var expectedAttestationSHA256 = "" { didSet { if oldValue != expectedAttestationSHA256 { handleStartupSettingsChange() } } }
    @Published var allowedInventoryRoot = "" { didSet { if oldValue != allowedInventoryRoot { handleStartupSettingsChange() } } }
    @Published var attributeVerifiedOccurrences = true { didSet { if oldValue != attributeVerifiedOccurrences { handleStartupSettingsChange() } } }
    @Published var localV2Selected = false { didSet { if oldValue != localV2Selected { handleStartupSettingsChange() } } }
    @Published var localV2ConfigPath = "" { didSet { if oldValue != localV2ConfigPath { handleStartupSettingsChange() } } }
    @Published var expectedLocalV2ConfigSHA256 = "" { didSet { if oldValue != expectedLocalV2ConfigSHA256 { handleStartupSettingsChange() } } }
    @Published var query = ""
    @Published var candidates: [BridgeCandidate] = []
    @Published var selectedCandidate: BridgeCandidate?
    @Published var player: AVPlayer?
    @Published private(set) var playerPresentationOwner: PlaybackPresentationOwner?
    @Published var previewStatus = "Preview not requested."
    @Published var cachedPreviewImage: NSImage?
    @Published var cachedPreviewStatus = "Cached contact sheet not requested."
    @Published var status = "Configure a synthetic manifest and index to begin."
    @Published var isWorking = false
    @Published private(set) var libraryPresentation = LibraryPagePresentation<BridgeSource, NSImage>()
    @Published private(set) var libraryPreviewPresentation = LibraryPreviewPresentation<NSImage>()
    var librarySnapshot: LibraryPageSnapshot<BridgeSource> { libraryPresentation.snapshot }
    var sources: [BridgeSource] { librarySnapshot.items }
    var libraryPage: LibraryPageState { librarySnapshot.page }
    var selectedSource: BridgeSource? {
        get { libraryPresentation.selectedItem }
        set {
            libraryPresentation.select(newValue)
            libraryPreviewPresentation.select(newValue?.presentationIdentity)
        }
    }
    var libraryPreviewImage: NSImage? {
        get { libraryPreviewPresentation.preview }
        set { libraryPreviewPresentation.setPreview(newValue, status: libraryPreviewPresentation.previewStatus) }
    }
    var libraryPreviewStatus: String {
        get { libraryPreviewPresentation.previewStatus }
        set { libraryPreviewPresentation.setPreview(libraryPreviewPresentation.preview, status: newValue) }
    }
    @Published var collections: [BridgeCollection] = []
    @Published var selectedCollection: BridgeCollection?
    @Published var savedSelections: [BridgeSavedSelection] = []
    @Published var collectionTitle = ""
    @Published var indexSummary = "Index status not checked."
    @Published var indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    @Published var retrievalMode: RetrievalMode = .dense { didSet { if oldValue != retrievalMode { handleRetrievalModeChange() } } }
    @Published var hybridConfigPath = "" { didSet { if oldValue != hybridConfigPath { handleStartupSettingsChange() } } }
    @Published var videoConfigPath = "" { didSet { if oldValue != videoConfigPath { handleStartupSettingsChange() } } }
    @Published var videoHits: [BridgeVideoHit] = []
    @Published var selectedVideoHit: BridgeVideoHit?
    @Published private(set) var personalLocalLibrarySearchCapability: PersonalLocalLibrarySearchCapability = .unconfigured
    @Published var hybridTerminology: BridgeTerminology?
    @Published var hybridLexicalState: String?
    @Published var activeRepresentationKind = "POINT"
    @Published private(set) var discoveryQueryPresentation = DiscoveryQueryPresentation()
    @Published private(set) var resultOrigin: DiscoveryResultOrigin?
    private let bridge: PythonBridge
    private var personalLocalLibrarySearchStartupConfiguration: PersonalLocalLibrarySearchStartupConfiguration?
    private var activeLibraryRequestID: UUID?
    private var startupContextID = UUID()
    private(set) var activePersonalLocalSearchID: UUID?
    private var activeSearchSubmissionID: UUID?
    private var activeSimilarityRequestID: UUID?
    private var activeDiscoveryOperationID: UUID?

    init(launcherArguments: [String] = [], bridge: PythonBridge = PythonBridge()) {
        self.bridge = bridge
        personalLocalLibrarySearchCapability = PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: launcherArguments)
        personalLocalLibrarySearchStartupConfiguration = personalLocalLibrarySearchCapability.startupConfiguration
    }

    var discoveryOperationContextID: UUID { startupContextID }

    var personalLocalDiscoveryClient: PersonalLocalDiscoveryClient {
        PythonBridgePersonalLocalDiscoveryClient(
            bridge: bridge,
            settings: startupSettings,
            startupContextID: startupContextID,
            onSearchStarted: { [weak self] operationID, contextID, configuration in
                self?.recordPersonalLocalLibrarySearchStarted(operationID, configuration: configuration, contextID: contextID)
            },
            onSearchAccepted: { [weak self] operationID, contextID, configuration, requestID, querySHA256 in
                self?.recordPersonalLocalLibrarySearchAccepted(
                    configuration, contextID: contextID, operationID: operationID,
                    requestID: requestID, querySHA256: querySHA256
                )
            },
            onSearchUnavailable: { [weak self] operationID, contextID, configuration, reason in
                self?.recordPersonalLocalLibrarySearchUnavailable(
                    reason, configuration: configuration, contextID: contextID, operationID: operationID
                )
            }
        )
    }

    private func recordPersonalLocalLibrarySearchStarted(
        _ operationID: UUID, configuration: PersonalLocalLibrarySearchStartupConfiguration, contextID: UUID
    ) {
        guard contextID == startupContextID,
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = operationID
    }

    private func recordPersonalLocalLibrarySearchAccepted(
        _ configuration: PersonalLocalLibrarySearchStartupConfiguration, contextID: UUID,
        operationID: UUID, requestID: String, querySHA256: String
    ) {
        guard contextID == startupContextID,
              activePersonalLocalSearchID == operationID,
              !requestID.isEmpty,
              isValidSHA256(querySHA256),
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = nil
        personalLocalLibrarySearchCapability = .operationallyAccepted(
            configuration, requestID: requestID, startupContextID: contextID, querySHA256: querySHA256
        )
    }

    private func recordPersonalLocalLibrarySearchUnavailable(
        _ reason: String,
        configuration: PersonalLocalLibrarySearchStartupConfiguration,
        contextID: UUID,
        operationID: UUID
    ) {
        guard contextID == startupContextID,
              activePersonalLocalSearchID == operationID,
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = nil
        personalLocalLibrarySearchCapability = .unavailableOrError(
            reason, configuration
        )
    }

    var startupSettings: BridgeStartupSettings {
        BridgeStartupSettings(
            pythonPath: pythonPath,
            projectRoot: projectRoot,
            manifestPath: manifestPath,
            indexRoot: indexRoot,
            modelProfilePath: modelProfilePath,
            sourceManifestPaths: sourceManifestPaths,
            expectedAttestationSHA256: expectedAttestationSHA256,
            allowedInventoryRoot: allowedInventoryRoot,
            attributeVerifiedOccurrences: attributeVerifiedOccurrences,
            hybridConfigPath: hybridConfigPath,
            videoConfigPath: videoConfigPath,
            localV2Selected: localV2Selected,
            localV2ConfigPath: localV2ConfigPath,
            expectedLocalV2ConfigSHA256: expectedLocalV2ConfigSHA256,
            personalLocalLibrarySearchConfiguration: personalLocalLibrarySearchStartupConfiguration
        )
    }

    private func clearPresentationAndSelection() {
        candidates = []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        hybridTerminology = nil
        hybridLexicalState = nil
        activeRepresentationKind = retrievalMode == .video ? "VIDEO_WINDOW" : "POINT"
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        resultOrigin = nil
    }

    private func invalidateDiscoveryRequestState() {
        discoveryQueryPresentation.invalidate()
        activeSearchSubmissionID = nil
        activeSimilarityRequestID = nil
        resultOrigin = nil
    }

    private func completeDiscoveryOperation(_ operationID: UUID) {
        guard activeDiscoveryOperationID == operationID else { return }
        activeDiscoveryOperationID = nil
        if activeSearchSubmissionID == operationID { activeSearchSubmissionID = nil }
        if activeSimilarityRequestID == operationID { activeSimilarityRequestID = nil }
        isWorking = false
    }

    func handleRetrievalModeChange() {
        bridge.invalidatePresentation()
        invalidateDiscoveryRequestState()
        clearPresentationAndSelection()
        status = "Mode changed to \(retrievalMode.rawValue). Run search to query."
    }

    func handleStartupSettingsChange() {
        bridge.invalidatePresentation()
        startupContextID = UUID()
        activePersonalLocalSearchID = nil
        if let configuration = personalLocalLibrarySearchStartupConfiguration {
            personalLocalLibrarySearchCapability = .configured(configuration)
        }
        invalidateDiscoveryRequestState()
        activeLibraryRequestID = nil
        libraryPresentation.invalidateForContextChange()
        libraryPreviewPresentation.invalidateForStartupContextChange()
        clearPresentationAndSelection()
        status = "Startup configuration changed. Current library presentation cleared."
    }

    private func clearPlayer() {
        player?.pause()
        player = nil
        playerPresentationOwner = nil
    }

    private func bindPlayer(_ player: AVPlayer, to owner: PlaybackPresentationOwner) {
        self.player?.pause()
        self.player = player
        playerPresentationOwner = owner
    }

    private func preparePlayback(for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
    }

    private func setPlaybackFailure(_ message: String, for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
        previewStatus = message
    }

    func navigate(to destination: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        if section != destination { section = destination }
    }

    func selectVideoHit(_ hit: BridgeVideoHit) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectedVideoHit = hit
    }

    func ownsPlayer(for owner: PlaybackPresentationOwner) -> Bool {
        owner.owns(playerPresentationOwner)
    }

    func applySearchResponse(_ response: BridgeEnvelope, forMode mode: RetrievalMode, settings: BridgeStartupSettings) {
        guard retrievalMode == mode, startupSettings == settings else { return }
        if response.status != "OK" {
            applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                forMode: mode
            )
            return
        }
        applySuccessfulSearchResponse(response, forMode: mode, settings: settings)
    }

    private func applySuccessfulSearchResponse(
        _ response: BridgeEnvelope,
        forMode mode: RetrievalMode,
        settings: BridgeStartupSettings
    ) {
        selectedCandidate = nil
        selectedVideoHit = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        hybridTerminology = mode == .hybrid ? response.result?.terminology : nil
        hybridLexicalState = mode == .hybrid ? response.result?.lexical_state : nil
        activeRepresentationKind = response.result?.representation_kind ?? (mode == .video ? "VIDEO_WINDOW" : "POINT")
        if mode == .video {
            candidates = []
            videoHits = response.result?.hits ?? []
            status = "\(videoHits.count) VIDEO_WINDOW hits · \(settings.localV2Selected ? "local V2 session" : "local synthetic runtime")"
        } else {
            videoHits = []
            candidates = response.result?.candidates ?? []
            status = "\(candidates.count) results · \(mode.rawValue.lowercased()) · local synthetic runtime"
        }
    }

    @discardableResult
    func applySearchResponse(
        _ response: BridgeEnvelope,
        submission: DiscoverySubmission,
        settings: BridgeStartupSettings
    ) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              startupSettings == settings else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        guard response.status == "OK" else {
            return applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                submission: submission
            )
        }
        guard discoveryQueryPresentation.accept(
            token: submission.id,
            mode: retrievalMode,
            contextID: startupContextID
        ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        applySuccessfulSearchResponse(response, forMode: submission.mode, settings: settings)
        resultOrigin = .submittedQuery(submission)
        completeDiscoveryOperation(submission.id)
        return true
    }

    func applySearchFailure(message: String, forMode mode: RetrievalMode) {
        guard retrievalMode == mode else { return }
        clearPresentationAndSelection()
        status = message
    }

    @discardableResult
    func applySearchFailure(message: String, submission: DiscoverySubmission) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              discoveryQueryPresentation.fail(
                token: submission.id,
                mode: retrievalMode,
                contextID: startupContextID
              ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }
        clearPresentationAndSelection()
        status = message
        completeDiscoveryOperation(submission.id)
        return true
    }

    func beginSimilarityOperation() -> UUID? {
        guard !isWorking, selectedCandidate?.candidate_ref != nil else { return nil }
        let requestID = UUID()
        activeDiscoveryOperationID = requestID
        activeSimilarityRequestID = requestID
        isWorking = true
        return requestID
    }

    @discardableResult
    func applySimilarityResponse(
        _ response: BridgeEnvelope,
        mode: String,
        requestID: UUID,
        contextID: UUID,
        settings: BridgeStartupSettings,
        retrievalMode: RetrievalMode
    ) -> Bool {
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = response.status == "OK" ? response.result?.candidates ?? [] : []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        hybridTerminology = nil
        hybridLexicalState = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = response.status == "OK"
            ? "\(candidates.count) similar results · \(mode.lowercased())"
            : response.result?.error_code ?? response.error_code ?? response.status
        resultOrigin = response.status == "OK" ? .similarity(mode: mode) : nil
        completeDiscoveryOperation(requestID)
        return true
    }

    @discardableResult
    func applySimilarityFailure(
        message: String,
        requestID: UUID,
        contextID: UUID,
        settings: BridgeStartupSettings,
        retrievalMode: RetrievalMode
    ) -> Bool {
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        resultOrigin = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = message
        completeDiscoveryOperation(requestID)
        return true
    }

    var resultOriginLabel: String? {
        guard !candidates.isEmpty || !videoHits.isEmpty else { return nil }
        return switch resultOrigin {
        case .submittedQuery(let submission): "Submitted query: \(submission.query)"
        case .similarity(let mode): "Result origin: similar \(mode)"
        case nil: "Result origin: Not observed"
        }
    }

    func beginSearchSubmission() -> DiscoverySubmission? {
        guard !isWorking else { return nil }
        guard let submission = discoveryQueryPresentation.begin(
            query: query,
            mode: retrievalMode,
            contextID: startupContextID
        ) else { return nil }
        activeDiscoveryOperationID = submission.id
        activeSearchSubmissionID = submission.id
        activeSimilarityRequestID = nil
        isWorking = true
        status = "Searching the local index…"
        return submission
    }

    func search() {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty, !isWorking else { return }
        let settings = startupSettings
        guard let submission = beginSearchSubmission() else { return }
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        selectedCandidate = nil
        selectedVideoHit = nil
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    switch submission.mode {
                    case .dense:
                        return try bridge.run(settings: settings, operation: "search", arguments: ["query": submission.query, "top_k": 20])
                    case .hybrid:
                        return try bridge.run(settings: settings, operation: "search_hybrid", arguments: [
                            "query": submission.query, "top_k": 20, "per_query_top_k": 10,
                        ])
                    case .video:
                        if settings.localV2Selected {
                            return try bridge.run(settings: settings, operation: "search_video_v2", arguments: ["query": submission.query, "top_k": 20])
                        }
                        return try bridge.run(settings: settings, operation: "search_video", arguments: ["query": submission.query, "top_k": 20])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                _ = applySearchResponse(response, submission: submission, settings: settings)
            } catch {
                _ = applySearchFailure(message: error.localizedDescription, submission: submission)
            }
        }
    }

    func select(_ candidate: BridgeCandidate) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard let ref = candidate.candidate_ref else {
            clearPlayer()
            previewStatus = "Unavailable without session candidate reference."
            cachedPreviewImage = nil
            cachedPreviewStatus = "Cached contact sheet unavailable for hybrid point results."
            selectedCandidate = candidate
            return
        }
        guard !pythonPath.isEmpty, !projectRoot.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty else { return }
        isWorking = true
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.run(settings: settings, operation: "candidate_detail", arguments: ["candidate_ref": ref])
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                clearPlayer()
                previewStatus = "Preview not requested."
                selectedCandidate = response.result?.candidate
                if selectedCandidate == nil { status = response.result?.error_code ?? "Candidate detail unavailable." }
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func playPreview() {
        guard let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        let owner = PlaybackPresentationOwner.candidate(ref)
        preparePlayback(for: owner)
        isWorking = true
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.run(settings: settings, operation: "source_playback", arguments: ["candidate_ref": ref])
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard startupContextID == requestContextID, selectedCandidate?.candidate_ref == ref else {
                    isWorking = false
                    return
                }
                if let locator = response.result?.source_locator,
                   response.result?.availability == "AVAILABLE",
                   response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
                   response.result?.playback_identity_continuity == "NOT_ESTABLISHED" {
                    let url = URL(fileURLWithPath: locator)
                    let asset = AVURLAsset(url: url)
                    guard try await asset.load(.isPlayable) else {
                        setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
                        isWorking = false
                        return
                    }
                    bindPlayer(AVPlayer(url: url), to: .candidate(ref))
                    previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
                } else {
                    setPlaybackFailure(response.result?.error_code ?? "Original source playback unavailable.", for: owner)
                }
            } catch {
                if startupContextID == requestContextID, selectedCandidate?.candidate_ref == ref {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                }
            }
            isWorking = false
        }
    }

    func loadCachedPreview(kind: String) {
        guard let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        isWorking = true
        cachedPreviewStatus = "Loading the cached \(kind.lowercased().replacingOccurrences(of: "_", with: " "))…"
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.run(settings: settings, operation: "cached_preview", arguments: [
                        "candidate_ref": ref, "preview_kind": kind,
                    ])
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let image = CachedPreviewByteAdmission.decodedImage(response.result?.preview_bytes_base64),
                   response.result?.availability == "AVAILABLE",
                   response.result?.preview_kind == kind,
                   response.result?.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" {
                    cachedPreviewImage = image
                    let offsets = response.result?.requested_sample_offsets_seconds ?? []
                    cachedPreviewStatus = "Cached \(kind.lowercased().replacingOccurrences(of: "_", with: " ")) · requested offsets: \(offsets.map { String($0) }.joined(separator: ", ")) s · not native PTS."
                } else {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            } catch {
                cachedPreviewImage = nil
                cachedPreviewStatus = "Cached contact sheet unavailable."
            }
            isWorking = false
        }
    }

    func similar(mode: String) {
        guard let ref = selectedCandidate?.candidate_ref,
              !pythonPath.isEmpty, !projectRoot.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty,
              let requestID = beginSimilarityOperation() else { return }
        let settings = startupSettings
        let contextID = startupContextID
        let retrievalMode = self.retrievalMode
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try bridge.run(settings: settings, operation: "similarity", arguments: [
                        "candidate_ref": ref, "mode": mode, "top_k": 20,
                    ])
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                _ = applySimilarityResponse(
                    response, mode: mode, requestID: requestID, contextID: contextID,
                    settings: settings, retrievalMode: retrievalMode
                )
            } catch {
                _ = applySimilarityFailure(
                    message: error.localizedDescription, requestID: requestID,
                    contextID: contextID, settings: settings, retrievalMode: retrievalMode
                )
            }
        }
    }

    func loadLibrary(direction: LibraryPageDirection = .first) {
        guard !isWorking else { return }
        guard let offset = libraryPage.requestedOffset(direction) else {
            status = "No additional library page is available."
            return
        }
        let requestID = UUID()
        activeLibraryRequestID = requestID
        isWorking = true
        let settings = startupSettings
        Task {
            defer {
                if activeLibraryRequestID == requestID { activeLibraryRequestID = nil }
                isWorking = false
            }
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "library", arguments: ["limit": 50, "offset": offset])
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard activeLibraryRequestID == requestID else { return }
                guard let result = envelope.result, let responseSources = result.sources else {
                    status = envelope.error_code ?? "Library response was incomplete; previous page retained."
                    return
                }
                guard libraryPresentation.applyResponse(
                    requestID: requestID.uuidString,
                    activeRequestID: activeLibraryRequestID?.uuidString ?? "",
                    envelopeStatus: envelope.status,
                    resultStatus: result.status ?? "",
                    requestedOffset: offset,
                    returnedOffset: result.offset,
                    total: result.total,
                    items: responseSources
                ) else {
                    status = result.error_code ?? "Library page response rejected; previous page retained."
                    return
                }
                libraryPreviewPresentation.select(nil)
                status = "\(libraryPage.total.map(String.init) ?? "Unknown") manifest sources · browse does not run semantic search"
            } catch {
                if activeLibraryRequestID == requestID { status = error.localizedDescription }
            }
        }
    }

    func loadCollections() {
        guard !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_list", arguments: ["limit": 100, "offset": 0])
                }.value
                collections = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collections ?? []
                status = "\(collections.count) saved collections"
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func openCollection(_ collection: BridgeCollection) {
        guard !isWorking else { return }
        selectedCollection = collection
        collectionTitle = collection.title
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_detail", arguments: ["collection_id": collection.collection_id])
                }.value
                savedSelections = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.selections ?? []
                status = "Saved evidence reopened; current source and index states are shown separately."
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func createCollection() {
        guard !isWorking else { return }
        let title = collectionTitle
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_create", arguments: ["title": title])
                }.value
                let item = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collection
                if let item { selectedCollection = item; collectionTitle = item.title }
                status = item == nil ? "Collection could not be created." : "Collection saved locally."
            } catch { status = error.localizedDescription }
            isWorking = false
            loadCollections()
        }
    }

    func renameCollection() {
        guard let selectedCollection, !isWorking else { return }
        let title = collectionTitle
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_rename", arguments: [
                        "collection_id": selectedCollection.collection_id, "title": title,
                    ])
                }.value
                self.selectedCollection = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result?.collection
                status = "Collection renamed."
            } catch { status = error.localizedDescription }
            isWorking = false
            loadCollections()
        }
    }

    func saveCurrentCandidate() {
        guard let collection = selectedCollection, let ref = selectedCandidate?.candidate_ref, !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_add_candidate", arguments: [
                        "collection_id": collection.collection_id, "candidate_ref": ref,
                    ])
                }.value
                status = try JSONDecoder().decode(BridgeEnvelope.self, from: data).status == "OK" ? "Native source timing saved to collection." : "Selection could not be saved."
            } catch { status = error.localizedDescription }
            isWorking = false
            openCollection(collection)
        }
    }

    func removeSelection(_ selection: BridgeSavedSelection) {
        guard let collection = selectedCollection, !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let _ = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "collection_remove_selection", arguments: [
                        "collection_id": collection.collection_id, "selection_id": selection.selection_id,
                    ])
                }.value
            } catch { status = error.localizedDescription }
            isWorking = false
            openCollection(collection)
        }
    }

    func loadIndexManager() {
        guard !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "index_manager", arguments: [:])
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                indexMutationCapability = result?.mutation_capability ?? "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
                indexSummary = "Index \(result?.index_evidence_state ?? "NOT_OBSERVED") · \(result?.source_count ?? 0) sources · activation \(result?.activation_state ?? "STATUS_ONLY") · mutations \(result?.mutation_capability ?? "UNAVAILABLE")"
                status = "Read-only reconciliation preview: \(result?.reconciliation_preview?.count ?? 0) operations."
            } catch { indexSummary = error.localizedDescription }
            isWorking = false
        }
    }

    func reconcileIndex() {
        guard !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            var shouldRefresh = false
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "index_manager_reconcile", arguments: [:])
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                status = response.status == "OK" ? "Authorized synthetic reconciliation completed." : (response.result?.error_code ?? response.error_code ?? "Synthetic reconciliation unavailable.")
                shouldRefresh = response.status == "OK"
            } catch { status = error.localizedDescription }
            isWorking = false
            if shouldRefresh { loadIndexManager() }
        }
    }

    func playLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectLibrarySource(source)
        let identity = source.presentationIdentity
        let owner = PlaybackPresentationOwner.library(identity)
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED" else {
            setPlaybackFailure("A verified occurrence identity is required for source playback.", for: owner)
            return
        }
        preparePlayback(for: owner)
        isWorking = true
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "source_identity_playback", arguments: [
                        "occurrence_id": occurrenceID,
                    ])
                }.value
                let result = try JSONDecoder().decode(BridgeEnvelope.self, from: data).result
                guard startupContextID == requestContextID,
                      selectedSource?.presentationIdentity == identity else {
                    isWorking = false
                    return
                }
                guard let locator = result?.source_locator, result?.availability == "AVAILABLE" else {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                    isWorking = false
                    return
                }
                bindPlayer(AVPlayer(url: URL(fileURLWithPath: locator)), to: owner)
                previewStatus = "Source playback is inspection-only; no exact PTS seek is asserted."
            } catch {
                if startupContextID == requestContextID, selectedSource?.presentationIdentity == identity {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                }
            }
            isWorking = false
        }
    }

    func selectLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectedSource = source
    }

    func beginLibraryPreviewRequest(for source: BridgeSource, kind: String = "CONTACT_SHEET") -> LibraryPreviewRequest? {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return nil }
        selectLibrarySource(source)
        return libraryPreviewPresentation.beginRequest(
            for: source.presentationIdentity, startupContextID: startupContextID, kind: kind
        )
    }

    @discardableResult
    func applyLibraryPreviewResponse(
        _ request: LibraryPreviewRequest,
        responseKind: String? = nil,
        responseStreamIndex: Int?,
        metadata: LibraryPreviewMetadata? = nil,
        preview: NSImage?,
        status: String
    ) -> Bool {
        libraryPreviewPresentation.applyResponse(
            request, selectedIdentity: selectedSource?.presentationIdentity,
            startupContextID: startupContextID, responseKind: responseKind,
            responseStreamIndex: responseStreamIndex,
            metadata: metadata, preview: preview, status: status
        )
    }

    func loadLibraryPreview(_ source: BridgeSource, kind: String = "CONTACT_SHEET") {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED" else {
            selectLibrarySource(source)
            libraryPreviewImage = nil
            libraryPreviewStatus = "A verified occurrence identity is required for this preview."
            return
        }
        guard let request = beginLibraryPreviewRequest(for: source, kind: kind) else { return }
        libraryPreviewPresentation.markLoading(kind: kind)
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                        "occurrence_id": occurrenceID, "preview_kind": kind,
                    ])
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                let result = envelope.result
                let previewStatus: String
                let metadata = LibraryPreviewMetadata.accepted(
                    envelopeStatus: envelope.status, resultStatus: result?.status,
                    availability: result?.availability, requestedKind: kind,
                    responseKind: result?.preview_kind, streamIndex: result?.stream_index, layout: result?.layout,
                    frameCount: result?.frame_count, offsets: result?.requested_sample_offsets_seconds,
                    timingBasis: result?.timing_basis
                )
                if let metadata,
                   let decodedImage = CachedPreviewByteAdmission.decodedImage(result?.preview_bytes_base64) {
                    previewStatus = "Cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet") · six requested offsets · not native PTS."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: metadata, preview: decodedImage, status: previewStatus
                    )
                } else {
                    previewStatus = "Cached preview unavailable for this revision."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: nil, preview: nil, status: previewStatus
                    )
                }
            } catch {
                applyLibraryPreviewResponse(
                    request, responseKind: nil, responseStreamIndex: nil,
                    metadata: nil, preview: nil, status: "Cached preview unavailable for this revision."
                )
            }
            isWorking = false
        }
    }

    deinit { _ = bridge.stop() }
}

@main
struct VIPDesktopApp: App {
    @StateObject private var model: DiscoveryModel

    init() {
        _model = StateObject(wrappedValue: DiscoveryModel(launcherArguments: CommandLine.arguments))
    }

    var body: some Scene {
        WindowGroup {
            DiscoveryView(model: model)
                .frame(minWidth: 900, minHeight: 620)
        }
    }
}

struct DiscoveryView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var researchFocusPresentation = ResearchFocusPresentation()
    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 8) {
                Label("VIP", systemImage: "film.stack")
                    .font(.headline)
                    .padding(.trailing, 8)
                ForEach(WorkspaceSection.allCases) { section in
                    Button {
                        model.navigate(to: section)
                    } label: {
                        Text(section.navigationTitle)
                            .font(.subheadline.weight(model.section == section ? .semibold : .regular))
                            .padding(.horizontal, 10)
                            .padding(.vertical, 7)
                            .background(
                                model.section == section ? Color.accentColor.opacity(0.15) : Color.clear,
                                in: Capsule()
                            )
                    }
                    .buttonStyle(.plain)
                    .disabled(!WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking))
                    .accessibilityLabel(section.navigationTitle)
                    .accessibilityAddTraits(model.section == section ? .isSelected : [])
                }
                Spacer()
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
            Divider()
            Group {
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
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .safeAreaInset(edge: .bottom) {
                HStack {
                    if model.isWorking { ProgressView().controlSize(.small) }
                    Text(model.status).font(.caption).foregroundStyle(.secondary)
                    Spacer()
                    Text("local only").font(.caption2).foregroundStyle(.tertiary)
                }
                .padding(.horizontal, 18).padding(.vertical, 10)
                .background(.bar)
            }
        }
        .onChange(of: model.section) { _, section in
            enter(section)
        }
    }

    private func enter(_ section: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking) else { return }
        switch section.entryAction {
        case .none: break
        case .loadLibrary: model.loadLibrary()
        case .loadCollections: model.loadCollections()
        case .loadIndexStatus: model.loadIndexManager()
        }
    }

    private var settingsForm: some View {
        VStack(alignment: .leading, spacing: 10) {
            Divider()
            Text("Trusted local configuration").font(.caption.weight(.semibold))
            TextField("Project folder", text: $model.projectRoot).textFieldStyle(.roundedBorder)
            TextField("Python executable", text: $model.pythonPath).textFieldStyle(.roundedBorder)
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
        }
        .disabled(model.isWorking)
    }

    private var searchWorkspace: some View {
        VStack(spacing: 0) {
            HStack(spacing: 12) {
                Picker("Mode", selection: $model.retrievalMode) {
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
            }
            .padding(18)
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
                    hasSelection: model.retrievalMode == .video
                        ? model.selectedVideoHit != nil
                        : model.selectedCandidate != nil
                ),
                standard: {
                    AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                if model.retrievalMode == .video {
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
                if model.retrievalMode == .video {
                    if let hit = model.selectedVideoHit {
                        VideoHitDetailPanel(hit: hit)
                    } else {
                        ContentUnavailableView("Select a VIDEO_WINDOW hit", systemImage: "film", description: Text("Ordered-video hits are matched candidate windows."))
                    }
                } else {
                    detailPanel
                }
                    }
                },
                detail: {
                    if model.retrievalMode == .video {
                        if let hit = model.selectedVideoHit {
                            VideoHitDetailPanel(hit: hit)
                        } else {
                            ContentUnavailableView("No selection", systemImage: "scope", description: Text("Select a VIDEO_WINDOW hit to focus its details."))
                        }
                    } else {
                        detailPanel
                    }
                }
            )
        }
    }

    private func candidatePresentation(_ item: BridgeCandidate) -> CandidatePresentation {
        CandidatePresentation(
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
                    Button("Play original source", action: model.playPreview)
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    if model.selectedCollection != nil {
                        Button("Save to \(model.selectedCollection!.title)", systemImage: "bookmark") {
                            model.saveCurrentCandidate()
                        }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    }
                    Button("Load cached contact sheet") { model.loadCachedPreview(kind: "CONTACT_SHEET") }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    Button("Load cached filmstrip") { model.loadCachedPreview(kind: "FILMSTRIP") }
                        .disabled(model.isWorking || item.candidate_ref == nil)
                    Text(model.cachedPreviewStatus)
                        .font(.caption).foregroundStyle(.secondary)
                    if let ref = item.candidate_ref,
                       model.ownsPlayer(for: .candidate(ref)) {
                        if let player = model.player {
                            NativePlayerView(player: player).frame(minHeight: 220)
                        }
                        Text(model.previewStatus).font(.caption).foregroundStyle(.secondary)
                    } else {
                        Text("Playback not requested for this result.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    HStack {
                        Button("Similar moments") { model.similar(mode: "moment") }
                        Button("Similar videos") { model.similar(mode: "video") }
                    }
                    .disabled(model.isWorking || item.candidate_ref == nil)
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
            Text("PTS \(candidate.source_sample_pts.map(String.init) ?? "—") · \(candidate.preview_availability ?? "preview not observed")")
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
