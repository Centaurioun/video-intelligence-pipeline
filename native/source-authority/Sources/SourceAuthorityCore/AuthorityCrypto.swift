import CryptoKit
import Foundation
import Security

public enum AuthorityRefusal: String, Error, Equatable {
    case invalidInput = "INVALID_INPUT"
    case invalidPublicKey = "INVALID_PUBLIC_KEY"
    case invalidSignatureEncoding = "INVALID_SIGNATURE_ENCODING"
    case nativeCryptoFailure = "NATIVE_FAILURE"
    case unsupportedHost = "UNSUPPORTED_HOST"
    case secureEnclaveUnavailable = "UNSUPPORTED_SECURE_ENCLAVE"
    case missingKey = "MISSING_KEY"
    case cancelled = "CANCELLED"
    case interactionRequired = "INTERACTION_REQUIRED"
    case keychainFailure = "KEYCHAIN_FAILURE"
    case ownerKeyPinInvalid = "OWNER_KEY_PIN_INVALID"
}

public enum SigningDomain: String, Equatable, CaseIterable, Sendable {
    case sourceAuthorityGrant = "VIP-SOURCE-AUTHORITY-GRANT/v1"
    case pilotPhaseAuthority = "VIP-FVS-PILOT-PHASE-AUTHORITY/v2"
    case pilotOperationalRelease = "VIP-FVS-PILOT-OPERATIONAL-RELEASE/v1"
    case pilotOperationalStatus = "VIP-FVS-PILOT-OPERATIONAL-STATUS/v1"
    case pilotOutputAttestation = "VIP-FVS-PILOT-OUTPUT-ATTESTATION/v1"

    public var prefixBytes: Data {
        Data((rawValue + "\0").utf8)
    }
}

private indirect enum CanonicalJSONValue: Equatable {
    case object([String: CanonicalJSONValue])
    case array([CanonicalJSONValue])
    case string(String)
    case integer(Int64)
    case number(Double)
    case bool(Bool)
    case null

    var stringValue: String? {
        guard case .string(let value) = self else { return nil }
        return value
    }

    var integerValue: Int64? {
        guard case .integer(let value) = self else { return nil }
        return value
    }
}

private struct CanonicalJSONParser {
    private static let maximumNestingDepth = 64
    private let bytes: [UInt8]
    private var index = 0

    init(_ data: Data) {
        self.bytes = Array(data)
    }

    static func parseRootObject(_ data: Data) throws -> [String: CanonicalJSONValue] {
        guard !data.isEmpty, String(data: data, encoding: .utf8) != nil else {
            throw AuthorityRefusal.invalidInput
        }
        var parser = CanonicalJSONParser(data)
        let root = try parser.parseObject(depth: 0)
        guard parser.index == parser.bytes.count else {
            throw AuthorityRefusal.invalidInput
        }
        return root
    }

    private var peek: UInt8? {
        index < bytes.count ? bytes[index] : nil
    }

    private mutating func consume(_ expected: UInt8) -> Bool {
        guard peek == expected else { return false }
        index += 1
        return true
    }

    private mutating func parseValue(depth: Int) throws -> CanonicalJSONValue {
        guard depth <= Self.maximumNestingDepth else { throw AuthorityRefusal.invalidInput }
        guard let byte = peek else { throw AuthorityRefusal.invalidInput }
        switch byte {
        case 0x7b: // '{'
            return .object(try parseObject(depth: depth))
        case 0x5b: // '['
            return .array(try parseArray(depth: depth))
        case 0x22: // '"'
            return .string(try parseCanonicalString())
        case 0x74: // 't'
            try expectLiteral([0x74, 0x72, 0x75, 0x65]) // true
            return .bool(true)
        case 0x66: // 'f'
            try expectLiteral([0x66, 0x61, 0x6c, 0x73, 0x65]) // false
            return .bool(false)
        case 0x6e: // 'n'
            try expectLiteral([0x6e, 0x75, 0x6c, 0x6c]) // null
            return .null
        case 0x2d, 0x30...0x39: // '-' or '0'..'9'
            return try parseCanonicalNumber()
        default:
            throw AuthorityRefusal.invalidInput
        }
    }

