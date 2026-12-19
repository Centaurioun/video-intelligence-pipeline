import CryptoKit
import Foundation
import LocalAuthentication
import Security
import Testing
@testable import SourceAuthorityCore

private let testSHA256A = String(repeating: "a", count: 64)
private let testSHA256B = String(repeating: "b", count: 64)
private let testSHA256C = String(repeating: "c", count: 64)
private let testSHA256D = String(repeating: "d", count: 64)
private let testSHA1 = String(repeating: "1", count: 40)
private let testKeyReference = "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174000"

private func makeEphemeralSoftwareP256Key() throws -> SecKey {
    let attributes: [CFString: Any] = [
        kSecAttrKeyType: kSecAttrKeyTypeECSECPrimeRandom,
        kSecAttrKeySizeInBits: 256,
        kSecAttrKeyClass: kSecAttrKeyClassPrivate,
        kSecAttrIsPermanent: false,
    ]
    var error: Unmanaged<CFError>?
    return try #require(SecKeyCreateRandomKey(attributes as CFDictionary, &error))
}

private final class FamilyBTestAuthContext: AuthorityAuthenticationContext {
    private(set) var invalidated = false
    func invalidate() { invalidated = true }
}

private final class EphemeralWrappedSigningKey: AuthorityWrappedSigningKey {
    let secKey: SecKey
    let publicKeyX963: Data
    let dataRepresentation = Data([0xAA, 0xBB, 0xCC, 0xDD])
    var signatureError: Error?

    init(secKey: SecKey) throws {
        self.secKey = secKey
        self.publicKeyX963 = try AuthorityCrypto.externalPublicKey(of: secKey)
    }

    func signature(for message: Data) throws -> Data {
        if let signatureError { throw signatureError }
        var error: Unmanaged<CFError>?
        guard let sig = SecKeyCreateSignature(secKey, .ecdsaSignatureMessageX962SHA256, message as CFData, &error) as Data? else {
            throw AuthorityRefusal.nativeCryptoFailure
        }
        return sig
    }
}

private final class FamilyBTestPlatform: AuthorityKeyStorePlatform {
    let wrappedKey: EphemeralWrappedSigningKey
    let fingerprint: String
    var pin: OwnerKeyPin
    var confirmCalls = 0
    var keyLookupCalls = 0
    var lastPrompt = ""
    var lastExpected = ""
    var confirmHandler: ((String, String) throws -> Void)?

    init() throws {
        let secKey = try makeEphemeralSoftwareP256Key()
        self.wrappedKey = try EphemeralWrappedSigningKey(secKey: secKey)
        self.fingerprint = try AuthorityCrypto.fingerprint(publicKeyBytes: wrappedKey.publicKeyX963)
        self.pin = OwnerKeyPin(
            schemaID: OwnerKeyPin.schema,
            keyReference: testKeyReference,
            fingerprintSHA256: fingerprint
        )
    }

    func secureEnclaveAvailable() -> Bool { true }
    func makeAuthenticationContext(reason: String) -> any AuthorityAuthenticationContext { FamilyBTestAuthContext() }
    func loadOwnerKeyPin() throws -> OwnerKeyPin { pin }
    func loadRepresentation(keyReference: String, context: any AuthorityAuthenticationContext) throws -> Data {
        keyLookupCalls += 1
        return wrappedKey.dataRepresentation
    }
    func createSecureEnclaveKey(context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey { wrappedKey }
    func reconstructSecureEnclaveKey(representation: Data, context: any AuthorityAuthenticationContext) throws -> any AuthorityWrappedSigningKey { wrappedKey }
    func requireTerminal() throws {}
    func confirm(_ prompt: String, expected: String) throws {
        confirmCalls += 1
        lastPrompt = prompt
        lastExpected = expected
        if let confirmHandler { try confirmHandler(prompt, expected) }
    }
    func storeRepresentation(keyReference: String, representation: Data) throws {}
}

private func canonicalJSONBytes(_ object: [String: Any]) throws -> Data {
    try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys, .withoutEscapingSlashes])
}

private func makePackage1Message(
    fingerprint: String,
    grantID: String = "grant-1",
    purpose: String = "DISCOVER"
) throws -> Data {
    let payload: [String: Any] = [
        "grant_id": grantID,
        "issuer_fingerprint": fingerprint,
        "purpose": purpose,
        "schema_version": "vip_fvs.source_authority.grant.v1",
        "scope": ["root": "/synthetic/root"],
    ]
    return SigningDomain.sourceAuthorityGrant.prefixBytes + (try canonicalJSONBytes(payload))
}

