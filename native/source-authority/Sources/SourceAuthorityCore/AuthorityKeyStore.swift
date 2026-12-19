import CryptoKit
import Darwin
import Foundation
import LocalAuthentication
import Security

public struct EnrolledPublicKey: Equatable {
    public let keyReference: String
    public let publicKey: Data
    public let fingerprint: String
}

protocol AuthorityAuthenticationContext: AnyObject {
    func invalidate()
}

protocol AuthorityWrappedSigningKey {
    var dataRepresentation: Data { get }
    var publicKeyX963: Data { get }
    func signature(for message: Data) throws -> Data
}

protocol AuthorityKeyStorePlatform {
    func secureEnclaveAvailable() -> Bool
    func makeAuthenticationContext(reason: String) -> any AuthorityAuthenticationContext
    func loadOwnerKeyPin() throws -> OwnerKeyPin
    func loadRepresentation(keyReference: String, context: any AuthorityAuthenticationContext) throws -> Data
    func createSecureEnclaveKey(context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey
    func reconstructSecureEnclaveKey(representation: Data, context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey
    func requireTerminal() throws
    func confirm(_ prompt: String, expected: String) throws
    func storeRepresentation(keyReference: String, representation: Data) throws
}

struct AuthorityKeyStoreOperations {
    static let supportedSigningPurposes: Set<String> = [
        "DISCOVER", "PROCESS", "CACHE_READ", "PROJECTION_READ",
        "ORDINARY_V2_SOURCE_RIGHTS", "ORDINARY_V2_BUILD",
        "ORDINARY_V2_OUTPUT_ATTESTATION", "LOCAL_V2_SERVING",
    ]
    static let maximumRepresentationBytes = 4_096
    static let authenticationReuseDuration: TimeInterval = 0

    let platform: any AuthorityKeyStorePlatform

    func publicKey(keyReference: String) throws -> Data {
        guard validKeyReference(keyReference) else { throw AuthorityRefusal.invalidInput }
        let pin = try ownerKeyPin()
        guard pin.keyReference == keyReference else { throw AuthorityRefusal.ownerKeyPinInvalid }
        let context = platform.makeAuthenticationContext(reason: "Read the public portion of a VIP source-authority key")
        defer { context.invalidate() }
        let representation = try platform.loadRepresentation(keyReference: keyReference, context: context)
        let key = try reconstruct(representation, context: context)
        let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: key.publicKeyX963)
        guard fingerprint == pin.fingerprintSHA256 else { throw AuthorityRefusal.ownerKeyPinInvalid }
        return key.publicKeyX963
    }

    static func confirmationPrompt(
        display: AuthorityCrypto.SigningDisplay,
        digest: String,
        scopeSummary: String
    ) -> String {
        """
        Sign \(display.domain.rawValue) [\(display.operation)] authority \(display.grantID); message SHA-256 \(digest).
        Caller summary (untrusted): \(scopeSummary)
        Exact signed canonical payload follows:
        \(display.exactPayloadText)
        Type SIGN \(digest) to continue:
        """
    }

    func sign(message: Data, keyReference: String, purpose: String, grantID: String, scopeSummary: String) throws -> Data {
        guard !message.isEmpty,
              message.count <= AuthorityCrypto.maximumMessageBytes,
              validKeyReference(keyReference),
              validDisplayText(grantID, limit: 128),
              validDisplayText(scopeSummary, limit: 512) else {
            throw AuthorityRefusal.invalidInput
        }
        let display = try AuthorityCrypto.signingDisplay(message: message)
        guard display.grantID == grantID, display.purpose == purpose else {
            throw AuthorityRefusal.invalidInput
        }

        let pin = try ownerKeyPin()
        guard pin.matches(keyReference: keyReference, payloadIssuerFingerprint: display.issuerFingerprint) else {
            throw AuthorityRefusal.ownerKeyPinInvalid
        }

        let digest = SHA256.hash(data: message).map { String(format: "%02x", $0) }.joined()
        let prompt = Self.confirmationPrompt(display: display, digest: digest, scopeSummary: scopeSummary)
        try platform.confirm(prompt, expected: "SIGN \(digest)")

        let context = platform.makeAuthenticationContext(reason: "Sign \(display.domain.rawValue) \(display.operation) \(grantID)")
        defer { context.invalidate() }
        let representation = try platform.loadRepresentation(keyReference: keyReference, context: context)
        let key = try reconstruct(representation, context: context)
        let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: key.publicKeyX963)
        guard fingerprint == pin.fingerprintSHA256, fingerprint == display.issuerFingerprint else {
            throw AuthorityRefusal.ownerKeyPinInvalid
        }
        let signature: Data
        do {
            signature = try key.signature(for: message)
        } catch {
            throw Self.signingRefusal(error)
        }
        guard AuthorityCrypto.isCanonicalDERP256Signature(signature) else { throw AuthorityRefusal.invalidSignatureEncoding }
        return signature
    }

