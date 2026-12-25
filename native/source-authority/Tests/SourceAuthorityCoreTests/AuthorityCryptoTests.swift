import CryptoKit
import Foundation
import Security
import Testing
@testable import SourceAuthorityCore

@Test func refusalWireCodesRemainExplicit() {
    #expect(AuthorityRefusal.invalidInput.rawValue == "INVALID_INPUT")
    #expect(AuthorityRefusal.nativeCryptoFailure.rawValue == "NATIVE_FAILURE")
    #expect(AuthorityRefusal.secureEnclaveUnavailable.rawValue == "UNSUPPORTED_SECURE_ENCLAVE")
    #expect(AuthorityRefusal.cancelled.rawValue == "CANCELLED")
    #expect(AuthorityRefusal.keychainFailure.rawValue == "KEYCHAIN_FAILURE")
}

@Test func ephemeralSoftwareFixtureSignsAndVerifiesExactMessage() throws {
    let attributes: [CFString: Any] = [
        kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
        kSecAttrKeySizeInBits: 256,
        kSecAttrKeyClass: kSecAttrKeyClassPrivate,
        kSecAttrIsPermanent: false,
    ]
    var error: Unmanaged<CFError>?
    let privateKey = try #require(SecKeyCreateRandomKey(attributes as CFDictionary, &error))
    let keyAttributes = SecKeyCopyAttributes(privateKey) as? [CFString: Any]
    #expect((keyAttributes?[kSecAttrIsPermanent] as? Bool) == false)

    let publicKey = try AuthorityCrypto.externalPublicKey(of: privateKey)
    #expect(publicKey.count == 65)
    #expect(publicKey.first == 0x04)
    let signingBytes = Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0canonical-python-bytes".utf8)
    let algorithm = SecKeyAlgorithm.ecdsaSignatureMessageX962SHA256
    #expect(SecKeyIsAlgorithmSupported(privateKey, .sign, algorithm))
    let signature = try #require(SecKeyCreateSignature(privateKey, algorithm, signingBytes as CFData, &error) as Data?)
    #expect(AuthorityCrypto.isCanonicalDERP256Signature(signature))
    #expect(signature.first == 0x30)
    #expect(try AuthorityCrypto.verify(publicKeyBytes: publicKey, message: signingBytes, signature: signature))
    #expect(try !AuthorityCrypto.verify(publicKeyBytes: publicKey, message: signingBytes + Data([0x00]), signature: signature))

    var changedSignature = signature
    changedSignature[changedSignature.count - 1] ^= 0x01
    #expect(try !AuthorityCrypto.verify(publicKeyBytes: publicKey, message: signingBytes, signature: changedSignature))
    #expect(try AuthorityCrypto.fingerprint(publicKeyBytes: publicKey) == SHA256.hash(data: Data("VIP-SOURCE-AUTHORITY-KEY/v1\0".utf8) + publicKey).map { String(format: "%02x", $0) }.joined())
}

@Test func package1CanonicalPayloadVectorVerifiesAndFingerprintMatches() throws {
    let payload = #"{"artifact_types":["source_manifest","discovery_authorization"],"boundary":"LOCAL_ONLY","expires_at":"2026-11-16T13:00:00Z","grant_id":"grant-vector-1","issued_at":"2026-11-16T12:00:00Z","issuer_fingerprint":"64aa35ec7861e7c2f9cc6f491a03e26b70e7a89915fb54ff3ef89736286f5c97","issuer_ref":"test-only-p256-fixture","operations":["DISCOVER","HASH","PROBE"],"purpose":"DISCOVER","retention_scope":"SOURCE_REFERENCE","schema_version":"vip_fvs.source_authority.grant.v1","scope":{"members":[{"custody_ref":"custody-1","occurrence_id":"occ-1","relative_locator":"folder/clip.mp4","root":"/synthetic/root"}],"proposal_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},"signature_domain":"vip-source-authority/grant/v1"}"#
    let message = Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8) + Data(payload.utf8)
    let publicKey = try #require(Data(base64Encoded: "BJVFOHEpJfIUmym9Xjyig+qHpaMhKhRz7SmX8yzSsyIHpKAn24bUioUD3hNbuwQWmTdT9L57BsZ9HoCQMaobf+4="))
    let signature = try #require(Data(base64Encoded: "MEUCIQCaWfoQPjBhHPsaiGi6gxJ5Csp+/s/Foeb4vmv8xGZrFQIgJ2GNpcvA+cE9YSrFgjgekJ5gtxsVXNMoVYYKdLhCqA0="))
    #expect(try AuthorityCrypto.verify(publicKeyBytes: publicKey, message: message, signature: signature))
    #expect(try AuthorityCrypto.fingerprint(publicKeyBytes: publicKey) == "64aa35ec7861e7c2f9cc6f491a03e26b70e7a89915fb54ff3ef89736286f5c97")
    let display = try AuthorityCrypto.signingDisplay(message: message)
    #expect(display.grantID == "grant-vector-1")
    #expect(display.purpose == "DISCOVER")
    #expect(display.exactPayloadText == payload)
}

