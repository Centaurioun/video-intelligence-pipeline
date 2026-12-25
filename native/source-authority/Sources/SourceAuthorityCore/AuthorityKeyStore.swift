import CryptoKit
import Darwin
import Foundation
import LocalAuthentication
import Security

private nonisolated(unsafe) var sigtermReceived: sig_atomic_t = 0

public struct EnrolledPublicKey: Equatable {
    public let keyReference: String
    public let publicKey: Data
    public let fingerprint: String
}

public enum AuthorityKeyStore {
    private static let tagPrefix = "vip.source-authority.owner.".data(using: .utf8)!

    public static func secureEnclaveHostCandidate() -> Bool {
        #if arch(arm64)
        return true
        #else
        let context = LAContext()
        var error: NSError?
        return context.canEvaluatePolicy(.deviceOwnerAuthenticationWithBiometrics, error: &error)
        #endif
    }

    public static func userPresenceCapability() -> Bool {
        let context = LAContext()
        var error: NSError?
        return context.canEvaluatePolicy(.deviceOwnerAuthentication, error: &error)
    }

    public static func publicKey(keyReference: String) throws -> Data {
        let key = try privateKey(keyReference: keyReference, reason: "Read the public portion of a VIP source-authority key")
        return try AuthorityCrypto.externalPublicKey(of: key)
    }

    public static func sign(message: Data, keyReference: String, purpose: String, grantID: String, scopeSummary: String) throws -> Data {
        guard !message.isEmpty, message.count <= AuthorityCrypto.maximumMessageBytes,
              ["DISCOVER", "PROCESS", "CACHE_READ", "PROJECTION_READ"].contains(purpose),
              validDisplayText(grantID, limit: 128), validDisplayText(scopeSummary, limit: 512) else {
            throw AuthorityRefusal.invalidInput
        }
        let display = try AuthorityCrypto.signingDisplay(message: message)
        guard display.grantID == grantID, display.purpose == purpose else { throw AuthorityRefusal.invalidInput }
        let digest = SHA256.hash(data: message).map { String(format: "%02x", $0) }.joined()
        let safePayloadText = AuthorityCrypto.sanitizeTerminalText(display.exactPayloadText)
        try confirmOnTerminal(
            "Sign \(purpose) grant \(grantID); payload SHA-256 \(digest). Caller summary (untrusted): \(scopeSummary). Exact signed Package 1 payload follows:\n\(safePayloadText)\nType SIGN \(digest) to continue:",
            expected: "SIGN \(digest)"
        )
        let key = try privateKey(keyReference: keyReference, reason: "Sign VIP source-authority grant \(grantID) (\(purpose))")
        let algorithm = SecKeyAlgorithm.ecdsaSignatureMessageX962SHA256
        guard SecKeyIsAlgorithmSupported(key, .sign, algorithm) else { throw AuthorityRefusal.invalidPublicKey }
        var error: Unmanaged<CFError>?
        guard let signature = SecKeyCreateSignature(key, algorithm, message as CFData, &error) as Data? else {
            if isAuthenticationCancellation(error) { throw AuthorityRefusal.cancelled }
            throw AuthorityRefusal.nativeCryptoFailure
        }
        guard AuthorityCrypto.isCanonicalDERP256Signature(signature) else { throw AuthorityRefusal.invalidSignatureEncoding }
        return signature
    }

    public static func enroll() throws -> EnrolledPublicKey {
        guard secureEnclaveHostCandidate() else { throw AuthorityRefusal.secureEnclaveUnavailable }
        try confirmOnTerminal(
            "Create and enroll a new permanent Secure Enclave Owner key in Keychain?\nType CREATE OWNER KEY to continue:",
            expected: "CREATE OWNER KEY"
        )
        let keyReference = "vip.source-authority.owner.\(UUID().uuidString.lowercased())"
        let attributes = try enrollmentKeyAttributes(keyReference: keyReference)
        return try withEnrollmentSigtermGuard {
            var error: Unmanaged<CFError>?
            guard let privateKey = SecKeyCreateRandomKey(attributes as CFDictionary, &error) else {
                throw AuthorityRefusal.secureEnclaveUnavailable
            }
            return try finalizeEnrollment(privateKey: privateKey, keyReference: keyReference)
        }
    }

    private static func enrollmentKeyAttributes(keyReference: String) throws -> [CFString: Any] {
        guard let access = SecAccessControlCreateWithFlags(
            nil,
            kSecAttrAccessibleWhenUnlockedThisDeviceOnly,
            [.privateKeyUsage, .userPresence],
            nil
        ) else { throw AuthorityRefusal.keychainFailure }
        return [
            kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrKeySizeInBits: 256,
            kSecAttrTokenID: kSecAttrTokenIDSecureEnclave,
            kSecPrivateKeyAttrs: [
                kSecAttrIsPermanent: true,
                kSecAttrApplicationTag: Data(keyReference.utf8),
                kSecAttrAccessControl: access,
            ],
        ]
    }