    func enroll() throws -> EnrolledPublicKey {
        guard platform.secureEnclaveAvailable() else { throw AuthorityRefusal.secureEnclaveUnavailable }
        try platform.requireTerminal()
        let context = platform.makeAuthenticationContext(reason: "Create a VIP source-authority Secure Enclave key")
        defer { context.invalidate() }
        let key: any AuthorityWrappedSigningKey
        do {
            key = try platform.createSecureEnclaveKey(context: context)
        } catch {
            throw Self.signingRefusal(error)
        }
        let keyReference = "vip.source-authority.owner.\(UUID().uuidString.lowercased())"
        let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: key.publicKeyX963)
        guard !key.dataRepresentation.isEmpty, key.dataRepresentation.count <= Self.maximumRepresentationBytes else {
            throw AuthorityRefusal.nativeCryptoFailure
        }
        try platform.confirm(
            "Enroll Secure Enclave Owner key?\nKey reference: \(keyReference)\nFingerprint: \(fingerprint)\nType ENROLL \(fingerprint) to continue:",
            expected: "ENROLL \(fingerprint)"
        )
        try platform.storeRepresentation(keyReference: keyReference, representation: key.dataRepresentation)
        return EnrolledPublicKey(keyReference: keyReference, publicKey: key.publicKeyX963, fingerprint: fingerprint)
    }

    private func ownerKeyPin() throws -> OwnerKeyPin {
        do {
            return try platform.loadOwnerKeyPin()
        } catch {
            throw AuthorityRefusal.ownerKeyPinInvalid
        }
    }

    private func reconstruct(_ representation: Data, context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey {
        guard !representation.isEmpty, representation.count <= Self.maximumRepresentationBytes else {
            throw AuthorityRefusal.keychainFailure
        }
        do {
            let key = try platform.reconstructSecureEnclaveKey(representation: representation, context: context)
            guard key.dataRepresentation == representation else { throw AuthorityRefusal.keychainFailure }
            return key
        } catch let refusal as AuthorityRefusal {
            throw refusal
        } catch {
            throw Self.signingRefusal(error)
        }
    }

    static func signingRefusal(_ error: Error) -> AuthorityRefusal {
        let value = error as NSError
        if value.domain == LAError.errorDomain {
            switch value.code {
            case LAError.userCancel.rawValue, LAError.appCancel.rawValue, LAError.systemCancel.rawValue, LAError.authenticationFailed.rawValue:
                return .cancelled
            case LAError.notInteractive.rawValue:
                return .interactionRequired
            default:
                break
            }
        }
        if value.domain == NSOSStatusErrorDomain {
            switch OSStatus(value.code) {
            case errSecUserCanceled, errSecAuthFailed: return .cancelled
            case errSecInteractionNotAllowed: return .interactionRequired
            default: break
            }
        }
        if let underlying = value.userInfo[NSUnderlyingErrorKey] as? Error,
           (underlying as NSError) != value {
            return signingRefusal(underlying)
        }
        return .nativeCryptoFailure
    }

    private func validKeyReference(_ value: String) -> Bool {
        let prefix = "vip.source-authority.owner."
        guard value.hasPrefix(prefix), value.utf8.count <= 128 else { return false }
        let suffix = String(value.dropFirst(prefix.count))
        guard let uuid = UUID(uuidString: suffix) else { return false }
        return uuid.uuidString.lowercased() == suffix
    }

    private func validDisplayText(_ value: String, limit: Int) -> Bool {
        !value.isEmpty && value.utf8.count <= limit && !value.unicodeScalars.contains(where: { CharacterSet.controlCharacters.contains($0) })
    }
}

public enum AuthorityKeyStore {
    public static func supportsSigningPurpose(_ purpose: String) -> Bool {
        AuthorityKeyStoreOperations.supportedSigningPurposes.contains(purpose)
    }

    public static func secureEnclaveHostCandidate() -> Bool {
        #if arch(arm64)
        return CryptoKit.SecureEnclave.isAvailable
        #else
        return false
        #endif
    }

    public static func userPresenceCapability() -> Bool {
        let context = LAContext()
        var error: NSError?
        return context.canEvaluatePolicy(.deviceOwnerAuthentication, error: &error)
    }

    public static func publicKey(keyReference: String) throws -> Data {
        try AuthorityKeyStoreOperations(platform: MacOSAuthorityKeyStorePlatform()).publicKey(keyReference: keyReference)
    }

    public static func sign(message: Data, keyReference: String, purpose: String, grantID: String, scopeSummary: String) throws -> Data {
        try AuthorityKeyStoreOperations(platform: MacOSAuthorityKeyStorePlatform()).sign(
            message: message, keyReference: keyReference, purpose: purpose, grantID: grantID, scopeSummary: scopeSummary
        )
    }

