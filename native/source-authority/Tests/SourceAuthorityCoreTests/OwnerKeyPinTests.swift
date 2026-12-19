import Foundation
import Testing
@testable import SourceAuthorityCore

struct FixedPinReader: OwnerKeyPinReader {
    let snapshot: OwnerKeyPinReadSnapshot
    func readFixedOwnerKeyPin() throws -> OwnerKeyPinReadSnapshot { snapshot }
}

private let validKeyRef = "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174000"
private let validFingerprint = String(repeating: "a", count: 64)

private func canonicalPinBytes(keyRef: String = validKeyRef, fingerprint: String = validFingerprint) throws -> Data {
    try JSONSerialization.data(
        withJSONObject: [
            "schema_id": "vip.source_authority.owner_key_pin.v1",
            "key_ref": keyRef,
            "fingerprint_sha256": fingerprint,
        ],
        options: [.sortedKeys, .withoutEscapingSlashes]
    )
}

private func safePinSnapshot(data: Data) -> OwnerKeyPinReadSnapshot {
    let directories = (0..<5).map { _ in
        OwnerKeyPinPathFact(isDirectory: true, isRegularFile: false, isSymlink: false, ownerUID: 0, mode: 0o755, hasExtendedACL: false)
    }
    let file = OwnerKeyPinPathFact(isDirectory: false, isRegularFile: true, isSymlink: false, ownerUID: 0, mode: 0o644, hasExtendedACL: false)
    return OwnerKeyPinReadSnapshot(data: data, pathEntries: directories + [file], stableIdentity: true)
}

@Test func ownerKeyPinAcceptsOnlyExactCanonicalClosedRecord() throws {
    let bytes = try canonicalPinBytes()
    let pin = try OwnerKeyPin.load(reader: FixedPinReader(snapshot: safePinSnapshot(data: bytes)))
    #expect(pin.keyReference == validKeyRef)
    #expect(pin.fingerprintSHA256 == validFingerprint)
    #expect(pin.schemaID == "vip.source_authority.owner_key_pin.v1")
}

@Test func ownerKeyPinRejectsUnknownFieldsAndNoncanonicalBytes() throws {
    var object: [String: Any] = [
        "schema_id": "vip.source_authority.owner_key_pin.v1",
        "key_ref": validKeyRef,
        "fingerprint_sha256": validFingerprint,
    ]
    object["unexpected"] = true
    let unknown = try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    #expect(throws: OwnerKeyPinError.self) {
        try OwnerKeyPin.load(reader: FixedPinReader(snapshot: safePinSnapshot(data: unknown)))
    }

    let reordered = Data("{\"schema_id\":\"vip.source_authority.owner_key_pin.v1\",\"key_ref\":\"\(validKeyRef)\",\"fingerprint_sha256\":\"\(validFingerprint)\"}".utf8)
    #expect(throws: OwnerKeyPinError.self) {
        try OwnerKeyPin.load(reader: FixedPinReader(snapshot: safePinSnapshot(data: reordered)))
    }
}

@Test func ownerKeyPinRejectsMalformedIdentityAndOversizedInput() throws {
    for bytes in [
        try canonicalPinBytes(keyRef: "vip.source-authority.owner.not-a-uuid"),
        try canonicalPinBytes(fingerprint: String(repeating: "A", count: 64)),
        Data(repeating: 0x20, count: OwnerKeyPin.maximumBytes + 1),
        Data("not-json".utf8),
    ] {
        #expect(throws: OwnerKeyPinError.self) {
            try OwnerKeyPin.load(reader: FixedPinReader(snapshot: safePinSnapshot(data: bytes)))
        }
    }
}

@Test func ownerKeyPinRejectsUnsafePathFacts() throws {
    let bytes = try canonicalPinBytes()
    let baseline = safePinSnapshot(data: bytes)
    for index in baseline.pathEntries.indices {
        let original = baseline.pathEntries[index]
        let mutations = [
            OwnerKeyPinPathFact(isDirectory: original.isDirectory, isRegularFile: original.isRegularFile, isSymlink: true, ownerUID: original.ownerUID, mode: original.mode, hasExtendedACL: original.hasExtendedACL),
            OwnerKeyPinPathFact(isDirectory: original.isDirectory, isRegularFile: original.isRegularFile, isSymlink: false, ownerUID: 501, mode: original.mode, hasExtendedACL: original.hasExtendedACL),
            OwnerKeyPinPathFact(isDirectory: original.isDirectory, isRegularFile: original.isRegularFile, isSymlink: false, ownerUID: original.ownerUID, mode: original.mode | 0o020, hasExtendedACL: original.hasExtendedACL),
            OwnerKeyPinPathFact(isDirectory: original.isDirectory, isRegularFile: original.isRegularFile, isSymlink: false, ownerUID: original.ownerUID, mode: original.mode, hasExtendedACL: true),
        ]
        for mutation in mutations {
            var entries = baseline.pathEntries
            entries[index] = mutation
            #expect(throws: OwnerKeyPinError.self) {
                try OwnerKeyPin.load(reader: FixedPinReader(snapshot: OwnerKeyPinReadSnapshot(data: bytes, pathEntries: entries, stableIdentity: true)))
            }
        }
    }

    var nonRegular = baseline.pathEntries
    nonRegular[nonRegular.count - 1] = OwnerKeyPinPathFact(isDirectory: false, isRegularFile: false, isSymlink: false, ownerUID: 0, mode: 0o644, hasExtendedACL: false)
    #expect(throws: OwnerKeyPinError.self) {
        try OwnerKeyPin.load(reader: FixedPinReader(snapshot: OwnerKeyPinReadSnapshot(data: bytes, pathEntries: nonRegular, stableIdentity: true)))
    }
    #expect(throws: OwnerKeyPinError.self) {
        try OwnerKeyPin.load(reader: FixedPinReader(snapshot: OwnerKeyPinReadSnapshot(data: bytes, pathEntries: baseline.pathEntries, stableIdentity: false)))
    }
}

@Test func ownerKeyPinReconcilesOnlyIndependentExpectedIdentity() throws {
    let bytes = try canonicalPinBytes()
    let pin = try OwnerKeyPin.load(reader: FixedPinReader(snapshot: safePinSnapshot(data: bytes)))
    #expect(pin.matches(keyReference: validKeyRef, payloadIssuerFingerprint: validFingerprint))
    #expect(!pin.matches(keyReference: "vip.source-authority.owner.123e4567-e89b-12d3-a456-426614174001", payloadIssuerFingerprint: validFingerprint))
    #expect(!pin.matches(keyReference: validKeyRef, payloadIssuerFingerprint: String(repeating: "b", count: 64)))
}
