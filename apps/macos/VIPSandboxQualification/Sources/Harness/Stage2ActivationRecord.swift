import Foundation
import CoreFoundation
import CryptoKit

private enum Stage2CanonicalJSON: Codable {
    case object([String: Stage2CanonicalJSON]), array([Stage2CanonicalJSON]), string(String), integer(Int64), unsigned(UInt64), decimal(Double), boolean(Bool), null
    init(from decoder: Decoder) throws {
        let value = try decoder.singleValueContainer()
        if value.decodeNil() { self = .null }
        else if let boolean = try? value.decode(Bool.self) { self = .boolean(boolean) }
        else if let integer = try? value.decode(Int64.self) { self = .integer(integer) }
        else if let unsigned = try? value.decode(UInt64.self) { self = .unsigned(unsigned) }
        else if let decimal = try? value.decode(Double.self) { self = .decimal(decimal) }
        else if let string = try? value.decode(String.self) { self = .string(string) }
        else if let array = try? value.decode([Stage2CanonicalJSON].self) { self = .array(array) }
        else { self = .object(try value.decode([String: Stage2CanonicalJSON].self)) }
    }
    func encode(to encoder: Encoder) throws {
        var value = encoder.singleValueContainer()
        switch self {
        case .object(let object): try value.encode(object)
        case .array(let array): try value.encode(array)
        case .string(let string): try value.encode(string)
        case .integer(let integer): try value.encode(integer)
        case .unsigned(let unsigned): try value.encode(unsigned)
        case .decimal(let decimal): try value.encode(decimal)
        case .boolean(let boolean): try value.encode(boolean)
        case .null: try value.encodeNil()
        }
    }
}

public enum Stage2SuccessorManifestIntegrity {
    public static let canonicalization = "UTF-8 JSON, lexicographically sorted object keys, compact separators, non-ASCII preserved; hash the document with integrity.canonicalPayloadSHA256 set to the empty string."
    public static func canonicalPayloadDigest(_ data: Data) throws -> String {
        guard var object = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              var integrity = object["integrity"] as? [String: Any],
              integrity["canonicalization"] as? String == canonicalization else { throw HarnessError.invalidManifest }
        integrity["canonicalPayloadSHA256"] = ""
        object["integrity"] = integrity
        let raw = try JSONSerialization.data(withJSONObject: object)
        let value = try JSONDecoder().decode(Stage2CanonicalJSON.self, from: raw)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let canonical = try encoder.encode(value)
        return SHA256.hash(data: canonical).map { String(format: "%02x", $0) }.joined()
    }

    public static func validate(_ data: Data) throws -> String {
        guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let integrity = object["integrity"] as? [String: Any],
              let expected = integrity["canonicalPayloadSHA256"] as? String,
              expected.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil else { throw HarnessError.invalidManifest }
        let observed = try canonicalPayloadDigest(data)
        guard observed == expected else { throw HarnessError.invalidManifest }
        return observed
    }
}

public struct Stage2SystemToolActivationIdentity: Equatable {
    public let path: String
    public let sha256: String
    public init(path: String, sha256: String) { self.path = path; self.sha256 = sha256 }
}

public struct Stage2ActivationContract: Equatable {
    public let attemptID: String
    public let architectDirectiveID: String
    public let ownerApprovalEvidenceReference: String
    public let successorManifestSHA256: String
    public let operationalSourceCommit: String
    public let operationalSourceTree: String
    public let buildInputCommitmentSHA256: String
    public let compiledLauncherSHA256: String
    public let acceptedArtifacts: [String: String]
    public let systemToolIdentities: [Stage2SystemToolActivationIdentity]
    public let durableAdmissionMarkerPath: String
    public let allowedOperations: [String]
    public let filesystemMutationScope: [String]
    public let loopbackEndpoints: [String]
    public let deadlines: [String: UInt64]
    public let abortAndPreservationRules: [String]
    public let optionalDetachAuthorized: Bool