private func makePilotPhaseBuildMessage(
    fingerprint: String,
    authorityID: String = "pilot-build-auth-1"
) throws -> Data {
    let payload: [String: Any] = [
        "authority_id": authorityID,
        "corpus": [
            "assets": [[
                "authorization_ref": "auth-ref-1",
                "source_revision_id": "rev-1",
                "source_sha256": testSHA256A,
            ]],
            "declared_inventory_sha256": testSHA256B,
            "rights_evidence_digest": testSHA256C,
        ],
        "expires_at": "2026-12-20T00:00:00Z",
        "handling": [
            "recipients": ["owner"],
            "retention_until": "2026-12-31T00:00:00Z",
        ],
        "issued_at": "2026-12-19T00:00:00Z",
        "issuer_fingerprint": fingerprint,
        "issuer_ref": "owner-key-1",
        "limits": [
            "max_assets": 1,
            "max_queries": 10,
            "max_runtime_seconds": 60,
            "max_windows": 10,
        ],
        "operation": "PILOT_BUILD",
        "phase": "BUILD",
        "planned_index": [
            "identity": [
                "declared_inventory_sha256": testSHA256B,
                "expected_coverage_sha256": testSHA256C,
                "generation_id": testSHA256A,
                "policy_id": testSHA256D,
                "revision_id": "rev-1",
                "space_id": testSHA256A,
            ],
            "window_fingerprints": [testSHA256A],
        ],
        "queries": ["query_sha256": testSHA256B],
        "representation": [
            "profile_fingerprint": testSHA256C,
            "technical_identity_sha256": testSHA256D,
        ],
        "sampling": [
            "sampling_policy_id": "policy-1",
            "sampling_policy_version": 1,
            "window_construction_id": "wc-1",
        ],
        "schema_version": "vip_fvs.pilot_phase_authority.v2",
        "status_ref": "status-1",
    ]
    return SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(payload))
}

private func makePilotPhaseRetrievalMessage(
    fingerprint: String,
    authorityID: String = "pilot-ret-auth-1"
) throws -> Data {
    var payload = try JSONSerialization.jsonObject(
        with: Data(makePilotPhaseBuildMessage(fingerprint: fingerprint, authorityID: authorityID).dropFirst(SigningDomain.pilotPhaseAuthority.prefixBytes.count))
    ) as! [String: Any]
    payload["phase"] = "RETRIEVAL"
    payload["operation"] = "PILOT_RETRIEVAL"
    payload["build_authority_sha256"] = testSHA256A
    payload["pilot_admission_receipt_sha256"] = testSHA256B
    payload["artifact_inventory"] = [
        "database": testSHA256A,
        "manifest": testSHA256B,
        "seal": testSHA256C,
        "vectors": testSHA256D,
    ]
    payload["sealed_index"] = [
        "declared_inventory_sha256": testSHA256B,
        "expected_coverage_sha256": testSHA256C,
        "generation_id": testSHA256A,
        "immutable_manifest_sha256": testSHA256D,
        "policy_id": testSHA256D,
        "revision_id": "rev-1",
        "space_id": testSHA256A,
    ]
    return SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(payload))
}

private func makeOperationalReleaseMessage(
    fingerprint: String,
    releaseID: String = "release-1"
) throws -> Data {
    let payload: [String: Any] = [
        "attempt_id": "attempt-1",
        "authorization_refs": ["auth-ref-1"],
        "build_authority_sha256": testSHA256A,
        "corpus_id": "corpus-1",
        "evidence_namespace": "/tmp/vip-evidence",
        "execution_identity_sha256": testSHA256B,
        "expires_at": "2026-12-20T00:00:00Z",
        "issued_at": "2026-12-19T00:00:00Z",
        "issuer_fingerprint": fingerprint,
        "issuer_ref": "owner-key-1",
        "operation": "BUILD",
        "operational_scope_sha256": testSHA256D,
        "operational_validator_sha256": testSHA256A,
        "release_id": releaseID,
        "reservation_id": "res-1",
        "resource_ceilings": [
            "max_encoded_inputs": 10,
            "max_model_loads": 1,
            "max_mps_driver_bytes": 1024,
            "max_rss_bytes": 1024,
            "max_temp_bytes": 1024,
            "max_wall_clock_seconds": 60,
        ],
        "runtime_representation_identity_sha256": testSHA256B,
        "schema_version": "vip_fvs.pilot_operational_release.v1",
        "source_commit": testSHA1,
        "source_id": "source-1",
        "source_implementation_digests": [
            "local_semantic": testSHA256A,
            "model_loader": testSHA256B,
            "observer": testSHA256C,
            "qualification": testSHA256D,
        ],
        "source_tree": testSHA1,
        "source_window_authorization_sha256": testSHA256C,
        "status_ref": "status-1",
        "status_snapshot_sha256": testSHA256D,
        "valid_from": "2026-12-19T00:00:00Z",
        "workload_sha256": testSHA256A,
    ]
    return SigningDomain.pilotOperationalRelease.prefixBytes + (try canonicalJSONBytes(payload))
}