    private mutating func parseObject(depth: Int) throws -> [String: CanonicalJSONValue] {
        guard depth <= Self.maximumNestingDepth, consume(0x7b) else {
            throw AuthorityRefusal.invalidInput
        }
        if consume(0x7d) { return [:] }
        var result: [String: CanonicalJSONValue] = [:]
        var previousKey: String?
        while true {
            let key = try parseCanonicalString()
            if let prev = previousKey {
                guard Self.isStrictlyOrderedCodePoints(prev, key) else {
                    throw AuthorityRefusal.invalidInput
                }
            }
            guard result[key] == nil else {
                throw AuthorityRefusal.invalidInput
            }
            previousKey = key
            guard consume(0x3a) else { throw AuthorityRefusal.invalidInput } // ':'
            let value = try parseValue(depth: depth + 1)
            result[key] = value
            if consume(0x7d) { return result }
            guard consume(0x2c) else { throw AuthorityRefusal.invalidInput } // ','
        }
    }

    private mutating func parseArray(depth: Int) throws -> [CanonicalJSONValue] {
        guard depth <= Self.maximumNestingDepth, consume(0x5b) else {
            throw AuthorityRefusal.invalidInput
        }
        if consume(0x5d) { return [] }
        var items: [CanonicalJSONValue] = []
        while true {
            items.append(try parseValue(depth: depth + 1))
            if consume(0x5d) { return items }
            guard consume(0x2c) else { throw AuthorityRefusal.invalidInput }
        }
    }

    private mutating func parseCanonicalString() throws -> String {
        let start = index
        guard consume(0x22) else { throw AuthorityRefusal.invalidInput }
        var scalars: [UnicodeScalar] = []
        while let byte = peek {
            if byte == 0x22 { // closing '"'
                index += 1
                let rawSlice = Data(bytes[start..<index])
                let decoded = String(String.UnicodeScalarView(scalars))
                guard Self.canonicalJSONStringBytes(decoded) == rawSlice else {
                    throw AuthorityRefusal.invalidInput
                }
                return decoded
            }
            if byte < 0x20 {
                throw AuthorityRefusal.invalidInput
            }
            if byte == 0x5c { // '\'
                index += 1
                guard let escaped = peek else { throw AuthorityRefusal.invalidInput }
                index += 1
                switch escaped {
                case 0x22: scalars.append("\"")
                case 0x5c: scalars.append("\\")
                case 0x62: scalars.append("\u{0008}")
                case 0x66: scalars.append("\u{000C}")
                case 0x6e: scalars.append("\n")
                case 0x72: scalars.append("\r")
                case 0x74: scalars.append("\t")
                case 0x75: // \uXXXX — only canonical for control chars < 0x20 not covered above
                    guard index + 4 <= bytes.count else { throw AuthorityRefusal.invalidInput }
                    let hexSlice = bytes[index..<(index + 4)]
                    index += 4
                    var codeUnit: UInt32 = 0
                    for h in hexSlice {
                        let digit: UInt32
                        switch h {
                        case 0x30...0x39: digit = UInt32(h - 0x30)
                        case 0x61...0x66: digit = UInt32(h - 0x61 + 10)
                        default: throw AuthorityRefusal.invalidInput
                        }
                        codeUnit = (codeUnit << 4) | digit
                    }
                    guard codeUnit < 0x20,
                          codeUnit != 0x08, codeUnit != 0x0C, codeUnit != 0x0A, codeUnit != 0x0D, codeUnit != 0x09,
                          let scalar = UnicodeScalar(codeUnit) else {
                        throw AuthorityRefusal.invalidInput
                    }
                    scalars.append(scalar)
                default:
                    // Reject non-canonical escapes such as \/ or unknown escapes
                    throw AuthorityRefusal.invalidInput
                }
            } else if byte < 0x80 {
                scalars.append(UnicodeScalar(byte))
                index += 1
            } else {
                // Multi-byte UTF-8 sequence
                let seqStart = index
                let seqLen: Int
                if byte & 0xE0 == 0xC0 { seqLen = 2 }
                else if byte & 0xF0 == 0xE0 { seqLen = 3 }
                else if byte & 0xF8 == 0xF0 { seqLen = 4 }
                else { throw AuthorityRefusal.invalidInput }
                guard seqStart + seqLen <= bytes.count else { throw AuthorityRefusal.invalidInput }
                guard let decoded = String(bytes: bytes[seqStart..<(seqStart + seqLen)], encoding: .utf8),
                      decoded.unicodeScalars.count == 1,
                      let scalar = decoded.unicodeScalars.first else {
                    throw AuthorityRefusal.invalidInput
                }
                scalars.append(scalar)
                index += seqLen
            }
        }
        throw AuthorityRefusal.invalidInput
    }

