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
}

public enum AuthorityCrypto {
    public static let algorithm = "ECDSA_P256_SHA256"
    public static let publicKeyEncoding = "X963"
    public static let signatureEncoding = "X962_DER"
    public static let maximumMessageBytes = 65_536
    public static let maximumSignatureBytes = 72
    public static let maximumPublicKeyBytes = 65
    private static let fingerprintDomain = Data("VIP-SOURCE-AUTHORITY-KEY/v1\0".utf8)
    private static let grantSigningDomain = Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8)

    public struct SigningDisplay: Equatable {
        public let grantID: String
        public let purpose: String
        public let exactPayloadText: String
        public let terminalDisplayPayloadText: String
    }

    private static let unsafeTerminalScalarValues: Set<UInt32> = [
        0x061C, 0x200E, 0x200F, 0x2028, 0x2029,
    ]
    private static let unsafeTerminalScalarRanges: [ClosedRange<UInt32>] = [
        0x0000...0x001F,
        0x007F...0x009F,
        0x202A...0x202E,
        0x2066...0x2069,
    ]

    public static func isUnsafeTerminalScalar(_ scalar: Unicode.Scalar) -> Bool {
        let value = scalar.value
        return unsafeTerminalScalarValues.contains(value)
            || unsafeTerminalScalarRanges.contains(where: { $0.contains(value) })
    }

    public static func sanitizeTerminalText(_ text: String) -> String {
        var result = ""
        result.reserveCapacity(text.count)
        for scalar in text.unicodeScalars {
            if isUnsafeTerminalScalar(scalar) {
                let hex = String(scalar.value, radix: 16, uppercase: true)
                let padded = hex.count < 4 ? String(repeating: "0", count: 4 - hex.count) + hex : hex
                result.append("\\u\(padded)")
            } else {
                result.unicodeScalars.append(scalar)
            }
        }
        return result
    }

    public static func signingDisplay(message: Data) throws -> SigningDisplay {
        guard message.count <= maximumMessageBytes, message.starts(with: grantSigningDomain) else {
            throw AuthorityRefusal.invalidInput
        }
        let payloadBytes = Data(message.dropFirst(grantSigningDomain.count))
        guard let payload = try JSONSerialization.jsonObject(with: payloadBytes) as? [String: Any],
              let grantID = payload["grant_id"] as? String,
              let purpose = payload["purpose"] as? String,
              payload["scope"] != nil,
              let payloadText = String(data: payloadBytes, encoding: .utf8),
              try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys, .withoutEscapingSlashes]) == payloadBytes else {
            throw AuthorityRefusal.invalidInput
        }
        return SigningDisplay(
            grantID: grantID,
            purpose: purpose,
            exactPayloadText: payloadText,
            terminalDisplayPayloadText: sanitizeTerminalText(payloadText)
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