private func makeOperationalStatusMessage(
    fingerprint: String,
    statusRef: String = "status-1",
    status: String = "ACTIVE"
) throws -> Data {
    let payload: [String: Any] = [
        "attempt_id": "attempt-1",
        "checked_at": "2026-12-19T00:00:00Z",
        "config_sha256": testSHA256A,
        "expires_at": "2026-12-19T00:15:00Z",
        "fingerprint": fingerprint,
        "issued_at": "2026-12-19T00:00:00Z",
        "issuer_ref": "owner-key-1",
        "release_sha256": testSHA256C,
        "schema_id": "vip_fvs.operational_status.v1",
        "sequence": 1,
        "status": status,
        "status_ref": statusRef,
    ]
    return SigningDomain.pilotOperationalStatus.prefixBytes + (try canonicalJSONBytes(payload))
}

private func makeOutputAttestationMessage(
    fingerprint: String,
    attestationID: String = "attest-1"
) throws -> Data {
    let payload: [String: Any] = [
        "attempt_id": "attempt-1",
        "attestation_id": attestationID,
        "build_authority_sha256": testSHA256A,
        "build_checkpoint_sha256": testSHA256B,
        "expires_at": "2026-12-20T00:00:00Z",
        "issued_at": "2026-12-19T00:00:00Z",
        "issuer_fingerprint": fingerprint,
        "issuer_ref": "owner-key-1",
        "output_evidence_sha256": testSHA256D,
        "release_sha256": testSHA256A,
        "reservation_id": "res-1",
        "schema_id": "vip_fvs.pilot_output_attestation.v2",
        "status_ref": "status-1",
        "verification_result": "VERIFIED",
        "workload_sha256": testSHA256B,
    ]
    return SigningDomain.pilotOutputAttestation.prefixBytes + (try canonicalJSONBytes(payload))
}

// MARK: - 1. 4 Package-1 purposes PASS

@Test func allFourPackage1PurposesPassValidationAndSigning() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    for purpose in ["DISCOVER", "PROCESS", "CACHE_READ", "PROJECTION_READ"] {
        let msg = try makePackage1Message(fingerprint: platform.fingerprint, grantID: "grant-\(purpose)", purpose: purpose)
        let display = try AuthorityCrypto.signingDisplay(message: msg)
        #expect(display.domain == .sourceAuthorityGrant)
        #expect(display.grantID == "grant-\(purpose)")
        #expect(display.purpose == purpose)
        #expect(display.operation == purpose)
        let signature = try ops.sign(
            message: msg,
            keyReference: testKeyReference,
            purpose: purpose,
            grantID: "grant-\(purpose)",
            scopeSummary: "test summary"
        )
        #expect(platform.lastPrompt.contains("VIP-SOURCE-AUTHORITY-GRANT/v1"))
        #expect(platform.lastPrompt.contains("Caller summary (untrusted): test summary"))
        #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
    }
}

// MARK: - 2-6. Valid Family B domains PASS (BUILD, RETRIEVAL, operational release, operational status, output attestation)

@Test func validFamilyBPilotBuildPhaseAuthorityPasses() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makePilotPhaseBuildMessage(fingerprint: platform.fingerprint, authorityID: "pilot-build-42")
    let display = try AuthorityCrypto.signingDisplay(message: msg)
    #expect(display.domain == .pilotPhaseAuthority)
    #expect(display.grantID == "pilot-build-42")
    #expect(display.purpose == "PILOT_BUILD")
    #expect(display.operation == "PILOT_BUILD")
    let signature = try ops.sign(
        message: msg,
        keyReference: testKeyReference,
        purpose: "PILOT_BUILD",
        grantID: "pilot-build-42",
        scopeSummary: "test summary"
    )
    #expect(platform.lastPrompt.contains("VIP-FVS-PILOT-PHASE-AUTHORITY/v2"))
    #expect(platform.lastPrompt.contains("[PILOT_BUILD]"))
    #expect(platform.lastPrompt.contains("pilot-build-42"))
    #expect(platform.lastPrompt.contains("(untrusted)"))
    #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
}

