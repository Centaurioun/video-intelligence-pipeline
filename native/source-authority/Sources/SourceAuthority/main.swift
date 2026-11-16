import CoreFoundation
import Foundation
import SourceAuthorityCore

private let maximumInputBytes = 100_000
private let maximumOutputBytes = 4_096

private struct Refusal: Error {
    let code: String
}

private func readBoundedInput() throws -> Data {
    var input = Data()
    while true {
        let remaining = maximumInputBytes + 1 - input.count
        if remaining <= 0 { throw Refusal(code: "INVALID_INPUT") }
        let chunk = try FileHandle.standardInput.read(upToCount: min(4_096, remaining)) ?? Data()
        if chunk.isEmpty { break }
        input.append(chunk)
        if input.count > maximumInputBytes { throw Refusal(code: "INVALID_INPUT") }
    }
    return input
}

private func requestObject(_ data: Data) throws -> [String: Any] {
    guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
        throw Refusal(code: "INVALID_INPUT")
    }
    let canonical = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes])
    guard canonical == data else { throw Refusal(code: "INVALID_INPUT") }
    return object
}

private func string(_ object: [String: Any], _ key: String) throws -> String {
    guard let value = object[key] as? String else { throw Refusal(code: "INVALID_INPUT") }
    return value
}

private func bytes(_ object: [String: Any], _ key: String, maximum: Int) throws -> Data {
    let encoded = try string(object, key)
    guard let value = Data(base64Encoded: encoded), value.count <= maximum, value.base64EncodedString() == encoded else {
        throw Refusal(code: "INVALID_INPUT")
    }
    return value
}

private func requireFields(_ object: [String: Any], _ fields: Set<String>) throws {
    guard Set(object.keys) == fields else { throw Refusal(code: "INVALID_INPUT") }
    guard let version = object["version"] as? NSNumber, CFGetTypeID(version) != CFBooleanGetTypeID(), version.intValue == 1 else {
        throw Refusal(code: "UNSUPPORTED_VERSION")
    }
}

private func response(_ object: [String: Any], status: Int32 = 0) -> Never {
    do {
        let data = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes])
        guard data.count <= maximumOutputBytes else { exit(70) }
        FileHandle.standardOutput.write(data)
        FileHandle.standardOutput.write(Data([0x0A]))
        exit(status)
    } catch {
        exit(70)
    }
}

private func refusalCode(_ error: Error) -> String {
    if let refusal = error as? Refusal { return refusal.code }
    switch error as? AuthorityRefusal {
    case .invalidInput: return "INVALID_INPUT"
    case .invalidPublicKey: return "INVALID_PUBLIC_KEY"
    case .invalidSignatureEncoding: return "INVALID_SIGNATURE_ENCODING"
    case .nativeCryptoFailure: return "NATIVE_FAILURE"
    case .unsupportedHost: return "UNSUPPORTED_HOST"
    case .secureEnclaveUnavailable: return "UNSUPPORTED_SECURE_ENCLAVE"
    case .missingKey: return "MISSING_KEY"
    case .cancelled: return "CANCELLED"
    case .interactionRequired: return "INTERACTION_REQUIRED"
    case .keychainFailure: return "KEYCHAIN_FAILURE"
    case nil: return "NATIVE_FAILURE"
    }
}

private func run() throws -> [String: Any] {
    let object = try requestObject(readBoundedInput())
    let operation = try string(object, "operation")
    switch operation {
    case "capabilities":
        try requireFields(object, ["operation", "version"])
        return [
            "version": 1,
            "ok": true,
            "macos_supported": ProcessInfo.processInfo.operatingSystemVersion.majorVersion >= 13,
            "secure_enclave_host_candidate": AuthorityKeyStore.secureEnclaveHostCandidate(),
            "user_presence_capability": AuthorityKeyStore.userPresenceCapability(),
            "secure_enclave_signing": "NOT_OBSERVED",
        ]
    case "verify":
        try requireFields(object, ["algorithm", "message", "operation", "public_key", "public_key_encoding", "signature", "signature_encoding", "version"])
        guard try string(object, "algorithm") == AuthorityCrypto.algorithm,
              try string(object, "public_key_encoding") == AuthorityCrypto.publicKeyEncoding,
              try string(object, "signature_encoding") == AuthorityCrypto.signatureEncoding else {
            throw Refusal(code: "UNSUPPORTED_ENCODING_OR_ALGORITHM")
        }
        let valid = try AuthorityCrypto.verify(
            publicKeyBytes: bytes(object, "public_key", maximum: AuthorityCrypto.maximumPublicKeyBytes),
            message: bytes(object, "message", maximum: AuthorityCrypto.maximumMessageBytes),
            signature: bytes(object, "signature", maximum: AuthorityCrypto.maximumSignatureBytes)
        )
        return ["version": 1, "ok": true, "valid": valid]
    case "public-key":
        try requireFields(object, ["key_ref", "operation", "version"])
        let keyReference = try string(object, "key_ref")
        let publicKey = try AuthorityKeyStore.publicKey(keyReference: keyReference)
        return [
            "version": 1,
            "ok": true,
            "algorithm": AuthorityCrypto.algorithm,
            "key_ref": keyReference,
            "public_key_encoding": AuthorityCrypto.publicKeyEncoding,
            "public_key": publicKey.base64EncodedString(),
            "fingerprint": try AuthorityCrypto.fingerprint(publicKeyBytes: publicKey),
        ]
    case "sign":
        try requireFields(object, ["grant_id", "key_ref", "message", "operation", "purpose", "scope_summary", "version"])
        let signature = try AuthorityKeyStore.sign(
            message: bytes(object, "message", maximum: AuthorityCrypto.maximumMessageBytes),
            keyReference: string(object, "key_ref"),
            purpose: string(object, "purpose"),
            grantID: string(object, "grant_id"),
            scopeSummary: string(object, "scope_summary")
        )
        return ["version": 1, "ok": true, "signature_encoding": AuthorityCrypto.signatureEncoding, "signature": signature.base64EncodedString()]
    case "enroll":
        try requireFields(object, ["operation", "version"])
        let key = try AuthorityKeyStore.enroll()
        return [
            "version": 1,
            "ok": true,
            "key_ref": key.keyReference,
            "algorithm": AuthorityCrypto.algorithm,
            "public_key_encoding": AuthorityCrypto.publicKeyEncoding,
            "public_key": key.publicKey.base64EncodedString(),
            "fingerprint": key.fingerprint,
        ]
    default:
        throw Refusal(code: "UNSUPPORTED_OPERATION")
    }
}

do {
    response(try run())
} catch {
    response(["version": 1, "ok": false, "code": refusalCode(error)], status: 2)
}