    public static func enroll() throws -> EnrolledPublicKey {
        try AuthorityKeyStoreOperations(platform: MacOSAuthorityKeyStorePlatform()).enroll()
    }

    static func validateSecureEnclaveSigningKey(_ key: SecKey) throws {
        guard let attributes = SecKeyCopyAttributes(key) as? [CFString: Any],
              attributes[kSecAttrKeyType] as? String == (kSecAttrKeyTypeECSECPrimeRandom as String),
              (attributes[kSecAttrKeySizeInBits] as? Int) == 256,
              attributes[kSecAttrTokenID] as? String == (kSecAttrTokenIDSecureEnclave as String),
              (attributes[kSecAttrCanSign] as? Bool) == true else {
            throw AuthorityRefusal.secureEnclaveUnavailable
        }
    }

    static func confirmOnTerminal(_ prompt: String, expected: String, ttyPath: String = "/dev/tty") throws {
        guard let tty = fopen(ttyPath, "r+") else { throw AuthorityRefusal.interactionRequired }
        defer { fclose(tty) }
        fputs(prompt + " ", tty)
        fflush(tty)
        var buffer = [CChar](repeating: 0, count: 256)
        guard fgets(&buffer, Int32(buffer.count), tty) != nil else { throw AuthorityRefusal.cancelled }
        let end = buffer.firstIndex(of: 0) ?? buffer.endIndex
        let answer = String(decoding: buffer[..<end].map { UInt8(bitPattern: $0) }, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
        guard answer == expected else { throw AuthorityRefusal.cancelled }
    }
}

final class LocalAuthorityAuthenticationContext: AuthorityAuthenticationContext {
    let context: LAContext

    init(reason: String) {
        context = LAContext()
        context.localizedReason = reason
        context.touchIDAuthenticationAllowableReuseDuration = AuthorityKeyStoreOperations.authenticationReuseDuration
    }

    func invalidate() { context.invalidate() }
}

private struct CryptoKitSecureEnclaveSigningKey: AuthorityWrappedSigningKey {
    let key: CryptoKit.SecureEnclave.P256.Signing.PrivateKey
    var dataRepresentation: Data { key.dataRepresentation }
    var publicKeyX963: Data { key.publicKey.x963Representation }
    func signature(for message: Data) throws -> Data { try key.signature(for: message).derRepresentation }
}

private struct MacOSAuthorityKeyStorePlatform: AuthorityKeyStorePlatform {
    func secureEnclaveAvailable() -> Bool { CryptoKit.SecureEnclave.isAvailable }

    func makeAuthenticationContext(reason: String) -> any AuthorityAuthenticationContext {
        LocalAuthorityAuthenticationContext(reason: reason)
    }

    func loadOwnerKeyPin() throws -> OwnerKeyPin {
        do { return try OwnerKeyPin.load() }
        catch { throw AuthorityRefusal.ownerKeyPinInvalid }
    }

    func loadRepresentation(keyReference: String, context: any AuthorityAuthenticationContext) throws -> Data {
        try WrappedKeyPersistence.retrieve(keyReference: keyReference, context: context)
    }

    func createSecureEnclaveKey(context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey {
        guard let context = context as? LocalAuthorityAuthenticationContext else { throw AuthorityRefusal.nativeCryptoFailure }
        var error: Unmanaged<CFError>?
        guard let access = SecAccessControlCreateWithFlags(
            nil,
            WrappedKeyPersistence.accessibility,
            WrappedKeyPersistence.accessControlFlags,
            &error
        ) else {
            throw error?.takeRetainedValue() ?? AuthorityRefusal.nativeCryptoFailure as CFError
        }
        let key = try CryptoKit.SecureEnclave.P256.Signing.PrivateKey(
            compactRepresentable: WrappedKeyPersistence.compactRepresentable,
            accessControl: access,
            authenticationContext: context.context
        )
        return CryptoKitSecureEnclaveSigningKey(key: key)
    }

    func reconstructSecureEnclaveKey(representation: Data, context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey {
        guard let context = context as? LocalAuthorityAuthenticationContext else { throw AuthorityRefusal.nativeCryptoFailure }
        let key = try CryptoKit.SecureEnclave.P256.Signing.PrivateKey(
            dataRepresentation: representation,
            authenticationContext: context.context
        )
        return CryptoKitSecureEnclaveSigningKey(key: key)
    }

    func requireTerminal() throws {
        guard let tty = fopen("/dev/tty", "r") else { throw AuthorityRefusal.interactionRequired }
        fclose(tty)
    }

    func confirm(_ prompt: String, expected: String) throws {
        try AuthorityKeyStore.confirmOnTerminal(prompt, expected: expected)
    }

    func storeRepresentation(keyReference: String, representation: Data) throws {
        try WrappedKeyPersistence.insert(keyReference: keyReference, representation: representation)
    }
}