@Test func validFamilyBPilotRetrievalPhaseAuthorityPasses() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makePilotPhaseRetrievalMessage(fingerprint: platform.fingerprint, authorityID: "pilot-retrieval-99")
    let display = try AuthorityCrypto.signingDisplay(message: msg)
    #expect(display.domain == .pilotPhaseAuthority)
    #expect(display.grantID == "pilot-retrieval-99")
    #expect(display.purpose == "PILOT_RETRIEVAL")
    #expect(display.operation == "PILOT_RETRIEVAL")
    let signature = try ops.sign(
        message: msg,
        keyReference: testKeyReference,
        purpose: "PILOT_RETRIEVAL",
        grantID: "pilot-retrieval-99",
        scopeSummary: "test summary"
    )
    #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
}

@Test func validFamilyBOperationalReleasePasses() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makeOperationalReleaseMessage(fingerprint: platform.fingerprint, releaseID: "rel-2026-1")
    let display = try AuthorityCrypto.signingDisplay(message: msg)
    #expect(display.domain == .pilotOperationalRelease)
    #expect(display.grantID == "rel-2026-1")
    #expect(display.purpose == "BUILD")
    #expect(display.operation == "BUILD")
    let signature = try ops.sign(
        message: msg,
        keyReference: testKeyReference,
        purpose: "BUILD",
        grantID: "rel-2026-1",
        scopeSummary: "test summary"
    )
    #expect(platform.lastPrompt.contains("VIP-FVS-PILOT-OPERATIONAL-RELEASE/v1"))
    #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
}

@Test func validFamilyBOperationalStatusPassesForActiveRevokedSuspended() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    for status in ["ACTIVE", "REVOKED", "SUSPENDED"] {
        let msg = try makeOperationalStatusMessage(fingerprint: platform.fingerprint, statusRef: "status-\(status)", status: status)
        let display = try AuthorityCrypto.signingDisplay(message: msg)
        #expect(display.domain == .pilotOperationalStatus)
        #expect(display.grantID == "status-\(status)")
        #expect(display.purpose == "OPERATIONAL_STATUS")
        let signature = try ops.sign(
            message: msg,
            keyReference: testKeyReference,
            purpose: "OPERATIONAL_STATUS",
            grantID: "status-\(status)",
            scopeSummary: "test summary"
        )
        #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
    }
}

@Test func validFamilyBOutputAttestationPasses() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makeOutputAttestationMessage(fingerprint: platform.fingerprint, attestationID: "att-2026-1")
    let display = try AuthorityCrypto.signingDisplay(message: msg)
    #expect(display.domain == .pilotOutputAttestation)
    #expect(display.grantID == "att-2026-1")
    #expect(display.purpose == "OUTPUT_ATTESTATION")
    let signature = try ops.sign(
        message: msg,
        keyReference: testKeyReference,
        purpose: "OUTPUT_ATTESTATION",
        grantID: "att-2026-1",
        scopeSummary: "test summary"
    )
    #expect(platform.lastPrompt.contains("VIP-FVS-PILOT-OUTPUT-ATTESTATION/v1"))
    #expect(try AuthorityCrypto.verify(publicKeyBytes: platform.wrappedKey.publicKeyX963, message: msg, signature: signature))
}

// MARK: - Helper asserting rejection happens BEFORE confirmation & key lookup

private func expectRejectedBeforeKeyLookup(
    platform: FamilyBTestPlatform,
    message: Data,
    purpose: String,
    grantID: String,
    expectedRefusal: AuthorityRefusal = .invalidInput
) throws {
    let beforeConfirm = platform.confirmCalls
    let beforeKey = platform.keyLookupCalls
    let ops = AuthorityKeyStoreOperations(platform: platform)
    #expect(throws: expectedRefusal) {
        _ = try ops.sign(
            message: message,
            keyReference: testKeyReference,
            purpose: purpose,
            grantID: grantID,
            scopeSummary: "summary"
        )
    }
    #expect(platform.confirmCalls == beforeConfirm)
    #expect(platform.keyLookupCalls == beforeKey)
}

// MARK: - 7. Unknown domain REJECT

