import Foundation
import CryptoKit

let maximumBridgeLineBytes = 65_536
let defaultMaximumStandalonePayloadBytes = 65_536
let visualEvidenceMaximumStandalonePayloadBytes = 4 * 1024 * 1024

// MARK: - Trusted Startup Configuration

/// Immutable six-field startup contract for trusted Personal Local aggregate library search.
/// Mirrors `src/vip_fvs/bridge.py` lines 835-849 and 1099-1104.
struct PersonalLocalLibraryStartupConfig: Equatable, Hashable, Sendable {
    let authorizationRecordPath: String
    let expectedAuthorizationSHA256: String
    let modelRoot: String
    let modelRevision: String
    let weightsSHA256: String
    let processorDigest: String

    var isCompletelyEmpty: Bool {
        authorizationRecordPath.isEmpty
            && expectedAuthorizationSHA256.isEmpty
            && modelRoot.isEmpty
            && modelRevision.isEmpty
            && weightsSHA256.isEmpty
            && processorDigest.isEmpty
    }

    func validate() throws {
        let fields: [(String, String)] = [
            ("personal_local_library_search_authorization_record", authorizationRecordPath),
            ("expected_personal_local_library_search_authorization_sha256", expectedAuthorizationSHA256),
            ("personal_local_library_model_root", modelRoot),
            ("personal_local_library_model_revision", modelRevision),
            ("personal_local_library_weights_sha256", weightsSHA256),
            ("personal_local_library_processor_digest", processorDigest),
        ]
        for (name, value) in fields {
            guard !value.isEmpty, value == value.trimmingCharacters(in: .whitespacesAndNewlines) else {
                throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_INCOMPLETE:\(name)")
            }
            guard !value.contains("\0") else {
                throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENT_NUL:\(name)")
            }
        }
        try Self.validateAbsoluteNoTraversalPath(authorizationRecordPath, name: "authorization_record_path")
        try Self.validateAbsoluteNoTraversalPath(modelRoot, name: "model_root")
        try Self.validateSHA256Hex(expectedAuthorizationSHA256, name: "expected_authorization_sha256")
        try Self.validateSHA256Hex(weightsSHA256, name: "weights_sha256")
        try Self.validateSHA256Hex(processorDigest, name: "processor_digest")
    }

    var cliArguments: [String] {
        [
            "--personal-local-library-search-authorization-record", authorizationRecordPath,
            "--expected-personal-local-library-search-authorization-sha256", expectedAuthorizationSHA256,
            "--personal-local-library-model-root", modelRoot,
            "--personal-local-library-model-revision", modelRevision,
            "--personal-local-library-weights-sha256", weightsSHA256,
            "--personal-local-library-processor-digest", processorDigest,
        ]
    }

    private static func validateAbsoluteNoTraversalPath(_ path: String, name: String) throws {
        guard path.hasPrefix("/") else {
            throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_PATH_NOT_ABSOLUTE:\(name)")
        }
        let components = path.split(separator: "/", omittingEmptySubsequences: false)
        guard !components.contains("..") else {
            throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_PATH_TRAVERSAL:\(name)")
        }
    }

    private static func validateSHA256Hex(_ value: String, name: String) throws {
        guard value.count == 64, value.unicodeScalars.allSatisfy({
            ($0 >= "0" && $0 <= "9") || ($0 >= "a" && $0 <= "f")
        }) else {
            throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_DIGEST_INVALID:\(name)")
        }
    }
}

struct BridgeStartupSettings: Equatable, Hashable, Sendable {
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
    var personalLocalLibraryAuthorizationRecordPath: String = ""
    var expectedPersonalLocalLibraryAuthorizationSHA256: String = ""
    var personalLocalLibraryModelRoot: String = ""
    var personalLocalLibraryModelRevision: String = ""
    var personalLocalLibraryWeightsSHA256: String = ""
    var personalLocalLibraryProcessorDigest: String = ""

    var personalLocalLibraryConfig: PersonalLocalLibraryStartupConfig? {
        let candidate = PersonalLocalLibraryStartupConfig(
            authorizationRecordPath: personalLocalLibraryAuthorizationRecordPath,
            expectedAuthorizationSHA256: expectedPersonalLocalLibraryAuthorizationSHA256,
            modelRoot: personalLocalLibraryModelRoot,
            modelRevision: personalLocalLibraryModelRevision,
            weightsSHA256: personalLocalLibraryWeightsSHA256,
            processorDigest: personalLocalLibraryProcessorDigest
        )
        return candidate.isCompletelyEmpty ? nil : candidate
    }
}

struct BridgeLaunchConfiguration: Equatable, Hashable, Sendable {
    let executable: String
    let arguments: [String]
    let environment: [String: String]
}

func makeValidatedBridgeLaunchConfiguration(
    settings: BridgeStartupSettings,
    parentEnvironment: [String: String]
) throws -> BridgeLaunchConfiguration {
    if let plConfig = settings.personalLocalLibraryConfig {
        try plConfig.validate()
    }
    let usesRealEG2 = !settings.realEG2ModelRoot.isEmpty
        || !settings.realEG2ReceiptPath.isEmpty
        || !settings.expectedRealEG2ReceiptSHA256.isEmpty
    if settings.localV2Selected && usesRealEG2 {
        throw BridgeError.invalidStartupConfiguration("LOCAL_V2_AND_LEGACY_REAL_EG2_ARE_AMBIGUOUS")
    }
    return makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: parentEnvironment)
}