@Test func signingDisplayRejectsDuplicateOrMismatchedPayloadFields() throws {
    let prefix = Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8)
    let duplicate = prefix + Data(#"{"grant_id":"g","grant_id":"other","purpose":"DISCOVER","scope":{}}"#.utf8)
    #expect(throws: AuthorityRefusal.invalidInput) { try AuthorityCrypto.signingDisplay(message: duplicate) }
    let noScope = prefix + Data(#"{"grant_id":"g","purpose":"DISCOVER"}"#.utf8)
    #expect(throws: AuthorityRefusal.invalidInput) { try AuthorityCrypto.signingDisplay(message: noScope) }
}

@Test func rawRSFormIsRejectedInsteadOfTreatedAsDER() throws {
    let rawRS = Data(repeating: 0x01, count: 64)
    #expect(throws: AuthorityRefusal.invalidSignatureEncoding) {
        try AuthorityCrypto.verify(publicKeyBytes: Data([0x04]) + Data(repeating: 0x01, count: 64), message: Data([0x01]), signature: rawRS)
    }
}

@Test func publicKeyAndMessageBoundsAreEnforced() throws {
    #expect(throws: AuthorityRefusal.invalidInput) {
        try AuthorityCrypto.verify(publicKeyBytes: Data(repeating: 0, count: 64), message: Data([1]), signature: Data([0x30, 0x06, 0x02, 0x01, 0x01, 0x02, 0x01, 0x01]))
    }
    #expect(throws: AuthorityRefusal.invalidInput) {
        try AuthorityCrypto.verify(publicKeyBytes: Data([0x04]) + Data(repeating: 1, count: 64), message: Data(repeating: 1, count: AuthorityCrypto.maximumMessageBytes + 1), signature: Data([0x30, 0x06, 0x02, 0x01, 0x01, 0x02, 0x01, 0x01]))
    }
}

@Test func signingDisplayEscapesC1AndBiDiControlsWithoutAlteringCanonicalVerification() throws {
    let payload = "{\"grant_id\":\"grant-tty-1\",\"purpose\":\"DISCOVER\",\"scope\":{\"note\":\"del\u{007F}csi\u{009B}rlo\u{202E}lri\u{2066}alm\u{061C}lrm\u{200E}rlm\u{200F}\"}}"
    let message = Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8) + Data(payload.utf8)
    let display = try AuthorityCrypto.signingDisplay(message: message)
    #expect(display.grantID == "grant-tty-1")
    #expect(display.purpose == "DISCOVER")
    #expect(!display.exactPayloadText.unicodeScalars.contains(where: { AuthorityCrypto.isUnsafeTerminalScalar($0) }))
    #expect(display.exactPayloadText.contains("\\u007F"))
    #expect(display.exactPayloadText.contains("\\u009B"))
    #expect(display.exactPayloadText.contains("\\u202E"))
    #expect(display.exactPayloadText.contains("\\u2066"))
    #expect(display.exactPayloadText.contains("\\u061C"))
    #expect(display.exactPayloadText.contains("\\u200E"))
    #expect(display.exactPayloadText.contains("\\u200F"))

    let attributes: [CFString: Any] = [
        kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
        kSecAttrKeySizeInBits: 256,
        kSecAttrKeyClass: kSecAttrKeyClassPrivate,
        kSecAttrIsPermanent: false,
    ]
    var error: Unmanaged<CFError>?
    let privateKey = try #require(SecKeyCreateRandomKey(attributes as CFDictionary, &error))
    let publicKey = try AuthorityCrypto.externalPublicKey(of: privateKey)
    let algorithm = SecKeyAlgorithm.ecdsaSignatureMessageX962SHA256
    let signature = try #require(SecKeyCreateSignature(privateKey, algorithm, message as CFData, &error) as Data?)
    #expect(try AuthorityCrypto.verify(publicKeyBytes: publicKey, message: message, signature: signature))
    #expect(try !AuthorityCrypto.verify(publicKeyBytes: publicKey, message: Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8) + Data(display.exactPayloadText.utf8), signature: signature))
}

@Test func validDisplayTextRejectsDelC1AndBiDiControls() {
    #expect(AuthorityKeyStore.validDisplayText("grant-123 safe summary", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{007F}del", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{009B}csi", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{202E}rlo", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{2066}lri", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{061C}alm", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{200E}lrm", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{200F}rlm", limit: 128))
    #expect(!AuthorityKeyStore.validDisplayText("bad\u{001B}esc", limit: 128))
}