@Test func unknownDomainIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let unknownPrefix = Data("VIP-FVS-UNKNOWN-DOMAIN/v1\0".utf8)
    let payload = Data(#"{"grant_id":"g","issuer_fingerprint":"\#(platform.fingerprint)","purpose":"DISCOVER","scope":{}}"#.utf8)
    try expectRejectedBeforeKeyLookup(platform: platform, message: unknownPrefix + payload, purpose: "DISCOVER", grantID: "g")

    // Missing NUL byte separator must also be rejected
    let noNulPrefix = Data("VIP-SOURCE-AUTHORITY-GRANT/v1".utf8)
    try expectRejectedBeforeKeyLookup(platform: platform, message: noNulPrefix + payload, purpose: "DISCOVER", grantID: "g")
}

// MARK: - 8. Known purpose under wrong domain REJECT

@Test func knownPurposeUnderWrongDomainIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let pkg1Payload = Data(try makePackage1Message(fingerprint: platform.fingerprint).dropFirst(SigningDomain.sourceAuthorityGrant.prefixBytes.count))
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotPhaseAuthority.prefixBytes + pkg1Payload,
        purpose: "DISCOVER",
        grantID: "grant-1"
    )

    let statusPayload = Data(try makeOperationalStatusMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotOperationalStatus.prefixBytes.count))
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotOutputAttestation.prefixBytes + statusPayload,
        purpose: "OPERATIONAL_STATUS",
        grantID: "status-1"
    )
}

// MARK: - 9. Wrong phase/operation REJECT

@Test func wrongPhaseOrOperationIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    var buildObj = try JSONSerialization.jsonObject(
        with: Data(makePilotPhaseBuildMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotPhaseAuthority.prefixBytes.count))
    ) as! [String: Any]
    buildObj["operation"] = "PILOT_RETRIEVAL"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(buildObj)),
        purpose: "PILOT_RETRIEVAL",
        grantID: "pilot-build-auth-1"
    )

    buildObj["phase"] = "EXPORT"
    buildObj["operation"] = "PILOT_EXPORT"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(buildObj)),
        purpose: "PILOT_EXPORT",
        grantID: "pilot-build-auth-1"
    )

    var relObj = try JSONSerialization.jsonObject(
        with: Data(makeOperationalReleaseMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotOperationalRelease.prefixBytes.count))
    ) as! [String: Any]
    relObj["operation"] = "RETRIEVAL"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotOperationalRelease.prefixBytes + (try canonicalJSONBytes(relObj)),
        purpose: "RETRIEVAL",
        grantID: "release-1"
    )
}

// MARK: - 10. Unknown schema REJECT

@Test func unknownSchemaIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    var buildObj = try JSONSerialization.jsonObject(
        with: Data(makePilotPhaseBuildMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotPhaseAuthority.prefixBytes.count))
    ) as! [String: Any]
    buildObj["schema_version"] = "vip_fvs.pilot_phase_authority.v99"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(buildObj)),
        purpose: "PILOT_BUILD",
        grantID: "pilot-build-auth-1"
    )

    var attObj = try JSONSerialization.jsonObject(
        with: Data(makeOutputAttestationMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotOutputAttestation.prefixBytes.count))
    ) as! [String: Any]
    attObj["schema_id"] = "vip_fvs.pilot_output_attestation.v1"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotOutputAttestation.prefixBytes + (try canonicalJSONBytes(attObj)),
        purpose: "OUTPUT_ATTESTATION",
        grantID: "attest-1"
    )
}

// MARK: - 11. Missing/unexpected fields & BUILD forbidden keys REJECT

@Test func missingUnexpectedAndForbiddenBuildFieldsAreRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    var statusObj = try JSONSerialization.jsonObject(
        with: Data(makeOperationalStatusMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotOperationalStatus.prefixBytes.count))
    ) as! [String: Any]
    statusObj.removeValue(forKey: "sequence")
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotOperationalStatus.prefixBytes + (try canonicalJSONBytes(statusObj)),
        purpose: "OPERATIONAL_STATUS",
        grantID: "status-1"
    )

    var attObj = try JSONSerialization.jsonObject(
        with: Data(makeOutputAttestationMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotOutputAttestation.prefixBytes.count))
    ) as! [String: Any]
    attObj["unexpected_extra"] = "bad"
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.pilotOutputAttestation.prefixBytes + (try canonicalJSONBytes(attObj)),
        purpose: "OUTPUT_ATTESTATION",
        grantID: "attest-1"
    )

    for forbiddenKey in ["seal_digest", "artifact_ref", "admission_receipt_sha", "post_build_flag"] {
        var buildObj = try JSONSerialization.jsonObject(
            with: Data(makePilotPhaseBuildMessage(fingerprint: platform.fingerprint).dropFirst(SigningDomain.pilotPhaseAuthority.prefixBytes.count))
        ) as! [String: Any]
        var queries = buildObj["queries"] as! [String: Any]
        queries[forbiddenKey] = "forbidden"
        buildObj["queries"] = queries
        try expectRejectedBeforeKeyLookup(
            platform: platform,
            message: SigningDomain.pilotPhaseAuthority.prefixBytes + (try canonicalJSONBytes(buildObj)),
            purpose: "PILOT_BUILD",
            grantID: "pilot-build-auth-1"
        )
    }
}

