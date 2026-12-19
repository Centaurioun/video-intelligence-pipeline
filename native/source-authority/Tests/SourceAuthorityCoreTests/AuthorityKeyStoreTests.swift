import CryptoKit
import Foundation
import LocalAuthentication
import Security
import Testing
@testable import SourceAuthorityCore

private final class TestAuthenticationContext: AuthorityAuthenticationContext {
    private(set) var invalidated = false
    func invalidate() { invalidated = true }
}

private final class TestSigningKey: AuthorityWrappedSigningKey {
    let dataRepresentation = Data([0x01, 0x02, 0x03])
    let publicKeyX963: Data
    let signatureBytes = Data([0x30, 0x06, 0x02, 0x01, 0x01, 0x02, 0x01, 0x01])
    private(set) var signatureCalls = 0
    var signatureError: Error?
    init(publicKeyX963: Data) { self.publicKeyX963 = publicKeyX963 }
    func signature(for message: Data) throws -> Data {
        signatureCalls += 1
        if let signatureError { throw signatureError }
        return signatureBytes
    }
}

private final class TestAuthorityPlatform: AuthorityKeyStorePlatform {
    var pin: OwnerKeyPin?
    var key = TestSigningKey(publicKeyX963: Data([0x04]) + Data(repeating: 0x07, count: 64))
    var events: [String] = []
    var confirmationSucceeds = true
    var insertSucceeds = true
    var representation = Data([0x01, 0x02, 0x03])
    var contexts: [TestAuthenticationContext] = []
    var confirmationPrompts: [String] = []
    var storedKeyReferences: [String] = []

    func secureEnclaveAvailable() -> Bool { true }
    func makeAuthenticationContext(reason: String) -> any AuthorityAuthenticationContext {
        events.append("context:\(reason)")
        let context = TestAuthenticationContext()
        contexts.append(context)
        return context
    }
    func loadOwnerKeyPin() throws -> OwnerKeyPin {
        events.append("pin")
        guard let pin else { throw AuthorityRefusal.ownerKeyPinInvalid }
        return pin
    }
    func loadRepresentation(keyReference: String, context: any AuthorityAuthenticationContext) throws -> Data {
        events.append("load:\(keyReference)")
        return representation
    }
    func createSecureEnclaveKey(context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey {
        events.append("create")
        return key
    }
    func reconstructSecureEnclaveKey(representation: Data, context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey {
        events.append("reconstruct")
        guard representation == key.dataRepresentation else { throw AuthorityRefusal.keychainFailure }
        return key
    }
    func requireTerminal() throws { events.append("terminal") }
    func confirm(_ prompt: String, expected: String) throws {
        events.append("confirm:\(expected)")
        confirmationPrompts.append(prompt)
        guard confirmationSucceeds else { throw AuthorityRefusal.cancelled }
    }
    func storeRepresentation(keyReference: String, representation: Data) throws {
        events.append("store:\(keyReference)")
        storedKeyReferences.append(keyReference)
        guard insertSucceeds else { throw AuthorityRefusal.keychainFailure }
    }
}

private func validSigningMessage(fingerprint: String, purpose: String = "DISCOVER", grantID: String = "fixture-1") throws -> Data {
    let payload: [String: Any] = [
        "grant_id": grantID,
        "issuer_fingerprint": fingerprint,
        "purpose": purpose,
        "scope": ["kind": "synthetic-only"],
    ]
    let bytes = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys, .withoutEscapingSlashes])
    return Data("VIP-SOURCE-AUTHORITY-GRANT/v1\0".utf8) + bytes
}

private func pinnedPlatform() throws -> TestAuthorityPlatform {
    let platform = TestAuthorityPlatform()
    let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: platform.key.publicKeyX963)
    platform.pin = OwnerKeyPin(
        schemaID: OwnerKeyPin.schema,
        keyReference: "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174000",
        fingerprintSHA256: fingerprint
    )
    return platform
}

@Test func signingReconcilesIndependentPinBeforeConfirmationAndKeyUse() throws {
    let platform = try pinnedPlatform()
    let operations = AuthorityKeyStoreOperations(platform: platform)
    let message = try validSigningMessage(fingerprint: platform.pin!.fingerprintSHA256)
    let signature = try operations.sign(
        message: message,
        keyReference: platform.pin!.keyReference,
        purpose: "DISCOVER",
        grantID: "fixture-1",
        scopeSummary: "synthetic fixture"
    )
    #expect(signature == platform.key.signatureBytes)
    #expect(platform.events.first == "pin")
    #expect(platform.events.firstIndex(where: { $0.hasPrefix("confirm:") })! < platform.events.firstIndex(where: { $0.hasPrefix("load:") })!)
    #expect(platform.events.contains("reconstruct"))
    #expect(platform.key.signatureCalls == 1)
    #expect(platform.contexts.count == 1)
    #expect(platform.contexts[0].invalidated)
}