    private init(attemptID: String, architectDirectiveID: String, ownerApprovalEvidenceReference: String,
                successorManifestSHA256: String, operationalSourceCommit: String, operationalSourceTree: String,
                buildInputCommitmentSHA256: String, compiledLauncherSHA256: String, acceptedArtifacts: [String: String],
                systemToolIdentities: [Stage2SystemToolActivationIdentity], durableAdmissionMarkerPath: String,
                allowedOperations: [String], filesystemMutationScope: [String], loopbackEndpoints: [String],
                deadlines: [String: UInt64], abortAndPreservationRules: [String], optionalDetachAuthorized: Bool) {
        self.attemptID = attemptID
        self.architectDirectiveID = architectDirectiveID
        self.ownerApprovalEvidenceReference = ownerApprovalEvidenceReference
        self.successorManifestSHA256 = successorManifestSHA256
        self.operationalSourceCommit = operationalSourceCommit
        self.operationalSourceTree = operationalSourceTree
        self.buildInputCommitmentSHA256 = buildInputCommitmentSHA256
        self.compiledLauncherSHA256 = compiledLauncherSHA256
        self.acceptedArtifacts = acceptedArtifacts
        self.systemToolIdentities = systemToolIdentities
        self.durableAdmissionMarkerPath = durableAdmissionMarkerPath
        self.allowedOperations = allowedOperations
        self.filesystemMutationScope = filesystemMutationScope
        self.loopbackEndpoints = loopbackEndpoints
        self.deadlines = deadlines
        self.abortAndPreservationRules = abortAndPreservationRules
        self.optionalDetachAuthorized = optionalDetachAuthorized
    }