// MARK: - 12. Noncanonical payload bytes REJECT

@Test func noncanonicalPayloadBytesAreRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let fp = platform.fingerprint
    let whitespacePayload = Data(#"{ "grant_id": "g", "issuer_fingerprint": "\#(fp)", "purpose": "DISCOVER", "scope": {} }"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + whitespacePayload,
        purpose: "DISCOVER",
        grantID: "g"
    )

    let unsortedPayload = Data(#"{"purpose":"DISCOVER","grant_id":"g","issuer_fingerprint":"\#(fp)","scope":{}}"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + unsortedPayload,
        purpose: "DISCOVER",
        grantID: "g"
    )

    let escapedSlash = Data(#"{"grant_id":"g","issuer_fingerprint":"\#(fp)","purpose":"DISCOVER","scope":{"root":"\/tmp"}}"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + escapedSlash,
        purpose: "DISCOVER",
        grantID: "g"
    )

    let floatIntDrift = Data(#"{"grant_id":"g","issuer_fingerprint":"\#(fp)","purpose":"DISCOVER","scope":{"n":1.0}}"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + floatIntDrift,
        purpose: "DISCOVER",
        grantID: "g"
    )
}

// MARK: - 13. Duplicate JSON keys REJECT

@Test func duplicateJSONKeysAtTopLevelAndNestedAreRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let fp = platform.fingerprint
    let topDup = Data(#"{"grant_id":"g","grant_id":"g","issuer_fingerprint":"\#(fp)","purpose":"DISCOVER","scope":{}}"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + topDup,
        purpose: "DISCOVER",
        grantID: "g"
    )

    let nestedDup = Data(#"{"grant_id":"g","issuer_fingerprint":"\#(fp)","purpose":"DISCOVER","scope":{"a":1,"a":2}}"#.utf8)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: SigningDomain.sourceAuthorityGrant.prefixBytes + nestedDup,
        purpose: "DISCOVER",
        grantID: "g"
    )
}

// MARK: - 14. Caller ID != signed ID REJECT

@Test func callerIDMismatchIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let msg = try makePilotPhaseBuildMessage(fingerprint: platform.fingerprint, authorityID: "signed-id-1")
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: msg,
        purpose: "PILOT_BUILD",
        grantID: "different-caller-id"
    )
}

// MARK: - 15. Caller purpose != signed purpose REJECT

@Test func callerPurposeMismatchIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let msg = try makePilotPhaseBuildMessage(fingerprint: platform.fingerprint, authorityID: "pilot-build-auth-1")
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: msg,
        purpose: "PILOT_RETRIEVAL",
        grantID: "pilot-build-auth-1"
    )
}

// MARK: - 16. Oversized message (> 65,536 B) REJECT

@Test func oversizedMessageIsRejectedBeforeKeyLookup() throws {
    let platform = try FamilyBTestPlatform()
    let padding = String(repeating: "x", count: AuthorityCrypto.maximumMessageBytes)
    let oversized = SigningDomain.sourceAuthorityGrant.prefixBytes + Data(#"{"grant_id":"g","issuer_fingerprint":"\#(platform.fingerprint)","purpose":"DISCOVER","scope":{"pad":"\#(padding)"}}"#.utf8)
    #expect(oversized.count > AuthorityCrypto.maximumMessageBytes)
    try expectRejectedBeforeKeyLookup(
        platform: platform,
        message: oversized,
        purpose: "DISCOVER",
        grantID: "g"
    )
}

// MARK: - 17. Missing /dev/tty REJECT

@Test func missingTerminalDeviceIsRejectedWithInteractionRequired() throws {
    let platform = try FamilyBTestPlatform()
    platform.confirmHandler = { prompt, expected in
        try AuthorityKeyStore.confirmOnTerminal(prompt, expected: expected, ttyPath: "/nonexistent/vip-no-tty")
    }
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makePilotPhaseBuildMessage(fingerprint: platform.fingerprint, authorityID: "pilot-build-auth-1")
    #expect(throws: AuthorityRefusal.interactionRequired) {
        _ = try ops.sign(
            message: msg,
            keyReference: testKeyReference,
            purpose: "PILOT_BUILD",
            grantID: "pilot-build-auth-1",
            scopeSummary: "summary"
        )
    }
    #expect(platform.keyLookupCalls == 0)
}