@Test func signingRejectsMissingPinReferenceOrPayloadFingerprintBeforeKeychain() throws {
    for mutation in ["missing", "key-reference", "payload-fingerprint"] {
        let platform = try pinnedPlatform()
        let operations = AuthorityKeyStoreOperations(platform: platform)
        if mutation == "missing" { platform.pin = nil }
        let pin = try pinnedPlatform().pin!
        let keyReference = mutation == "key-reference" ? "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174001" : pin.keyReference
        let fingerprint = mutation == "payload-fingerprint" ? String(repeating: "b", count: 64) : pin.fingerprintSHA256
        let message = try validSigningMessage(fingerprint: fingerprint)
        #expect(throws: AuthorityRefusal.ownerKeyPinInvalid) {
            try operations.sign(message: message, keyReference: keyReference, purpose: "DISCOVER", grantID: "fixture-1", scopeSummary: "synthetic fixture")
        }
        #expect(!platform.events.contains(where: { $0.hasPrefix("load:") }))
        #expect(!platform.events.contains("sign"))
    }
}

@Test func signingRejectsAReconstructedKeyWhoseIndependentFingerprintDiffers() throws {
    let platform = try pinnedPlatform()
    platform.key = TestSigningKey(publicKeyX963: Data([0x04]) + Data(repeating: 0x08, count: 64))
    let operations = AuthorityKeyStoreOperations(platform: platform)
    let message = try validSigningMessage(fingerprint: platform.pin!.fingerprintSHA256)
    #expect(throws: AuthorityRefusal.ownerKeyPinInvalid) {
        try operations.sign(message: message, keyReference: platform.pin!.keyReference, purpose: "DISCOVER", grantID: "fixture-1", scopeSummary: "synthetic fixture")
    }
    #expect(platform.key.signatureCalls == 0)
    #expect(platform.contexts[0].invalidated)
}

@Test func reconstructedRepresentationMustRoundTripExactly() throws {
    let platform = try pinnedPlatform()
    platform.representation = Data([0x01, 0x02, 0x04])
    let operations = AuthorityKeyStoreOperations(platform: platform)
    let message = try validSigningMessage(fingerprint: platform.pin!.fingerprintSHA256)
    #expect(throws: AuthorityRefusal.keychainFailure) {
        try operations.sign(message: message, keyReference: platform.pin!.keyReference, purpose: "DISCOVER", grantID: "fixture-1", scopeSummary: "synthetic fixture")
    }
    #expect(platform.key.signatureCalls == 0)
    #expect(platform.contexts[0].invalidated)
}

@Test func signingContextIsFreshForEachOperationAndAlwaysInvalidated() throws {
    let platform = try pinnedPlatform()
    let operations = AuthorityKeyStoreOperations(platform: platform)
    let message = try validSigningMessage(fingerprint: platform.pin!.fingerprintSHA256)
    for _ in 0..<2 {
        _ = try operations.sign(message: message, keyReference: platform.pin!.keyReference, purpose: "DISCOVER", grantID: "fixture-1", scopeSummary: "synthetic fixture")
    }
    #expect(platform.contexts.count == 2)
    #expect(platform.contexts[0] !== platform.contexts[1])
    #expect(platform.contexts.allSatisfy { $0.invalidated })
}

@Test func authenticationCancellationAndNoninteractiveRefusalsStayTyped() {
    #expect(AuthorityKeyStoreOperations.signingRefusal(NSError(domain: LAError.errorDomain, code: LAError.userCancel.rawValue)) == .cancelled)
    #expect(AuthorityKeyStoreOperations.signingRefusal(NSError(domain: LAError.errorDomain, code: LAError.notInteractive.rawValue)) == .interactionRequired)
    #expect(AuthorityKeyStoreOperations.signingRefusal(NSError(domain: NSOSStatusErrorDomain, code: Int(errSecUserCanceled))) == .cancelled)
}

@Test func signingCancellationProducesNoSignatureAndInvalidatesContext() throws {
    let platform = try pinnedPlatform()
    platform.key.signatureError = NSError(domain: LAError.errorDomain, code: LAError.userCancel.rawValue)
    let operations = AuthorityKeyStoreOperations(platform: platform)
    let message = try validSigningMessage(fingerprint: platform.pin!.fingerprintSHA256)
    #expect(throws: AuthorityRefusal.cancelled) {
        try operations.sign(message: message, keyReference: platform.pin!.keyReference, purpose: "DISCOVER", grantID: "fixture-1", scopeSummary: "synthetic fixture")
    }
    #expect(platform.key.signatureCalls == 1)
    #expect(platform.contexts[0].invalidated)
}

@Test func enrollmentPersistsOnlyAfterExactFingerprintConfirmation() throws {
    let platform = TestAuthorityPlatform()
    let operations = AuthorityKeyStoreOperations(platform: platform)
    platform.confirmationSucceeds = false
    #expect(throws: AuthorityRefusal.cancelled) { try operations.enroll() }
    #expect(!platform.events.contains(where: { $0.hasPrefix("store:") }))
    #expect(platform.contexts.count == 1)
    #expect(platform.contexts[0].invalidated)
}