    private mutating func parseCanonicalNumber() throws -> CanonicalJSONValue {
        let start = index
        if peek == 0x2d { index += 1 } // '-'
        guard let firstDigit = peek else { throw AuthorityRefusal.invalidInput }
        if firstDigit == 0x30 {
            index += 1
            if let next = peek, (0x30...0x39).contains(next) {
                throw AuthorityRefusal.invalidInput // leading zero
            }
        } else if (0x31...0x39).contains(firstDigit) {
            while let d = peek, (0x30...0x39).contains(d) { index += 1 }
        } else {
            throw AuthorityRefusal.invalidInput
        }
        var isFloat = false
        if peek == 0x2e { // '.'
            isFloat = true
            index += 1
            let fracStart = index
            while let d = peek, (0x30...0x39).contains(d) { index += 1 }
            guard index > fracStart else { throw AuthorityRefusal.invalidInput }
        }
        if peek == 0x65 || peek == 0x45 { // 'e' or 'E'
            isFloat = true
            index += 1
            if peek == 0x2b || peek == 0x2d { index += 1 }
            let expStart = index
            while let d = peek, (0x30...0x39).contains(d) { index += 1 }
            guard index > expStart else { throw AuthorityRefusal.invalidInput }
        }
        let token = String(decoding: bytes[start..<index], as: UTF8.self)
        if token == "-0" { throw AuthorityRefusal.invalidInput }
        if !isFloat {
            guard let intValue = Int64(token) else { throw AuthorityRefusal.invalidInput }
            return .integer(intValue)
        }
        guard let doubleValue = Double(token), doubleValue.isFinite else {
            throw AuthorityRefusal.invalidInput
        }
        // Reject float representations of integer values (e.g. 1.0 when canonical int is 1) or non-minimal floats
        let reencoded = try JSONSerialization.data(withJSONObject: [doubleValue], options: [])
        guard reencoded.count >= 2,
              String(decoding: reencoded.dropFirst().dropLast(), as: UTF8.self) == token else {
            throw AuthorityRefusal.invalidInput
        }
        return .number(doubleValue)
    }

    private mutating func expectLiteral(_ literal: [UInt8]) throws {
        guard index + literal.count <= bytes.count else { throw AuthorityRefusal.invalidInput }
        for offset in 0..<literal.count {
            guard bytes[index + offset] == literal[offset] else { throw AuthorityRefusal.invalidInput }
        }
        index += literal.count
    }

    private static func isStrictlyOrderedCodePoints(_ lhs: String, _ rhs: String) -> Bool {
        var a = lhs.unicodeScalars.makeIterator()
        var b = rhs.unicodeScalars.makeIterator()
        while true {
            switch (a.next(), b.next()) {
            case (nil, nil): return false // duplicate key
            case (nil, .some): return true
            case (.some, nil): return false
            case (.some(let x), .some(let y)):
                if x.value != y.value { return x.value < y.value }
            }
        }
    }