    public static func bind(validatedManifest: Stage2ValidatedSuccessorManifest,
                            operationalSourceCommit: String, operationalSourceTree: String,
                            buildInputCommitmentSHA256: String,
                            compiledLauncherSHA256: String, architectDirectiveID: String,
                            ownerApprovalEvidenceReference: String, optionalDetachAuthorized: Bool) throws -> Stage2ActivationContract {
        let manifest = validatedManifest.manifest
        try manifest.validate()
        let successorManifestSHA256 = validatedManifest.sha256
        guard manifest.schema == "vip.rul164.stage2-operation-manifest.v2",
              manifest.integrity?.canonicalPayloadSHA256 == successorManifestSHA256,
              successorManifestSHA256.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil,
              operationalSourceCommit.range(of: #"^[0-9a-f]{40}$"#, options: .regularExpression) != nil,
              operationalSourceTree.range(of: #"^[0-9a-f]{40}$"#, options: .regularExpression) != nil,
              buildInputCommitmentSHA256.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil,
              compiledLauncherSHA256.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil,
              architectDirectiveID.range(of: #"^VIP-RUL-[0-9]{3}$"#, options: .regularExpression) != nil,
              !ownerApprovalEvidenceReference.isEmpty, ownerApprovalEvidenceReference.count <= 512 else { throw HarnessError.invalidActivationRecord }
        let artifacts = ["app": manifest.acceptedArtifacts.appExecutableSha256,
            "helper": manifest.acceptedArtifacts.helperExecutableSha256,
            "control": manifest.acceptedArtifacts.loopbackControlSha256,
            "bundleManifest": manifest.acceptedArtifacts.bundleManifestSha256,
            "appEntitlements": manifest.acceptedArtifacts.appEntitlementSha256,
            "helperEntitlements": manifest.acceptedArtifacts.helperEntitlementSha256]
        let marker = manifest.paths.qualificationRoot + "/.build/stage2/attempt-\(manifest.proposedAttemptId).consumed"
        let operations = Stage2Manifest.orderedOperationIDs.filter { $0 != Stage2OperationID.optionalExactVolumeDetach.rawValue }
        let mutationScope = [manifest.paths.stage2Root, manifest.paths.sparseImage, manifest.paths.mountPoint,
            manifest.paths.userSentinelParent, manifest.paths.userSentinel, manifest.paths.tmpSentinelParent, manifest.paths.tmpSentinel]
        let deadlines: [String: UInt64] = ["globalBudgetNs": manifest.globalBudgetNs,
            "operationalStopStartOffsetNs": manifest.operationalStopStartOffsetNs, "stopReapReserveNs": manifest.stopReapReserveNs,
            "termGraceMaxNs": manifest.termGraceMaxNs, "directChildReapMaxNs": manifest.directChildReapMaxNs,
            "postAttemptEvidenceMaxNs": manifest.postAttemptEvidenceMaxNs, "separateDetachMaxNs": manifest.separateDetachMaxNs]
        return Stage2ActivationContract(attemptID: manifest.proposedAttemptId, architectDirectiveID: architectDirectiveID,
            ownerApprovalEvidenceReference: ownerApprovalEvidenceReference, successorManifestSHA256: successorManifestSHA256,
            operationalSourceCommit: operationalSourceCommit, operationalSourceTree: operationalSourceTree,
            buildInputCommitmentSHA256: buildInputCommitmentSHA256,
            compiledLauncherSHA256: compiledLauncherSHA256, acceptedArtifacts: artifacts,
            systemToolIdentities: Stage2SystemToolBaseline.ordered.map { .init(path: $0.path, sha256: $0.sha256) },
            durableAdmissionMarkerPath: marker, allowedOperations: operations, filesystemMutationScope: mutationScope,
            loopbackEndpoints: manifest.allowedEndpoints, deadlines: deadlines,
            abortAndPreservationRules: ["one attempt only", "stop on missing prerequisite or mismatched identity", "preserve all evidence", "no retry"],
            optionalDetachAuthorized: optionalDetachAuthorized)
    }
}

/// A syntactically valid, locally contract-matched record. It records its
/// source digest but does not authenticate the human Owner or approval.
public struct Stage2ValidatedActivationRecord: Equatable {
    public let digest: String
    public let attemptID: String
    public let architectDirectiveID: String
    public let ownerApprovalEvidenceReference: String
    public let optionalDetachAuthorized: Bool
    let canonicalBytes: Data
    let contract: Stage2ActivationContract

    fileprivate init(digest: String, attemptID: String, architectDirectiveID: String,
                     ownerApprovalEvidenceReference: String, optionalDetachAuthorized: Bool, canonicalBytes: Data,
                     contract: Stage2ActivationContract) {
        self.digest = digest
        self.attemptID = attemptID
        self.architectDirectiveID = architectDirectiveID
        self.ownerApprovalEvidenceReference = ownerApprovalEvidenceReference
        self.optionalDetachAuthorized = optionalDetachAuthorized
        self.canonicalBytes = canonicalBytes
        self.contract = contract
    }
}

public enum Stage2ActivationRecordValidator {
    private static let topKeys: Set<String> = [
        "schema", "attemptId", "architectDirectiveId", "ownerApprovalEvidenceReference",
        "successorManifestSHA256", "operationalSourceCommit", "operationalSourceTree", "buildInputCommitmentSHA256",
        "compiledLauncherSHA256", "acceptedArtifacts", "systemToolIdentities",
        "durableAdmissionMarkerPath", "allowedOperations", "filesystemMutationScope",
        "loopbackEndpoints", "deadlines", "abortAndPreservationRules", "optionalDetachAuthorized",
        "trustModel",
    ]

    public static func validate(_ data: Data, against expected: Stage2ActivationContract) throws -> Stage2ValidatedActivationRecord {
        guard let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              Set(root.keys) == topKeys,
              let canonical = canonicalJSON(root), canonical == data,
              string(root, "schema") == "vip.rul168.stage2.activation-record.v2",
              string(root, "attemptId") == expected.attemptID,
              string(root, "architectDirectiveId") == expected.architectDirectiveID,
              string(root, "ownerApprovalEvidenceReference") == expected.ownerApprovalEvidenceReference,
              string(root, "successorManifestSHA256") == expected.successorManifestSHA256,
              string(root, "operationalSourceCommit") == expected.operationalSourceCommit,
              string(root, "operationalSourceTree") == expected.operationalSourceTree,
              string(root, "buildInputCommitmentSHA256") == expected.buildInputCommitmentSHA256,
              string(root, "compiledLauncherSHA256") == expected.compiledLauncherSHA256,
              string(root, "durableAdmissionMarkerPath") == expected.durableAdmissionMarkerPath,
              stringArray(root, "allowedOperations") == expected.allowedOperations,
              stringArray(root, "filesystemMutationScope") == expected.filesystemMutationScope,
              stringArray(root, "loopbackEndpoints") == expected.loopbackEndpoints,
              stringArray(root, "abortAndPreservationRules") == expected.abortAndPreservationRules,
              bool(root, "optionalDetachAuthorized") == expected.optionalDetachAuthorized,
              trustModelIsExact(root["trustModel"]),
              validSHA256(expected.successorManifestSHA256), validSHA256(expected.buildInputCommitmentSHA256),
              validSHA256(expected.compiledLauncherSHA256),
              expected.attemptID == "rul156-20261216-b", expected.architectDirectiveID.range(of: #"^VIP-RUL-[0-9]{3}$"#, options: .regularExpression) != nil,
              !expected.ownerApprovalEvidenceReference.isEmpty, expected.ownerApprovalEvidenceReference.count <= 512,
              expected.operationalSourceCommit.range(of: #"^[0-9a-f]{40}$"#, options: .regularExpression) != nil,
              expected.operationalSourceTree.range(of: #"^[0-9a-f]{40}$"#, options: .regularExpression) != nil,
              try artifacts(root) == expected.acceptedArtifacts,
              try tools(root) == expected.systemToolIdentities,
              try deadlines(root) == expected.deadlines else { throw HarnessError.invalidActivationRecord }

        let digest = SHA256.hash(data: canonical).map { String(format: "%02x", $0) }.joined()
        return Stage2ValidatedActivationRecord(digest: digest, attemptID: expected.attemptID,
            architectDirectiveID: expected.architectDirectiveID,
            ownerApprovalEvidenceReference: expected.ownerApprovalEvidenceReference,
            optionalDetachAuthorized: expected.optionalDetachAuthorized, canonicalBytes: canonical, contract: expected)
    }

    private static func canonicalJSON(_ object: [String: Any]) -> Data? {
        try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes])
    }
    private static func string(_ object: [String: Any], _ key: String) -> String? { object[key] as? String }
    private static func bool(_ object: [String: Any], _ key: String) -> Bool? {
        guard let value = object[key] as? NSNumber, CFGetTypeID(value) == CFBooleanGetTypeID() else { return nil }
        return value.boolValue
    }
    private static func stringArray(_ object: [String: Any], _ key: String) -> [String]? {
        guard let values = object[key] as? [String], values.allSatisfy({ !$0.isEmpty }), Set(values).count == values.count else { return nil }
        return values
    }
    private static func trustModelIsExact(_ value: Any?) -> Bool {
        guard let trust = value as? [String: Any], Set(trust.keys) == ["humanOwnerAuthentication", "localExecutionContractValidation", "selfAssertedRecordIsNotIndependentOwnerAuthentication"],
              trust["humanOwnerAuthentication"] as? String == "EXTERNAL_TO_LAUNCHER",
              trust["localExecutionContractValidation"] as? String == "REQUIRED",
              let assertion = trust["selfAssertedRecordIsNotIndependentOwnerAuthentication"] as? NSNumber,
              CFGetTypeID(assertion) == CFBooleanGetTypeID(), assertion.boolValue else { return false }
        return true
    }
    private static func validSHA256(_ value: String) -> Bool {
        value.range(of: #"^[0-9a-f]{64}$"#, options: .regularExpression) != nil
    }
    private static func artifacts(_ object: [String: Any]) throws -> [String: String] {
        let keys: Set<String> = ["app", "helper", "control", "bundleManifest", "appEntitlements", "helperEntitlements"]
        guard let value = object["acceptedArtifacts"] as? [String: String], Set(value.keys) == keys,
              value.values.allSatisfy(validSHA256) else { throw HarnessError.invalidActivationRecord }
        return value
    }
    private static func tools(_ object: [String: Any]) throws -> [Stage2SystemToolActivationIdentity] {
        guard let values = object["systemToolIdentities"] as? [[String: String]], values.count == Stage2SystemToolBaseline.ordered.count,
              values.allSatisfy({ Set($0.keys) == ["path", "sha256"] && validSHA256($0["sha256"] ?? "") }) else {
            throw HarnessError.invalidActivationRecord
        }
        let observed = values.map { Stage2SystemToolActivationIdentity(path: $0["path"] ?? "", sha256: $0["sha256"] ?? "") }
        let frozen = Stage2SystemToolBaseline.ordered.map { Stage2SystemToolActivationIdentity(path: $0.path, sha256: $0.sha256) }
        guard observed == frozen else { throw HarnessError.invalidActivationRecord }
        return observed
    }
    private static func deadlines(_ object: [String: Any]) throws -> [String: UInt64] {
        guard let values = object["deadlines"] as? [String: NSNumber],
              values.values.allSatisfy({ number in
                  guard CFGetTypeID(number) != CFBooleanGetTypeID(), let exact = UInt64(number.stringValue) else { return false }
                  return number.stringValue == String(exact)
              }) else {
            throw HarnessError.invalidActivationRecord
        }
        return try values.mapValues { number in
            guard let exact = UInt64(number.stringValue) else { throw HarnessError.invalidActivationRecord }
            return exact
        }
    }
}