// MARK: - 18. Wrong confirmation digest REJECT

@Test func wrongConfirmationDigestIsRejectedWithCancelled() throws {
    let tempDir = FileManager.default.temporaryDirectory.appendingPathComponent("vip-tty-test-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: tempDir, withIntermediateDirectories: true)
    defer { try? FileManager.default.removeItem(at: tempDir) }
    let fakeTTY = tempDir.appendingPathComponent("tty.txt")
    try Data("SIGN 0000000000000000000000000000000000000000000000000000000000000000\n".utf8).write(to: fakeTTY)

    let platform = try FamilyBTestPlatform()
    platform.confirmHandler = { prompt, expected in
        try AuthorityKeyStore.confirmOnTerminal(prompt, expected: expected, ttyPath: fakeTTY.path)
    }
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makeOperationalReleaseMessage(fingerprint: platform.fingerprint, releaseID: "rel-wrong-confirm")
    #expect(throws: AuthorityRefusal.cancelled) {
        _ = try ops.sign(
            message: msg,
            keyReference: testKeyReference,
            purpose: "BUILD",
            grantID: "rel-wrong-confirm",
            scopeSummary: "summary"
        )
    }
    #expect(platform.keyLookupCalls == 0)
}

// MARK: - 19. Cancelled Owner auth REJECT

@Test func cancelledOwnerAuthenticationIsRejectedWithCancelled() throws {
    let platform = try FamilyBTestPlatform()
    platform.wrappedKey.signatureError = NSError(domain: LAError.errorDomain, code: LAError.userCancel.rawValue)
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let msg = try makeOutputAttestationMessage(fingerprint: platform.fingerprint, attestationID: "att-cancelled")
    #expect(throws: AuthorityRefusal.cancelled) {
        _ = try ops.sign(
            message: msg,
            keyReference: testKeyReference,
            purpose: "OUTPUT_ATTESTATION",
            grantID: "att-cancelled",
            scopeSummary: "summary"
        )
    }
}

// MARK: - 20. Non-SE key REJECT

@Test func nonSecureEnclaveKeyIsRejected() throws {
    let softwareKey = try makeEphemeralSoftwareP256Key()
    #expect(throws: AuthorityRefusal.secureEnclaveUnavailable) {
        try AuthorityKeyStore.validateSecureEnclaveSigningKey(softwareKey)
    }
}

// MARK: - 21. Cross-language Swift P-256 DER signature verified cleanly by Python (cryptography + pilot_authority/pilot_operational_status)