    private static func canonicalJSONStringBytes(_ value: String) -> Data {
        var out = Data([0x22])
        for scalar in value.unicodeScalars {
            switch scalar.value {
            case 0x22: out.append(contentsOf: [0x5c, 0x22])
            case 0x5c: out.append(contentsOf: [0x5c, 0x5c])
            case 0x08: out.append(contentsOf: [0x5c, 0x62])
            case 0x0C: out.append(contentsOf: [0x5c, 0x66])
            case 0x0A: out.append(contentsOf: [0x5c, 0x6e])
            case 0x0D: out.append(contentsOf: [0x5c, 0x72])
            case 0x09: out.append(contentsOf: [0x5c, 0x74])
            case 0x00..<0x20:
                let hex = String(format: "\\u%04x", scalar.value)
                out.append(contentsOf: hex.utf8)
            default:
                out.append(contentsOf: String(scalar).utf8)
            }
        }
        out.append(0x22)
        return out
    }
}

public enum AuthorityCrypto {
    public static let algorithm = "ECDSA_P256_SHA256"
    public static let publicKeyEncoding = "X963"
    public static let signatureEncoding = "X962_DER"
    public static let maximumMessageBytes = 65_536
    public static let maximumSignatureBytes = 72
    public static let maximumPublicKeyBytes = 65
    private static let fingerprintDomain = Data("VIP-SOURCE-AUTHORITY-KEY/v1\0".utf8)

    private static let package1Purposes: Set<String> = [
        "DISCOVER", "PROCESS", "CACHE_READ", "PROJECTION_READ",
        "ORDINARY_V2_SOURCE_RIGHTS", "ORDINARY_V2_BUILD",
        "ORDINARY_V2_OUTPUT_ATTESTATION", "LOCAL_V2_SERVING",
    ]

    private static let pilotPhaseSchemaVersion = "vip_fvs.pilot_phase_authority.v2"
    private static let pilotPhaseBaseFields: Set<String> = [
        "schema_version", "phase", "authority_id", "issuer_ref", "issuer_fingerprint",
        "issued_at", "expires_at", "status_ref", "operation", "corpus", "sampling",
        "representation", "planned_index", "queries", "limits", "handling",
    ]
    private static let pilotPhaseRetrievalExtraFields: Set<String> = [
        "build_authority_sha256", "pilot_admission_receipt_sha256", "artifact_inventory",
        "sealed_index",
    ]
    private static let pilotBuildForbiddenKeyTokens: [String] = [
        "seal", "artifact", "admission_receipt", "post_build",
    ]

    private static let pilotOperationalReleaseSchemaVersion = "vip_fvs.pilot_operational_release.v1"
    private static let pilotOperationalReleaseFields: Set<String> = [
        "schema_version", "release_id", "issuer_ref", "issuer_fingerprint", "issued_at",
        "valid_from", "expires_at", "status_ref", "status_snapshot_sha256", "operational_scope_sha256",
        "operation", "build_authority_sha256", "source_id", "corpus_id", "authorization_refs",
        "workload_sha256", "attempt_id", "reservation_id", "evidence_namespace", "source_commit",
        "source_tree", "source_implementation_digests", "operational_validator_sha256",
        "execution_identity_sha256", "runtime_representation_identity_sha256",
        "source_window_authorization_sha256", "resource_ceilings",
    ]

    private static let pilotOperationalStatusSchemaID = "vip_fvs.operational_status.v1"
    private static let pilotOperationalStatusFields: Set<String> = [
        "schema_id", "issuer_ref", "fingerprint", "config_sha256", "release_sha256",
        "status_ref", "attempt_id", "sequence", "status", "checked_at", "issued_at", "expires_at",
    ]
    private static let pilotOperationalStatusValues: Set<String> = [
        "ACTIVE", "REVOKED", "SUSPENDED",
    ]