@Test func enrollmentRefusesDuplicateWithoutReturningAcceptedIdentity() throws {
    let platform = TestAuthorityPlatform()
    platform.insertSucceeds = false
    let operations = AuthorityKeyStoreOperations(platform: platform)
    #expect(throws: AuthorityRefusal.keychainFailure) { try operations.enroll() }
    #expect(platform.events.contains(where: { $0.hasPrefix("confirm:ENROLL ") }))
    #expect(platform.events.contains(where: { $0.hasPrefix("store:") }))
    #expect(platform.contexts[0].invalidated)
}

@Test func enrollmentDisplaysExactPendingReferenceAndFingerprintBeforeInsert() throws {
    let platform = TestAuthorityPlatform()
    let fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: platform.key.publicKeyX963)
    let operations = AuthorityKeyStoreOperations(platform: platform)
    _ = try operations.enroll()

    #expect(platform.storedKeyReferences.count == 1)
    let keyReference = try #require(platform.storedKeyReferences.first)
    let prompt = try #require(platform.confirmationPrompts.first)
    #expect(keyReference.hasPrefix("vip.source-authority.owner."))
    #expect(prompt.contains("Key reference: \(keyReference)"))
    #expect(prompt.contains("Fingerprint: \(fingerprint)"))
    #expect(prompt.contains("Type ENROLL \(fingerprint) to continue:"))
    #expect(platform.events.firstIndex(where: { $0.hasPrefix("confirm:ENROLL ") })! < platform.events.firstIndex(where: { $0.hasPrefix("store:") })!)
}

@Test func wrappedKeyIdentityPinsLoginKeychainAndFixedACLTarget() {
    let keyReference = "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174000"
    let identity = WrappedKeyPersistence.itemIdentity(keyReference: keyReference)
    #expect(identity.service == "org.centaurioun.vip.source-authority.owner-key.v1")
    #expect(identity.account == keyReference)
    #expect(identity.keychainPath.hasSuffix("/Library/Keychains/login.keychain-db"))
    #expect(identity.synchronizable == false)
    #expect(identity.trustedApplicationPath == "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper")
    #expect(identity.trustedApplicationPaths == [identity.trustedApplicationPath])
    #expect(WrappedKeyPersistence.compactRepresentable == false)
    #expect(WrappedKeyPersistence.accessibility as String == (kSecAttrAccessibleWhenUnlockedThisDeviceOnly as String))
    #expect(WrappedKeyPersistence.accessControlFlags.contains(.privateKeyUsage))
    #expect(WrappedKeyPersistence.accessControlFlags.contains(.userPresence))
    #expect(AuthorityKeyStoreOperations.authenticationReuseDuration == 0)
}

@Test func wrappedKeySecurityQueriesAreClosedAndExplicitlyScoped() throws {
    let keyReference = "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174000"
    let identity = WrappedKeyPersistence.itemIdentity(keyReference: keyReference)
    let keychainToken = NSObject()
    let context = LAContext()
    let readQuery = WrappedKeyPersistence.readQuery(identity: identity, keychain: keychainToken, context: context)
    #expect(Set(readQuery.keys) == [
        kSecClass, kSecAttrService, kSecAttrAccount, kSecMatchSearchList,
        kSecAttrSynchronizable, kSecReturnData, kSecMatchLimit, kSecUseAuthenticationContext,
    ])
    #expect((readQuery[kSecClass] as? String) == (kSecClassGenericPassword as String))
    #expect((readQuery[kSecAttrService] as? String) == identity.service)
    #expect((readQuery[kSecAttrAccount] as? String) == keyReference)
    #expect(readQuery[kSecUseKeychain] == nil)
    let searchList = try #require(readQuery[kSecMatchSearchList] as? [AnyObject])
    #expect(searchList.count == 1)
    #expect(searchList[0] === keychainToken)
    #expect((readQuery[kSecAttrSynchronizable] as? Bool) == false)
    #expect((readQuery[kSecReturnData] as? Bool) == true)
    #expect((readQuery[kSecMatchLimit] as? String) == (kSecMatchLimitOne as String))
    #expect((readQuery[kSecUseAuthenticationContext] as AnyObject?) === context)

    let accessToken = NSObject()
    let representation = Data([0x10, 0x20])
    let writeAttributes = WrappedKeyPersistence.insertAttributes(
        identity: identity,
        keychain: keychainToken,
        access: accessToken,
        representation: representation
    )
    #expect(Set(writeAttributes.keys) == [
        kSecClass, kSecAttrService, kSecAttrAccount, kSecUseKeychain,
        kSecAttrSynchronizable, kSecAttrAccess, kSecValueData,
    ])
    #expect(writeAttributes[kSecMatchSearchList] == nil)
    #expect((writeAttributes[kSecUseKeychain] as AnyObject?) === keychainToken)
    #expect((writeAttributes[kSecAttrAccess] as AnyObject?) === accessToken)
    #expect((writeAttributes[kSecValueData] as? Data) == representation)
    #expect(WrappedKeyPersistence.refusal(errSecDuplicateItem) == .keychainFailure)
}