@Test func crossLanguageSwiftDERSignatureVerifiesInPythonForAllFamilyBDomains() throws {
    let platform = try FamilyBTestPlatform()
    let ops = AuthorityKeyStoreOperations(platform: platform)
    let pub = platform.wrappedKey.publicKeyX963

    let cases: [(name: String, message: Data, purpose: String, grantID: String)] = [
        ("build", try makePilotPhaseBuildMessage(fingerprint: platform.fingerprint), "PILOT_BUILD", "pilot-build-auth-1"),
        ("retrieval", try makePilotPhaseRetrievalMessage(fingerprint: platform.fingerprint), "PILOT_RETRIEVAL", "pilot-ret-auth-1"),
        ("release", try makeOperationalReleaseMessage(fingerprint: platform.fingerprint), "BUILD", "release-1"),
        ("status", try makeOperationalStatusMessage(fingerprint: platform.fingerprint), "OPERATIONAL_STATUS", "status-1"),
        ("attestation", try makeOutputAttestationMessage(fingerprint: platform.fingerprint), "OUTPUT_ATTESTATION", "attest-1"),
    ]

    var vectors: [[String: String]] = []
    for item in cases {
        let signature = try ops.sign(
            message: item.message,
            keyReference: testKeyReference,
            purpose: item.purpose,
            grantID: item.grantID,
            scopeSummary: "cross-language test"
        )
        #expect(try AuthorityCrypto.verify(publicKeyBytes: pub, message: item.message, signature: signature))
        vectors.append([
            "name": item.name,
            "message_b64": item.message.base64EncodedString(),
            "signature_b64": signature.base64EncodedString(),
        ])
    }

    let packageRoot = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent()
        .deletingLastPathComponent()
        .deletingLastPathComponent()
        .deletingLastPathComponent()
        .deletingLastPathComponent()

    let gitCommonProcess = Process()
    gitCommonProcess.executableURL = URL(fileURLWithPath: "/usr/bin/git")
    gitCommonProcess.arguments = ["-C", packageRoot.path, "rev-parse", "--git-common-dir"]
    let gitOut = Pipe()
    gitCommonProcess.standardOutput = gitOut
    try gitCommonProcess.run()
    gitCommonProcess.waitUntilExit()
    let gitCommonRaw = String(decoding: gitOut.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
        .trimmingCharacters(in: .whitespacesAndNewlines)
    let commonRepoRoot: URL = gitCommonRaw.hasPrefix("/")
        ? URL(fileURLWithPath: gitCommonRaw).deletingLastPathComponent()
        : packageRoot.appendingPathComponent(gitCommonRaw).standardized.deletingLastPathComponent()

    let candidates = [
        packageRoot.appendingPathComponent(".venv/bin/python3").path,
        commonRepoRoot.appendingPathComponent(".venv/bin/python3").path,
        "/usr/bin/python3",
    ]
    let pythonPath = try #require(candidates.first(where: { FileManager.default.isExecutableFile(atPath: $0) }))

    let requestPayload: [String: Any] = [
        "public_key_b64": pub.base64EncodedString(),
        "vectors": vectors,
    ]
    let requestData = try JSONSerialization.data(withJSONObject: requestPayload, options: [])

    let pyScript = """
    import base64, json, sys
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.pilot_authority import (
        PILOT_PHASE_SIGNATURE_DOMAIN,
        PILOT_OPERATIONAL_RELEASE_DOMAIN,
        PILOT_OUTPUT_ATTESTATION_DOMAIN,
    )
    from vip_fvs.pilot_operational_status import STATUS_DOMAIN

    expected_domains = {
        "build": PILOT_PHASE_SIGNATURE_DOMAIN,
        "retrieval": PILOT_PHASE_SIGNATURE_DOMAIN,
        "release": PILOT_OPERATIONAL_RELEASE_DOMAIN,
        "status": STATUS_DOMAIN,
        "attestation": PILOT_OUTPUT_ATTESTATION_DOMAIN,
    }

    data = json.loads(sys.stdin.read())
    pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), base64.b64decode(data["public_key_b64"]))
    for vec in data["vectors"]:
        msg = base64.b64decode(vec["message_b64"])
        sig = base64.b64decode(vec["signature_b64"])
        domain = expected_domains[vec["name"]]
        assert msg.startswith(domain), f"domain mismatch for {vec['name']}"
        payload_bytes = msg[len(domain):]
        assert canonical_bytes(json.loads(payload_bytes.decode("utf-8"))) == payload_bytes, f"non-canonical for {vec['name']}"
        pub.verify(sig, msg, ec.ECDSA(hashes.SHA256()))
    print("PYTHON_CROSS_LANGUAGE_VERIFIED_OK")
    """

    let pyProc = Process()
    pyProc.executableURL = URL(fileURLWithPath: pythonPath)
    pyProc.arguments = ["-c", pyScript]
    var env = ProcessInfo.processInfo.environment
    env["PYTHONPATH"] = [
        packageRoot.appendingPathComponent("src").path,
        packageRoot.appendingPathComponent("experiments").path,
    ].joined(separator: ":")
    pyProc.environment = env
    let stdinPipe = Pipe()
    let stdoutPipe = Pipe()
    let stderrPipe = Pipe()
    pyProc.standardInput = stdinPipe
    pyProc.standardOutput = stdoutPipe
    pyProc.standardError = stderrPipe
    try pyProc.run()
    stdinPipe.fileHandleForWriting.write(requestData)
    try stdinPipe.fileHandleForWriting.close()
    pyProc.waitUntilExit()

    let stdoutStr = String(decoding: stdoutPipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
    let stderrStr = String(decoding: stderrPipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
    #expect(pyProc.terminationStatus == 0, "Python verification failed: \(stderrStr)")
    #expect(stdoutStr.contains("PYTHON_CROSS_LANGUAGE_VERIFIED_OK"))
}