func makeBridgeLaunchConfiguration(
    settings: BridgeStartupSettings,
    parentEnvironment: [String: String]
) -> BridgeLaunchConfiguration {
    let collections = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("collections.sqlite3").path
    let previewCache = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("preview-cache").path
    let playbackPolicy = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("source-playback-policy.json").path
    var arguments = [
        "-m", "vip_fvs.bridge",
        "--manifest", settings.manifestPath,
        "--index-root", settings.indexRoot,
    ]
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
    if settings.localV2Selected {
        arguments.append("--local-v2-selected")
    }
    if !settings.localV2ConfigPath.isEmpty {
        arguments += ["--local-v2-config", settings.localV2ConfigPath]
    }
    if !settings.expectedLocalV2ConfigSHA256.isEmpty {
        arguments += ["--expected-local-v2-config-sha256", settings.expectedLocalV2ConfigSHA256]
    }
    arguments += [
        "--collections-db", collections,
        "--source-playback-policy", playbackPolicy,
        "--preview-cache-root", previewCache,
    ]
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
    if let plConfig = settings.personalLocalLibraryConfig, (try? plConfig.validate()) != nil {
        arguments += plConfig.cliArguments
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

func makeBridgeLaunchConfiguration(
    python: String, projectRoot: String, manifest: String,
    indexRoot: String, modelProfile: String,
    hybridConfigPath: String = "",
    videoConfigPath: String = "",
    parentEnvironment: [String: String]
) -> BridgeLaunchConfiguration {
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

// MARK: - Generation Identity & Error Classification

struct BridgeGenerationID: Equatable, Hashable, Sendable, CustomStringConvertible {
    let sequence: UInt64
    let token: UUID

    init(sequence: UInt64, token: UUID = UUID()) {
        self.sequence = sequence
        self.token = token
    }

    var description: String { "gen-\(sequence)-\(token.uuidString.prefix(8))" }
}

enum BridgeProtocolViolation: Equatable, Sendable {
    case blankRecord
    case missingNewline
    case unsolicitedTrailingBytes(count: Int)
    case invalidUTF8
    case malformedJSON(String)
    case duplicateJSONKey(String)
    case unsupportedProtocolVersion(Int?)
    case requestIDMismatch(expected: String, actual: String?)
    case unrecognizedEnvelopeStatus(String)
    case contradictoryEnvelope(String)
    case missingResultObject
    case unrecognizedInnerStatus(String?)
    case invalidOperationPayload(operation: String, detail: String)
}

enum BridgeError: LocalizedError, Equatable, Sendable {
    case invalidStartupConfiguration(String)
    case preWriteValidationFailed(String)
    case notRunning
    case stopped
    case staleGeneration
    case requestTooLarge
    case responseTooLarge
    case responseMismatch
    case processExited
    case postWriteTransportUncertain(detail: String)
    case authorizationDenied(code: String)
    case backendError(code: String, status: String, executionUncertain: Bool)
    case protocolViolation(BridgeProtocolViolation)
    case unresolvedRetirement(generation: BridgeGenerationID)

    /// Indicates whether the request may have been consumed/executed/debited by the child process.
    /// Never automatically retry when true.
    var mayHaveBeenExecutedOrDebited: Bool {
        switch self {
        case .invalidStartupConfiguration, .preWriteValidationFailed, .notRunning,
             .stopped, .staleGeneration, .requestTooLarge, .unresolvedRetirement:
            return false
        case .authorizationDenied:
            // Even on a backend denial, do not blindly assume zero side effects if debit semantics are backend-owned.
            return false
        case .backendError(_, _, let executionUncertain):
            return executionUncertain
        case .postWriteTransportUncertain, .processExited, .responseTooLarge,
             .responseMismatch, .protocolViolation:
            return true
        }
    }

    /// Indicates whether this error means the physical transport stream is corrupted or untrusted.
    var requiresTransportQuarantine: Bool {
        switch self {
        case .responseTooLarge, .responseMismatch, .protocolViolation, .postWriteTransportUncertain, .processExited:
            return true
        case .invalidStartupConfiguration, .preWriteValidationFailed, .notRunning,
             .stopped, .staleGeneration, .requestTooLarge, .authorizationDenied,
             .backendError, .unresolvedRetirement:
            return false
        }
    }

    var errorDescription: String? {
        switch self {
        case .invalidStartupConfiguration(let detail):
            return "Invalid bridge startup configuration: \(detail)."
        case .preWriteValidationFailed(let detail):
            return "Bridge request rejected before transmission: \(detail)."
        case .notRunning:
            return "The local search bridge is not running."
        case .stopped:
            return "The local search bridge has been stopped."
        case .staleGeneration:
            return "The bridge operation belonged to a superseded generation."
        case .requestTooLarge:
            return "The request exceeded the bridge limit."
        case .responseTooLarge:
            return "The bridge response exceeded the limit."
        case .responseMismatch:
            return "The bridge response did not match this request."
        case .processExited:
            return "The local search bridge stopped. Start it again to search."
        case .postWriteTransportUncertain(let detail):
            return "Bridge transport failed after request submission (\(detail)); execution state is uncertain."
        case .authorizationDenied(let code):
            return code
        case .backendError(let code, _, _):
            return code
        case .protocolViolation(let violation):
            return "Bridge protocol violation: \(violation)."
        case .unresolvedRetirement(let generation):
            return "Previous bridge generation \(generation) has not confirmed retirement."
        }
    }
}

// MARK: - Complete 24-Operation Inventory (Verified Against src/vip_fvs/bridge.py)

enum BridgeOperation: String, CaseIterable, Equatable, Hashable, Sendable {
    case search = "search"
    case searchHybrid = "search_hybrid"
    case searchVideo = "search_video"
    case searchVideoV2 = "search_video_v2"
    case searchPersonalLocal = "search_personal_local"
    case searchPersonalLocalLibrary = "search_personal_local_library"
    case searchByImage = "search_by_image"
    case searchByVideo = "search_by_video"
    case inspectVisualEvidence = "inspect_visual_evidence"
    case candidateDetail = "candidate_detail"
    case sourcePlayback = "source_playback"
    case cachedPreview = "cached_preview"
    case similarity = "similarity"
    case library = "library"
    case sourceIdentityPlayback = "source_identity_playback"
    case cachedPreviewIdentity = "cached_preview_identity"
    case collectionList = "collection_list"
    case collectionDetail = "collection_detail"
    case collectionCreate = "collection_create"
    case collectionRename = "collection_rename"
    case collectionAddCandidate = "collection_add_candidate"
    case collectionRemoveSelection = "collection_remove_selection"
    case indexManager = "index_manager"
    case indexManagerReconcile = "index_manager_reconcile"

    /// Operations that consume an authorized lease or mutate local state and therefore carry
    /// debit/execution uncertainty even on backend ERROR responses.
    var hasDebitOrMutationUncertaintyOnError: Bool {
        switch self {
        case .searchPersonalLocalLibrary, .searchPersonalLocal,
             .collectionCreate, .collectionRename, .collectionAddCandidate,
             .collectionRemoveSelection, .indexManagerReconcile:
            return true
        default:
            return false
        }
    }

    var maximumResponseBytes: Int {
        switch self {
        case .inspectVisualEvidence:
            return visualEvidenceMaximumStandalonePayloadBytes
        default:
            return maximumBridgeLineBytes
        }
    }
}

/// Discriminates legacy occurrence-only playback from aggregate exact-pair playback on the
/// shared `source_identity_playback` wire operation.
enum SourceIdentityPlaybackRequestVariant: Equatable, Sendable {
    case legacyOccurrenceOnly(occurrenceID: String)
    case aggregateExactPair(occurrenceID: String, sourceRevisionID: String)

    var occurrenceID: String {
        switch self {
        case .legacyOccurrenceOnly(let id), .aggregateExactPair(let id, _):
            return id
        }
    }

    var expectedSourceRevisionID: String? {
        switch self {
        case .legacyOccurrenceOnly:
            return nil
        case .aggregateExactPair(_, let rev):
            return rev
        }
    }
}

/// Typed request descriptor validated BEFORE serialization or pipe write.
struct TypedBridgeRequest: Sendable {
    let operation: BridgeOperation
    let arguments: [String: JSONArgumentValue]
    let playbackVariant: SourceIdentityPlaybackRequestVariant?

    init(
        operation: BridgeOperation,
        arguments: [String: JSONArgumentValue],
        playbackVariant: SourceIdentityPlaybackRequestVariant? = nil
    ) {
        self.operation = operation
        self.arguments = arguments
        self.playbackVariant = playbackVariant
    }

    func validateBeforeWrite() throws {
        switch operation {
        case .search:
            try requireNonEmptyString("query")
            try optionalIntInRange("top_k", min: 1, max: 1000)
        case .searchHybrid:
            try requireNonEmptyString("query")
            try optionalIntInRange("top_k", min: 1, max: 1000)
            try optionalIntInRange("per_query_top_k", min: 1, max: 1000)
        case .searchVideo, .searchVideoV2:
            try requireNonEmptyString("query")
            try optionalIntInRange("top_k", min: 1, max: 1000)
        case .searchPersonalLocal, .searchPersonalLocalLibrary:
            try requireNonEmptyString("query")
            try optionalIntInRange("top_k", min: 1, max: 100)
        case .searchByImage, .searchByVideo:
            try requireNonEmptyString("reference_id")
            try optionalIntInRange("top_k", min: 1, max: 100)
        case .inspectVisualEvidence:
            guard case .array(let items) = arguments["candidates"], (1...4).contains(items.count) else {
                throw BridgeError.preWriteValidationFailed("inspect_visual_evidence requires 1..4 candidates")
            }
        case .candidateDetail, .sourcePlayback:
            try requireNonEmptyString("candidate_ref")
        case .cachedPreview:
            try requireNonEmptyString("candidate_ref")
            try requireNonEmptyString("preview_kind")
        case .similarity:
            try requireNonEmptyString("candidate_ref")
            try requireNonEmptyString("mode")
            try optionalIntInRange("top_k", min: 1, max: 1000)
        case .library, .collectionList:
            try optionalIntInRange("limit", min: 1, max: 1000)
            try optionalIntInRange("offset", min: 0, max: Int.max)
        case .sourceIdentityPlayback:
            try requireNonEmptyString("occurrence_id")
            if let variant = playbackVariant {
                switch variant {
                case .legacyOccurrenceOnly(let occ):
                    guard !occ.isEmpty, arguments["source_revision_id"] == nil else {
                        throw BridgeError.preWriteValidationFailed("legacy source_identity_playback must not fabricate source_revision_id")
                    }
                case .aggregateExactPair(let occ, let rev):
                    guard !occ.isEmpty, !rev.isEmpty else {
                        throw BridgeError.preWriteValidationFailed("aggregate source_identity_playback requires non-empty occurrence_id and source_revision_id")
                    }
                    guard case .string(let argRev) = arguments["source_revision_id"], argRev == rev else {
                        throw BridgeError.preWriteValidationFailed("aggregate source_identity_playback source_revision_id mismatch")
                    }
                }
            } else if let revVal = arguments["source_revision_id"] {
                guard case .string(let rev) = revVal, !rev.isEmpty else {
                    throw BridgeError.preWriteValidationFailed("source_revision_id must be a non-empty string when present")
                }
            }
        case .cachedPreviewIdentity:
            try requireNonEmptyString("occurrence_id")
            try requireNonEmptyString("preview_kind")
        case .collectionDetail:
            try requireNonEmptyString("collection_id")
        case .collectionCreate:
            try requireNonEmptyString("title")
        case .collectionRename:
            try requireNonEmptyString("collection_id")
            try requireNonEmptyString("title")
        case .collectionAddCandidate:
            try requireNonEmptyString("collection_id")
            try requireNonEmptyString("candidate_ref")
        case .collectionRemoveSelection:
            try requireNonEmptyString("collection_id")
            try requireNonEmptyString("selection_id")
        case .indexManager, .indexManagerReconcile:
            guard arguments.isEmpty else {
                throw BridgeError.preWriteValidationFailed("\(operation.rawValue) takes no arguments")
            }
        }
    }

    private func requireNonEmptyString(_ key: String) throws {
        guard case .string(let value) = arguments[key], !value.isEmpty else {
            throw BridgeError.preWriteValidationFailed("\(operation.rawValue) requires non-empty \(key)")
        }
    }

    private func optionalIntInRange(_ key: String, min: Int, max: Int) throws {
        guard let raw = arguments[key] else { return }
        guard case .int(let value) = raw, value >= min, value <= max else {
            throw BridgeError.preWriteValidationFailed("\(operation.rawValue) \(key) out of range [\(min), \(max)]")
        }
    }
}

indirect enum JSONArgumentValue: Equatable, Sendable {
    case string(String)
    case int(Int)
    case double(Double)
    case bool(Bool)
    case null
    case array([JSONArgumentValue])
    case object([String: JSONArgumentValue])

    var foundationObject: Any {
        switch self {
        case .string(let s): return s
        case .int(let i): return NSNumber(value: i)
        case .double(let d): return NSNumber(value: d)
        case .bool(let b): return NSNumber(value: b)
        case .null: return NSNull()
        case .array(let a): return a.map(\.foundationObject)
        case .object(let o): return o.mapValues(\.foundationObject)
        }
    }
}

// MARK: - Strict JSON Duplicate-Key & Structure Scanner

/// Recursive-descent RFC 8259 JSON validator that rejects duplicate object keys at every nesting
/// level, trailing garbage, and non-standard literals without mutating input bytes.
enum StrictJSONValidator {
    @discardableResult
    static func validateObjectNoDuplicateKeys(_ data: Data) throws -> Range<Int>? {
        guard !data.isEmpty else {
            throw BridgeError.protocolViolation(.blankRecord)
        }
        guard String(bytes: data, encoding: .utf8) != nil else {
            throw BridgeError.protocolViolation(.invalidUTF8)
        }
        var parser = Scanner(bytes: Array(data))
        try parser.skipWhitespace()
        guard parser.peek == 0x7b /* { */ else {
            throw BridgeError.protocolViolation(.malformedJSON("top-level value must be a JSON object"))
        }
        try parser.parseObject(depth: 0)
        try parser.skipWhitespace()
        guard parser.isAtEnd else {
            throw BridgeError.protocolViolation(.malformedJSON("unexpected trailing tokens after JSON object"))
        }
        return parser.topLevelResultRange
    }

    private struct Scanner {
        let bytes: [UInt8]
        var index: Int = 0
        var topLevelResultRange: Range<Int>?
        static let maxDepth = 64

        var isAtEnd: Bool { index >= bytes.count }
        var peek: UInt8? { index < bytes.count ? bytes[index] : nil }

        mutating func skipWhitespace() throws {
            while index < bytes.count {
                switch bytes[index] {
                case 0x20, 0x09, 0x0a, 0x0d:
                    index += 1
                default:
                    return
                }
            }
        }

        mutating func parseValue(depth: Int) throws {
            guard depth <= Self.maxDepth else {
                throw BridgeError.protocolViolation(.malformedJSON("maximum JSON nesting depth exceeded"))
            }
            try skipWhitespace()
            guard let ch = peek else {
                throw BridgeError.protocolViolation(.malformedJSON("unexpected end of JSON"))
            }
            switch ch {
            case 0x7b: try parseObject(depth: depth + 1)
            case 0x5b: try parseArray(depth: depth + 1)
            case 0x22: _ = try parseString()
            case 0x74: try expectLiteral([0x74, 0x72, 0x75, 0x65]) // true
            case 0x66: try expectLiteral([0x66, 0x61, 0x6c, 0x73, 0x65]) // false
            case 0x6e: try expectLiteral([0x6e, 0x75, 0x6c, 0x6c]) // null
            case 0x2d, 0x30...0x39: try parseNumber()
            default:
                throw BridgeError.protocolViolation(.malformedJSON("unexpected byte 0x\(String(ch, radix: 16))"))
            }
        }

        mutating func parseObject(depth: Int) throws {
            guard depth <= Self.maxDepth else {
                throw BridgeError.protocolViolation(.malformedJSON("maximum JSON nesting depth exceeded"))
            }
            index += 1 // consume '{'
            try skipWhitespace()
            if peek == 0x7d /* } */ {
                index += 1
                return
            }
            var seenKeys = Set<String>()
            while true {
                try skipWhitespace()
                guard peek == 0x22 /* " */ else {
                    throw BridgeError.protocolViolation(.malformedJSON("expected object key string"))
                }
                let key = try parseString()
                if !seenKeys.insert(key).inserted {
                    throw BridgeError.protocolViolation(.duplicateJSONKey(key))
                }
                try skipWhitespace()
                guard peek == 0x3a /* : */ else {
                    throw BridgeError.protocolViolation(.malformedJSON("expected ':' after object key"))
                }
                index += 1
                try skipWhitespace()
                let valueStart = index
                try parseValue(depth: depth + 1)
                if depth == 0 && key == "result" {
                    topLevelResultRange = valueStart..<index
                }
                try skipWhitespace()
                guard let next = peek else {
                    throw BridgeError.protocolViolation(.malformedJSON("unterminated JSON object"))
                }
                if next == 0x2c /* , */ {
                    index += 1
                    continue
                }
                if next == 0x7d /* } */ {
                    index += 1
                    return
                }
                throw BridgeError.protocolViolation(.malformedJSON("expected ',' or '}' in object"))
            }
        }

        mutating func parseArray(depth: Int) throws {
            index += 1 // consume '['
            try skipWhitespace()
            if peek == 0x5d /* ] */ {
                index += 1
                return
            }
            while true {
                try parseValue(depth: depth + 1)
                try skipWhitespace()
                guard let next = peek else {
                    throw BridgeError.protocolViolation(.malformedJSON("unterminated JSON array"))
                }
                if next == 0x2c /* , */ {
                    index += 1
                    continue
                }
                if next == 0x5d /* ] */ {
                    index += 1
                    return
                }
                throw BridgeError.protocolViolation(.malformedJSON("expected ',' or ']' in array"))
            }
        }

        mutating func parseString() throws -> String {
            let start = index
            index += 1 // consume opening '"'
            var hasEscape = false
            while index < bytes.count {
                let b = bytes[index]
                if b == 0x22 /* " */ {
                    let end = index
                    index += 1
                    if !hasEscape {
                        guard let decoded = String(bytes: bytes[(start + 1)..<end], encoding: .utf8) else {
                            throw BridgeError.protocolViolation(.invalidUTF8)
                        }
                        return decoded
                    }
                    let slice = Data(bytes[start...end])
                    guard let decoded = try? JSONDecoder().decode(String.self, from: slice) else {
                        throw BridgeError.protocolViolation(.malformedJSON("invalid JSON string escape"))
                    }
                    return decoded
                }
                if b == 0x5c /* \ */ {
                    hasEscape = true
                    index += 1
                    guard index < bytes.count else {
                        throw BridgeError.protocolViolation(.malformedJSON("unterminated string escape"))
                    }
                    let esc = bytes[index]
                    switch esc {
                    case 0x22, 0x5c, 0x2f, 0x62, 0x66, 0x6e, 0x72, 0x74:
                        index += 1
                    case 0x75: // \uXXXX
                        guard index + 4 < bytes.count else {
                            throw BridgeError.protocolViolation(.malformedJSON("truncated \\u escape"))
                        }
                        for offset in 1...4 {
                            let h = bytes[index + offset]
                            let validHex = (h >= 0x30 && h <= 0x39)
                                || (h >= 0x41 && h <= 0x46)
                                || (h >= 0x61 && h <= 0x66)
                            guard validHex else {
                                throw BridgeError.protocolViolation(.malformedJSON("invalid hex in \\u escape"))
                            }
                        }
                        index += 5
                    default:
                        throw BridgeError.protocolViolation(.malformedJSON("invalid escape sequence"))
                    }
                    continue
                }
                if b < 0x20 {
                    throw BridgeError.protocolViolation(.malformedJSON("unescaped control character in string"))
                }
                index += 1
            }
            throw BridgeError.protocolViolation(.malformedJSON("unterminated JSON string"))
        }

        mutating func parseNumber() throws {
            if peek == 0x2d /* - */ { index += 1 }
            guard let firstDigit = peek else {
                throw BridgeError.protocolViolation(.malformedJSON("incomplete number"))
            }
            if firstDigit == 0x30 /* 0 */ {
                index += 1
            } else if firstDigit >= 0x31 && firstDigit <= 0x39 {
                index += 1
                while let d = peek, d >= 0x30 && d <= 0x39 { index += 1 }
            } else {
                throw BridgeError.protocolViolation(.malformedJSON("invalid number"))
            }
            if peek == 0x2e /* . */ {
                index += 1
                guard let frac = peek, frac >= 0x30 && frac <= 0x39 else {
                    throw BridgeError.protocolViolation(.malformedJSON("invalid fractional number"))
                }
                while let d = peek, d >= 0x30 && d <= 0x39 { index += 1 }
            }
            if peek == 0x65 || peek == 0x45 /* e/E */ {
                index += 1
                if peek == 0x2b || peek == 0x2d { index += 1 }
                guard let exp = peek, exp >= 0x30 && exp <= 0x39 else {
                    throw BridgeError.protocolViolation(.malformedJSON("invalid exponent"))
                }
                while let d = peek, d >= 0x30 && d <= 0x39 { index += 1 }
            }
        }

        mutating func expectLiteral(_ expected: [UInt8]) throws {
            guard index + expected.count <= bytes.count else {
                throw BridgeError.protocolViolation(.malformedJSON("truncated literal"))
            }
            for (offset, b) in expected.enumerated() {
                guard bytes[index + offset] == b else {
                    throw BridgeError.protocolViolation(.malformedJSON("invalid literal"))
                }
            }
            index += expected.count
        }
    }
}

// MARK: - Common Envelope & Typed Operation Codec

enum BridgeEnvelopeStatus: String, Equatable, Sendable {
    case ok = "OK"
    case noMatch = "NO_MATCH"
    case error = "ERROR"
    case unavailable = "UNAVAILABLE"
}

enum BridgeInnerStatus: String, Equatable, Sendable {
    case ok = "OK"
    case noMatch = "NO_MATCH"
    case hybrid = "HYBRID"
    case denseOnly = "DENSE_ONLY"
    case sparseOnly = "SPARSE_ONLY"
    case abstain = "ABSTAIN"
    case error = "ERROR"
    case unavailable = "UNAVAILABLE"
}

struct ValidatedCommonEnvelope: Sendable {
    let protocolVersion: Int
    let requestID: String
    let status: BridgeEnvelopeStatus
    let outerErrorCode: String?
    let innerStatus: BridgeInnerStatus?
    let innerErrorCode: String?
    let rawBytes: Data
    let rawResultBytes: Data?
}

struct BridgeWireCodec {
    private static let allowedOuterKeys: Set<String> = [
        "protocol_version", "request_id", "status", "error_code", "result",
    ]
    private static let authorizationDenialCodes: Set<String> = [
        "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED",
        "PERSONAL_LOCAL_SEARCH_REFUSED",
        "SOURCE_PLAYBACK_DENIED",
        "SOURCE_PLAYBACK_POLICY_DENIED",
    ]

    /// Encode a validated request into a single LF-terminated NDJSON frame <= 65,536 bytes.
    static func encodeRequestFrame(
        requestID: String,
        request: TypedBridgeRequest
    ) throws -> Data {
        try request.validateBeforeWrite()
        let payload: [String: Any] = [
            "protocol_version": 1,
            "request_id": requestID,
            "operation": request.operation.rawValue,
            "arguments": request.arguments.mapValues(\.foundationObject),
        ]
        guard JSONSerialization.isValidJSONObject(payload) else {
            throw BridgeError.preWriteValidationFailed("request arguments are not valid JSON")
        }
        var bytes = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        // Enforce LF-inclusive 65,536-byte transport limit
        guard bytes.count + 1 <= maximumBridgeLineBytes else {
            throw BridgeError.requestTooLarge
        }
        bytes.append(0x0a)
        return bytes
    }

    /// Stage 1: Common envelope validation (independent of operation-specific payload decoding).
    static func validateCommonEnvelope(
        rawLineBytes: Data,
        expectedRequestID: String,
        maximumBytes: Int = defaultMaximumStandalonePayloadBytes
    ) throws -> ValidatedCommonEnvelope {
        guard rawLineBytes.count <= maximumBytes else {
            throw BridgeError.responseTooLarge
        }
        let topLevelResultRange = try StrictJSONValidator.validateObjectNoDuplicateKeys(rawLineBytes)

        let jsonObj: Any
        do {
            jsonObj = try JSONSerialization.jsonObject(with: rawLineBytes, options: [])
        } catch {
            throw BridgeError.protocolViolation(.malformedJSON(error.localizedDescription))
        }
        guard let dict = jsonObj as? [String: Any] else {
            throw BridgeError.protocolViolation(.malformedJSON("envelope is not a JSON object"))
        }

        let unexpectedOuterKeys = Set(dict.keys).subtracting(allowedOuterKeys)
        guard unexpectedOuterKeys.isEmpty else {
            throw BridgeError.protocolViolation(.contradictoryEnvelope(
                "unexpected outer keys: \(unexpectedOuterKeys.sorted().joined(separator: ","))"
            ))
        }

        // Strict protocol_version == 1 (must be integer, never boolean or double)
        guard let protoNum = dict["protocol_version"] as? NSNumber,
              CFGetTypeID(protoNum) != CFBooleanGetTypeID(),
              protoNum.intValue == 1,
              Double(protoNum.intValue) == protoNum.doubleValue else {
            throw BridgeError.protocolViolation(.unsupportedProtocolVersion(dict["protocol_version"] as? Int))
        }

        // Exact request_id match
        let actualRequestID = dict["request_id"] as? String
        guard let actualRequestID, actualRequestID == expectedRequestID else {
            throw BridgeError.protocolViolation(.requestIDMismatch(expected: expectedRequestID, actual: actualRequestID))
        }

        // Recognized envelope status
        guard let rawStatus = dict["status"] as? String,
              let envelopeStatus = BridgeEnvelopeStatus(rawValue: rawStatus) else {
            throw BridgeError.protocolViolation(.unrecognizedEnvelopeStatus(String(describing: dict["status"])))
        }

        // Outer error_code typing
        let outerErrorCode: String?
        if let rawErr = dict["error_code"], !(rawErr is NSNull) {
            guard let errStr = rawErr as? String, !errStr.isEmpty else {
                throw BridgeError.protocolViolation(.contradictoryEnvelope("outer error_code must be non-empty string or null"))
            }
            outerErrorCode = errStr
        } else {
            outerErrorCode = nil
        }

        // Result object typing
        let resultDict: [String: Any]?
        if let rawResult = dict["result"], !(rawResult is NSNull) {
            guard let obj = rawResult as? [String: Any] else {
                throw BridgeError.protocolViolation(.contradictoryEnvelope("result must be a JSON object"))
            }
            resultDict = obj
        } else {
            resultDict = nil
        }

        // Contradiction rules between outer status, outer error_code, and result
        switch envelopeStatus {
        case .ok, .noMatch:
            if let outerErrorCode {
                throw BridgeError.protocolViolation(.contradictoryEnvelope(
                    "nominal \(envelopeStatus.rawValue) envelope carried outer error_code '\(outerErrorCode)'"
                ))
            }
            guard let resultDict else {
                throw BridgeError.protocolViolation(.missingResultObject)
            }
            guard let rawInner = resultDict["status"] as? String,
                  let innerStatus = BridgeInnerStatus(rawValue: rawInner) else {
                throw BridgeError.protocolViolation(.unrecognizedInnerStatus(resultDict["status"] as? String))
            }
            // Validate outer <-> inner status consistency (mirrors bridge.py lines 215-221)
            if envelopeStatus == .ok {
                guard innerStatus == .ok || innerStatus == .hybrid || innerStatus == .denseOnly || innerStatus == .sparseOnly else {
                    throw BridgeError.protocolViolation(.contradictoryEnvelope(
                        "outer OK incompatible with inner \(innerStatus.rawValue)"
                    ))
                }
            } else { // .noMatch
                guard innerStatus == .noMatch || innerStatus == .abstain else {
                    throw BridgeError.protocolViolation(.contradictoryEnvelope(
                        "outer NO_MATCH incompatible with inner \(innerStatus.rawValue)"
                    ))
                }
            }
            let innerErr = nonNullString(resultDict["error_code"])
            if innerErr != nil && innerStatus != .abstain {
                throw BridgeError.protocolViolation(.contradictoryEnvelope(
                    "nominal \(innerStatus.rawValue) result carried non-null error_code"
                ))
            }
            guard let resultRange = topLevelResultRange else {
                throw BridgeError.protocolViolation(.missingResultObject)
            }
            // Preserve the exact original unmutated JSON bytes of `result` (no JSONSerialization round-trip).
            let rawResultBytes = Data(rawLineBytes[resultRange])
            return ValidatedCommonEnvelope(
                protocolVersion: 1,
                requestID: actualRequestID,
                status: envelopeStatus,
                outerErrorCode: nil,
                innerStatus: innerStatus,
                innerErrorCode: innerErr,
                rawBytes: rawLineBytes,
                rawResultBytes: rawResultBytes
            )

        case .error, .unavailable:
            var innerStatus: BridgeInnerStatus?
            var innerErr: String?
            var rawResultBytes: Data?
            if let resultDict {
                guard let rawInner = resultDict["status"] as? String,
                      let parsedInner = BridgeInnerStatus(rawValue: rawInner) else {
                    throw BridgeError.protocolViolation(.unrecognizedInnerStatus(resultDict["status"] as? String))
                }
                if parsedInner != .error && parsedInner != .unavailable {
                    throw BridgeError.protocolViolation(.contradictoryEnvelope(
                        "outer \(envelopeStatus.rawValue) incompatible with inner \(parsedInner.rawValue)"
                    ))
                }
                innerStatus = parsedInner
                innerErr = nonNullString(resultDict["error_code"])
                if let resultRange = topLevelResultRange {
                    rawResultBytes = Data(rawLineBytes[resultRange])
                }
            }
            guard outerErrorCode != nil || innerErr != nil else {
                throw BridgeError.protocolViolation(.contradictoryEnvelope(
                    "\(envelopeStatus.rawValue) envelope missing error_code"
                ))
            }
            return ValidatedCommonEnvelope(
                protocolVersion: 1,
                requestID: actualRequestID,
                status: envelopeStatus,
                outerErrorCode: outerErrorCode,
                innerStatus: innerStatus,
                innerErrorCode: innerErr,
                rawBytes: rawLineBytes,
                rawResultBytes: rawResultBytes
            )
        }
    }

    /// Stage 2: Operation-specific typed payload validation under the admitted request contract.
    static func validateOperationPayload(
        envelope: ValidatedCommonEnvelope,
        request: TypedBridgeRequest
    ) throws {
        // Error/unavailable envelopes are valid synchronized backend outcomes; do not reject
        // them as protocol violations unless they are structurally malformed.
        if envelope.status == .error || envelope.status == .unavailable {
            return
        }
        guard let resultBytes = envelope.rawResultBytes,
              let resultObj = try JSONSerialization.jsonObject(with: resultBytes, options: []) as? [String: Any] else {
            throw BridgeError.protocolViolation(.missingResultObject)
        }

        switch request.operation {
        case .search:
            try requireArray(resultObj, key: "candidates", op: request.operation)

        case .searchHybrid:
            try requireArray(resultObj, key: "candidates", op: request.operation)
            // Hybrid ABSTAIN is a completed empty-result outcome with lexical metadata preserved.
            if envelope.innerStatus == .abstain {
                guard let cands = resultObj["candidates"] as? [Any], cands.isEmpty else {
                    throw BridgeError.protocolViolation(.invalidOperationPayload(
                        operation: request.operation.rawValue,
                        detail: "ABSTAIN must not return non-empty candidates"
                    ))
                }
            }

        case .searchVideo, .searchVideoV2:
            try requireArray(resultObj, key: "hits", op: request.operation)
            if let hits = resultObj["hits"] as? [[String: Any]] {
                for hit in hits {
                    try validateExactPTSWindow(hit, op: request.operation)
                }
            }

        case .searchPersonalLocal:
            try requireArray(resultObj, key: "hits", op: request.operation)
            if let hits = resultObj["hits"] as? [[String: Any]] {
                for hit in hits {
                    try validateExactPTSWindow(hit, op: request.operation)
                }
            }

        case .searchPersonalLocalLibrary:
            let decoded = try decodePersonalLocalSearchResponse(from: resultBytes)
            if envelope.status == .ok || envelope.status == .noMatch {
                guard let opDiscriminator = resultObj["operation"] as? String,
                      opDiscriminator == "personal-local-library-search" else {
                    throw BridgeError.protocolViolation(.invalidOperationPayload(
                        operation: request.operation.rawValue,
                        detail: "missing or invalid operation discriminator"
                    ))
                }
                guard let queryID = decoded.query_id, !queryID.isEmpty,
                      let snapshot = decoded.snapshot_sha256, !snapshot.isEmpty,
                      let querySHA = decoded.query_sha256, !querySHA.isEmpty,
                      let compat = decoded.compatibility_sha256, !compat.isEmpty else {
                    throw BridgeError.protocolViolation(.invalidOperationPayload(
                        operation: request.operation.rawValue,
                        detail: "missing required query/snapshot/compatibility identity fields"
                    ))
                }
                if case .string(let submittedQuery) = request.arguments["query"] {
                    let expectedDigest = sha256Hex(submittedQuery)
                    guard querySHA == expectedDigest else {
                        throw BridgeError.protocolViolation(.invalidOperationPayload(
                            operation: request.operation.rawValue,
                            detail: "query_sha256 mismatch"
                        ))
                    }
                }
                for hit in decoded.hits {
                    guard hit.timebase_num > 0, hit.timebase_den > 0,
                          hit.end_pts_exclusive >= hit.start_pts,
                          !hit.generation_id.isEmpty, !hit.revision_id.isEmpty,
                          !hit.occurrence_id.isEmpty, !hit.source_revision_id.isEmpty,
                          !hit.source_sha256.isEmpty, !hit.window_fingerprint.isEmpty,
                          !hit.evidence_class.isEmpty else {
                        throw BridgeError.protocolViolation(.invalidOperationPayload(
                            operation: request.operation.rawValue,
                            detail: "hit failed exact identity or temporal evidence invariant"
                        ))
                    }
                }
            }

        case .searchByImage, .searchByVideo:
            try requireArray(resultObj, key: "hits", op: request.operation)

        case .inspectVisualEvidence:
            guard resultObj["status"] is String else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing status"
                ))
            }

        case .candidateDetail:
            guard resultObj["candidate"] is [String: Any] else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing candidate object"
                ))
            }

        case .sourcePlayback:
            guard resultObj["availability"] is String else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing availability"
                ))
            }

        case .sourceIdentityPlayback:
            let decoded = try JSONDecoder().decode(PersonalLocalPlaybackResponse.self, from: resultBytes)
            guard decoded.availability == "AVAILABLE",
                  decoded.occurrence_identity_state == "VERIFIED",
                  decoded.custody_state == "PRESERVED",
                  let locator = decoded.source_locator, locator.hasPrefix("/") else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue,
                    detail: "OK source_identity_playback missing verified custody or absolute source_locator"
                ))
            }
            let expectedOcc = request.playbackVariant?.occurrenceID ?? {
                if case .string(let s) = request.arguments["occurrence_id"] { return s }
                return ""
            }()
            guard decoded.occurrence_id == expectedOcc else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue,
                    detail: "occurrence_id mismatch"
                ))
            }
            if let expectedRev = request.playbackVariant?.expectedSourceRevisionID {
                guard decoded.source_revision_id == expectedRev else {
                    throw BridgeError.protocolViolation(.invalidOperationPayload(
                        operation: request.operation.rawValue,
                        detail: "aggregate exact-pair source_revision_id mismatch"
                    ))
                }
            } else if case .string(let argRev) = request.arguments["source_revision_id"] {
                guard decoded.source_revision_id == argRev else {
                    throw BridgeError.protocolViolation(.invalidOperationPayload(
                        operation: request.operation.rawValue,
                        detail: "source_revision_id mismatch"
                    ))
                }
            }

        case .cachedPreview, .cachedPreviewIdentity:
            guard resultObj["availability"] is String,
                  resultObj["preview_kind"] is String else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing preview availability or kind"
                ))
            }

        case .similarity:
            try requireArray(resultObj, key: "candidates", op: request.operation)

        case .library:
            try requireArray(resultObj, key: "sources", op: request.operation)

        case .collectionList:
            try requireArray(resultObj, key: "collections", op: request.operation)

        case .collectionDetail:
            try requireArray(resultObj, key: "selections", op: request.operation)

        case .collectionCreate, .collectionRename:
            guard resultObj["collection"] is [String: Any] else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing collection object"
                ))
            }

        case .collectionAddCandidate, .collectionRemoveSelection, .indexManager, .indexManagerReconcile:
            guard resultObj["status"] is String else {
                throw BridgeError.protocolViolation(.invalidOperationPayload(
                    operation: request.operation.rawValue, detail: "missing status"
                ))
            }
        }
    }

    static func decodePersonalLocalSearchResponse(from resultBytes: Data) throws -> PersonalLocalSearchResponse {
        do {
            return try JSONDecoder().decode(PersonalLocalSearchResponse.self, from: resultBytes)
        } catch {
            throw BridgeError.protocolViolation(.invalidOperationPayload(
                operation: BridgeOperation.searchPersonalLocalLibrary.rawValue,
                detail: error.localizedDescription
            ))
        }
    }

    static func decodePersonalLocalPlaybackResponse(from resultBytes: Data) throws -> PersonalLocalPlaybackResponse {
        do {
            return try JSONDecoder().decode(PersonalLocalPlaybackResponse.self, from: resultBytes)
        } catch {
            throw BridgeError.protocolViolation(.invalidOperationPayload(
                operation: BridgeOperation.sourceIdentityPlayback.rawValue,
                detail: error.localizedDescription
            ))
        }
    }

    static func isAuthorizationDenial(code: String?) -> Bool {
        guard let code else { return false }
        return authorizationDenialCodes.contains(code)
    }

    static func sha256Hex(_ text: String) -> String {
        SHA256.hash(data: Data(text.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    private static func nonNullString(_ value: Any?) -> String? {
        guard let s = value as? String, !s.isEmpty else { return nil }
        return s
    }

    private static func requireArray(_ dict: [String: Any], key: String, op: BridgeOperation) throws {
        guard dict[key] is [Any] else {
            throw BridgeError.protocolViolation(.invalidOperationPayload(
                operation: op.rawValue, detail: "missing required array '\(key)'"
            ))
        }
    }

    private static func validateExactPTSWindow(_ hit: [String: Any], op: BridgeOperation) throws {
        guard let startNum = hit["start_pts"] as? NSNumber,
              let endNum = hit["end_pts_exclusive"] as? NSNumber,
              let tbNum = hit["timebase_num"] as? NSNumber,
              let tbDen = hit["timebase_den"] as? NSNumber,
              CFGetTypeID(startNum) != CFBooleanGetTypeID(),
              CFGetTypeID(endNum) != CFBooleanGetTypeID(),
              CFGetTypeID(tbNum) != CFBooleanGetTypeID(),
              CFGetTypeID(tbDen) != CFBooleanGetTypeID(),
              !CFNumberIsFloatType(startNum as CFNumber),
              !CFNumberIsFloatType(endNum as CFNumber),
              !CFNumberIsFloatType(tbNum as CFNumber),
              !CFNumberIsFloatType(tbDen as CFNumber) else {
            throw BridgeError.protocolViolation(.invalidOperationPayload(
                operation: op.rawValue, detail: "hit missing exact integer PTS/timebase fields"
            ))
        }
        guard tbNum.int64Value > 0, tbDen.int64Value > 0, endNum.int64Value >= startNum.int64Value else {
            throw BridgeError.protocolViolation(.invalidOperationPayload(
                operation: op.rawValue, detail: "hit has invalid PTS/timebase bounds"
            ))
        }
    }
}