    private static func withEnrollmentSigtermGuard<T>(_ body: () throws -> T) rethrows -> T {
        sigtermReceived = 0
        var action = sigaction()
        action.__sigaction_u.__sa_handler = { _ in
            sigtermReceived = 1
        }
        action.sa_mask = 0
        action.sa_flags = 0
        var previousAction = sigaction()
        let sigtermInstalled = sigaction(SIGTERM, &action, &previousAction) == 0
        defer {
            if sigtermInstalled {
                _ = sigaction(SIGTERM, &previousAction, nil)
            }
            sigtermReceived = 0
        }
        return try body()
    }

    private static func finalizeEnrollment(privateKey: SecKey, keyReference: String) throws -> EnrolledPublicKey {
        do {
            if sigtermReceived != 0 { throw AuthorityRefusal.cancelled }
            let publicKey = try AuthorityCrypto.externalPublicKey(of: privateKey)
            let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: publicKey)
            try confirmOnTerminal("Enroll Secure Enclave Owner key with fingerprint \(fingerprint)?\nType ENROLL \(fingerprint) to continue:", expected: "ENROLL \(fingerprint)")
            return EnrolledPublicKey(keyReference: keyReference, publicKey: publicKey, fingerprint: fingerprint)
        } catch {
            guard deleteNewKey(keyReference) else { throw AuthorityRefusal.keychainFailure }
            throw error
        }
    }

    private static func privateKey(keyReference: String, reason: String) throws -> SecKey {
        guard keyReference.hasPrefix("vip.source-authority.owner."), keyReference.utf8.count <= 128 else {
            throw AuthorityRefusal.invalidInput
        }
        let context = LAContext()
        context.localizedReason = reason
        var item: CFTypeRef?
        let status = SecItemCopyMatching(privateKeyQuery(keyReference: keyReference, context: context) as CFDictionary, &item)
        guard status == errSecSuccess else { throw keychainRefusal(status) }
        guard let item, CFGetTypeID(item) == SecKeyGetTypeID() else { throw AuthorityRefusal.keychainFailure }
        let key = item as! SecKey
        try validateSecureEnclaveSigningKey(key)
        return key
    }

    private static func privateKeyQuery(keyReference: String, context: LAContext) -> [CFString: Any] {
        [
            kSecClass: kSecClassKey,
            kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrApplicationTag: Data(keyReference.utf8),
            kSecReturnRef: true,
            kSecUseAuthenticationContext: context,
        ]
    }

    private static func validateSecureEnclaveSigningKey(_ key: SecKey) throws {
        guard let attributes = SecKeyCopyAttributes(key) as? [CFString: Any],
              attributes[kSecAttrKeyType] as? String == (kSecAttrKeyTypeECSECPrimeRandom as String),
              (attributes[kSecAttrKeySizeInBits] as? Int) == 256,
              attributes[kSecAttrTokenID] as? String == (kSecAttrTokenIDSecureEnclave as String),
              (attributes[kSecAttrCanSign] as? Bool) == true else {
            throw AuthorityRefusal.secureEnclaveUnavailable
        }
    }

    private static func keychainRefusal(_ status: OSStatus) -> AuthorityRefusal {
        switch status {
        case errSecItemNotFound: .missingKey
        case errSecUserCanceled, errSecAuthFailed: .cancelled
        default: .keychainFailure
        }
    }

    private static func deleteNewKey(_ keyReference: String) -> Bool {
        let query: [CFString: Any] = [
            kSecClass: kSecClassKey,
            kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
            kSecAttrApplicationTag: Data(keyReference.utf8),
        ]
        let status = SecItemDelete(query as CFDictionary)
        return status == errSecSuccess || status == errSecItemNotFound
    }

    private static func confirmOnTerminal(_ prompt: String, expected: String) throws {
        if sigtermReceived != 0 { throw AuthorityRefusal.cancelled }
        guard let tty = fopen("/dev/tty", "r+") else { throw AuthorityRefusal.interactionRequired }
        defer { fclose(tty) }
        fputs(prompt + " ", tty)
        fflush(tty)
        var buffer = [CChar](repeating: 0, count: 256)
        guard fgets(&buffer, Int32(buffer.count), tty) != nil, sigtermReceived == 0 else {
            throw AuthorityRefusal.cancelled
        }
        let end = buffer.firstIndex(of: 0) ?? buffer.endIndex
        let answer = String(decoding: buffer[..<end].map { UInt8(bitPattern: $0) }, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
        guard answer == expected else { throw AuthorityRefusal.cancelled }
    }

    static func validDisplayText(_ value: String, limit: Int) -> Bool {
        !value.isEmpty
            && value.utf8.count <= limit
            && !value.unicodeScalars.contains(where: {
                CharacterSet.controlCharacters.contains($0) || AuthorityCrypto.isUnsafeTerminalScalar($0)
            })
    }

    private static func isAuthenticationCancellation(_ error: Unmanaged<CFError>?) -> Bool {
        guard let error else { return false }
        let value = error.takeRetainedValue() as Error as NSError
        return value.code == Int(errSecUserCanceled) || value.code == Int(errSecAuthFailed)
    }
}