    private static let pilotOutputAttestationSchemaID = "vip_fvs.pilot_output_attestation.v2"
    private static let pilotOutputAttestationFields: Set<String> = [
        "schema_id", "attestation_id", "issuer_ref", "issuer_fingerprint", "issued_at", "expires_at",
        "status_ref", "release_sha256", "build_authority_sha256", "attempt_id", "workload_sha256",
        "reservation_id", "output_evidence_sha256", "build_checkpoint_sha256", "verification_result",
    ]

    public struct SigningDisplay: Equatable, Sendable {
        public let domain: SigningDomain
        public let grantID: String
        public let purpose: String
        public let operation: String
        public let issuerFingerprint: String
        public let exactPayloadText: String

        public init(
            domain: SigningDomain,
            grantID: String,
            purpose: String,
            operation: String,
            issuerFingerprint: String,
            exactPayloadText: String
        ) {
            self.domain = domain
            self.grantID = grantID
            self.purpose = purpose
            self.operation = operation
            self.issuerFingerprint = issuerFingerprint
            self.exactPayloadText = exactPayloadText
        }
    }

    private static func isLowercaseSHA256(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    public static func signingDisplay(message: Data) throws -> SigningDisplay {
        guard !message.isEmpty, message.count <= maximumMessageBytes else {
            throw AuthorityRefusal.invalidInput
        }
        guard let domain = SigningDomain.allCases.first(where: { message.starts(with: $0.prefixBytes) }) else {
            throw AuthorityRefusal.invalidInput
        }
        let payloadBytes = Data(message.dropFirst(domain.prefixBytes.count))
        guard let payloadText = String(data: payloadBytes, encoding: .utf8) else {
            throw AuthorityRefusal.invalidInput
        }
        let payload = try CanonicalJSONParser.parseRootObject(payloadBytes)

        switch domain {
        case .sourceAuthorityGrant:
            return try validateSourceAuthorityGrant(payload: payload, payloadText: payloadText)
        case .pilotPhaseAuthority:
            return try validatePilotPhaseAuthority(payload: payload, payloadText: payloadText)
        case .pilotOperationalRelease:
            return try validatePilotOperationalRelease(payload: payload, payloadText: payloadText)
        case .pilotOperationalStatus:
            return try validatePilotOperationalStatus(payload: payload, payloadText: payloadText)
        case .pilotOutputAttestation:
            return try validatePilotOutputAttestation(payload: payload, payloadText: payloadText)
        }
    }

    private static func validateSourceAuthorityGrant(
        payload: [String: CanonicalJSONValue],
        payloadText: String
    ) throws -> SigningDisplay {
        guard let grantID = payload["grant_id"]?.stringValue, !grantID.isEmpty,
              let purpose = payload["purpose"]?.stringValue, package1Purposes.contains(purpose),
              let issuerFingerprint = payload["issuer_fingerprint"]?.stringValue,
              isLowercaseSHA256(issuerFingerprint),
              let scope = payload["scope"], scope != .null else {
            throw AuthorityRefusal.invalidInput
        }
        return SigningDisplay(
            domain: .sourceAuthorityGrant,
            grantID: grantID,
            purpose: purpose,
            operation: purpose,
            issuerFingerprint: issuerFingerprint,
            exactPayloadText: payloadText
        )
    }

    private static func validatePilotPhaseAuthority(
        payload: [String: CanonicalJSONValue],
        payloadText: String
    ) throws -> SigningDisplay {
        guard payload["schema_version"]?.stringValue == pilotPhaseSchemaVersion,
              let authorityID = payload["authority_id"]?.stringValue, !authorityID.isEmpty,
              let issuerFingerprint = payload["issuer_fingerprint"]?.stringValue,
              isLowercaseSHA256(issuerFingerprint),
              let phase = payload["phase"]?.stringValue,
              let operation = payload["operation"]?.stringValue else {
            throw AuthorityRefusal.invalidInput
        }
        let keys = Set(payload.keys)
        switch phase {
        case "BUILD":
            guard operation == "PILOT_BUILD",
                  keys == pilotPhaseBaseFields,
                  !containsForbiddenBuildKey(.object(payload)) else {
                throw AuthorityRefusal.invalidInput
            }
            return SigningDisplay(
                domain: .pilotPhaseAuthority,
                grantID: authorityID,
                purpose: "PILOT_BUILD",
                operation: "PILOT_BUILD",
                issuerFingerprint: issuerFingerprint,
                exactPayloadText: payloadText
            )
        case "RETRIEVAL":
            guard operation == "PILOT_RETRIEVAL",
                  keys == pilotPhaseBaseFields.union(pilotPhaseRetrievalExtraFields) else {
                throw AuthorityRefusal.invalidInput
            }
            return SigningDisplay(
                domain: .pilotPhaseAuthority,
                grantID: authorityID,
                purpose: "PILOT_RETRIEVAL",
                operation: "PILOT_RETRIEVAL",
                issuerFingerprint: issuerFingerprint,
                exactPayloadText: payloadText
            )
        default:
            throw AuthorityRefusal.invalidInput
        }
    }

    private static func containsForbiddenBuildKey(_ value: CanonicalJSONValue) -> Bool {
        switch value {
        case .object(let dict):
            for (key, nested) in dict {
                let lowered = key.lowercased()
                if pilotBuildForbiddenKeyTokens.contains(where: { lowered.contains($0) }) {
                    return true
                }
                if containsForbiddenBuildKey(nested) { return true }
            }
            return false
        case .array(let items):
            return items.contains(where: containsForbiddenBuildKey)
        default:
            return false
        }
    }

    private static func validatePilotOperationalRelease(
        payload: [String: CanonicalJSONValue],
        payloadText: String
    ) throws -> SigningDisplay {
        guard Set(payload.keys) == pilotOperationalReleaseFields,
              payload["schema_version"]?.stringValue == pilotOperationalReleaseSchemaVersion,
              payload["operation"]?.stringValue == "BUILD",
              let releaseID = payload["release_id"]?.stringValue, !releaseID.isEmpty,
              let issuerFingerprint = payload["issuer_fingerprint"]?.stringValue,
              isLowercaseSHA256(issuerFingerprint) else {
            throw AuthorityRefusal.invalidInput
        }
        return SigningDisplay(
            domain: .pilotOperationalRelease,
            grantID: releaseID,
            purpose: "BUILD",
            operation: "BUILD",
            issuerFingerprint: issuerFingerprint,
            exactPayloadText: payloadText
        )
    }

    private static func validatePilotOperationalStatus(
        payload: [String: CanonicalJSONValue],
        payloadText: String
    ) throws -> SigningDisplay {
        guard Set(payload.keys) == pilotOperationalStatusFields,
              payload["schema_id"]?.stringValue == pilotOperationalStatusSchemaID,
              let status = payload["status"]?.stringValue, pilotOperationalStatusValues.contains(status),
              let statusRef = payload["status_ref"]?.stringValue, !statusRef.isEmpty,
              let issuerFingerprint = payload["fingerprint"]?.stringValue,
              isLowercaseSHA256(issuerFingerprint),
              let sequence = payload["sequence"]?.integerValue, sequence > 0 else {
            throw AuthorityRefusal.invalidInput
        }
        return SigningDisplay(
            domain: .pilotOperationalStatus,
            grantID: statusRef,
            purpose: "OPERATIONAL_STATUS",
            operation: "OPERATIONAL_STATUS",
            issuerFingerprint: issuerFingerprint,
            exactPayloadText: payloadText
        )
    }

    private static func validatePilotOutputAttestation(
        payload: [String: CanonicalJSONValue],
        payloadText: String
    ) throws -> SigningDisplay {
        guard Set(payload.keys) == pilotOutputAttestationFields,
              payload["schema_id"]?.stringValue == pilotOutputAttestationSchemaID,
              let attestationID = payload["attestation_id"]?.stringValue, !attestationID.isEmpty,
              let issuerFingerprint = payload["issuer_fingerprint"]?.stringValue,
              isLowercaseSHA256(issuerFingerprint) else {
            throw AuthorityRefusal.invalidInput
        }
        return SigningDisplay(
            domain: .pilotOutputAttestation,
            grantID: attestationID,
            purpose: "OUTPUT_ATTESTATION",
            operation: "OUTPUT_ATTESTATION",
            issuerFingerprint: issuerFingerprint,
            exactPayloadText: payloadText
        )
    }

    public static func verify(publicKeyBytes: Data, message: Data, signature: Data) throws -> Bool {
        guard publicKeyBytes.count == maximumPublicKeyBytes, publicKeyBytes.first == 0x04,
              !message.isEmpty, message.count <= maximumMessageBytes,
              (8...maximumSignatureBytes).contains(signature.count) else {
            throw AuthorityRefusal.invalidInput
        }
        guard isCanonicalDERP256Signature(signature) else {
            throw AuthorityRefusal.invalidSignatureEncoding
        }
        let attributes: [CFString: Any] = [
            kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrKeyClass: kSecAttrKeyClassPublic,
            kSecAttrKeySizeInBits: 256,
        ]
        var error: Unmanaged<CFError>?
        guard let key = SecKeyCreateWithData(publicKeyBytes as CFData, attributes as CFDictionary, &error) else {
            throw AuthorityRefusal.invalidPublicKey
        }
        let algorithm = SecKeyAlgorithm.ecdsaSignatureMessageX962SHA256
        guard SecKeyIsAlgorithmSupported(key, .verify, algorithm) else {
            throw AuthorityRefusal.invalidPublicKey
        }
        error = nil
        return SecKeyVerifySignature(key, algorithm, message as CFData, signature as CFData, &error)
    }

    public static func externalPublicKey(of privateKey: SecKey) throws -> Data {
        guard let publicKey = SecKeyCopyPublicKey(privateKey) else {
            throw AuthorityRefusal.nativeCryptoFailure
        }
        var error: Unmanaged<CFError>?
        guard let bytes = SecKeyCopyExternalRepresentation(publicKey, &error) as Data? else {
            throw AuthorityRefusal.nativeCryptoFailure
        }
        guard bytes.count == maximumPublicKeyBytes, bytes.first == 0x04 else {
            throw AuthorityRefusal.invalidPublicKey
        }
        return bytes
    }

    public static func fingerprint(publicKeyBytes: Data) throws -> String {
        guard publicKeyBytes.count == maximumPublicKeyBytes, publicKeyBytes.first == 0x04 else {
            throw AuthorityRefusal.invalidPublicKey
        }
        return SHA256.hash(data: fingerprintDomain + publicKeyBytes).map { String(format: "%02x", $0) }.joined()
    }

    static func isCanonicalDERP256Signature(_ data: Data) -> Bool {
        let bytes = [UInt8](data)
        guard bytes.count >= 8, bytes[0] == 0x30, Int(bytes[1]) == bytes.count - 2,
              bytes[2] == 0x02 else { return false }
        var offset = 3
        guard let rEnd = derIntegerEnd(bytes, offset: &offset), offset < bytes.count, bytes[offset] == 0x02 else { return false }
        offset += 1
        guard let sEnd = derIntegerEnd(bytes, offset: &offset), offset == bytes.count, sEnd == bytes.count else { return false }
        return rEnd < bytes.count
    }

    private static func derIntegerEnd(_ bytes: [UInt8], offset: inout Int) -> Int? {
        guard offset < bytes.count else { return nil }
        let length = Int(bytes[offset])
        offset += 1
        guard (1...33).contains(length), offset + length <= bytes.count else { return nil }
        let first = bytes[offset]
        guard first & 0x80 == 0 else { return nil }
        if first == 0 {
            guard length > 1, bytes[offset + 1] & 0x80 != 0 else { return nil }
        }
        guard bytes[offset..<offset + length].contains(where: { $0 != 0 }) else { return nil }
        offset += length
        return offset
    }
}
