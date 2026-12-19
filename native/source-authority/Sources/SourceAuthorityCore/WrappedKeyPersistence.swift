import Foundation
import LocalAuthentication
import Security

struct WrappedKeyItemIdentity: Equatable {
    let service: String
    let account: String
    let keychainPath: String
    let synchronizable: Bool
    let trustedApplicationPath: String
    let trustedApplicationPaths: [String]
}

enum WrappedKeyPersistence {
    static let service = "org.centaurioun.vip.source-authority.owner-key.v1"
    static let helperPath = "/Library/Application Support/Centaurioun/VIP/SourceAuthorityHelper"
    static let maximumRepresentationBytes = AuthorityKeyStoreOperations.maximumRepresentationBytes
    static let compactRepresentable = false
    static var accessibility: CFString { kSecAttrAccessibleWhenUnlockedThisDeviceOnly }
    static let accessControlFlags: SecAccessControlCreateFlags = [.privateKeyUsage, .userPresence]

    static func itemIdentity(keyReference: String) -> WrappedKeyItemIdentity {
        let home = FileManager.default.homeDirectoryForCurrentUser.path
        return WrappedKeyItemIdentity(
            service: service,
            account: keyReference,
            keychainPath: URL(fileURLWithPath: home).appendingPathComponent("Library/Keychains/login.keychain-db").path,
            synchronizable: false,
            trustedApplicationPath: helperPath,
            trustedApplicationPaths: [helperPath]
        )
    }

    static func retrieve(keyReference: String, context: any AuthorityAuthenticationContext) throws -> Data {
        guard let context = context as? LocalAuthorityAuthenticationContext else { throw AuthorityRefusal.nativeCryptoFailure }
        let identity = itemIdentity(keyReference: keyReference)
        return try withLoginKeychain(identity.keychainPath) { keychain in
            let query = readQuery(identity: identity, keychain: keychain, context: context.context)
            var result: CFTypeRef?
            let status = SecItemCopyMatching(query as CFDictionary, &result)
            guard status == errSecSuccess else { throw refusal(status) }
            guard let data = result as? Data, !data.isEmpty, data.count <= maximumRepresentationBytes else {
                throw AuthorityRefusal.keychainFailure
            }
            return data
        }
    }

    static func insert(keyReference: String, representation: Data) throws {
        guard !representation.isEmpty, representation.count <= maximumRepresentationBytes else {
            throw AuthorityRefusal.keychainFailure
        }
        let identity = itemIdentity(keyReference: keyReference)
        let access = try applicationAccess()
        try withLoginKeychain(identity.keychainPath) { keychain in
            let attributes = insertAttributes(
                identity: identity,
                keychain: keychain,
                access: access,
                representation: representation
            )
            let status = SecItemAdd(attributes as CFDictionary, nil)
            guard status == errSecSuccess else { throw refusal(status) }
        }
    }

    static func readQuery(identity: WrappedKeyItemIdentity, keychain: Any, context: LAContext) -> [CFString: Any] {
        let query: [CFString: Any] = [
            kSecClass: kSecClassGenericPassword,
            kSecAttrService: identity.service,
            kSecAttrAccount: identity.account,
            kSecMatchSearchList: [keychain] as CFArray,
            kSecAttrSynchronizable: identity.synchronizable,
            kSecReturnData: true,
            kSecMatchLimit: kSecMatchLimitOne,
            kSecUseAuthenticationContext: context,
        ]
        return query
    }

    static func insertAttributes(identity: WrappedKeyItemIdentity, keychain: Any, access: Any, representation: Data) -> [CFString: Any] {
        [
            kSecClass: kSecClassGenericPassword,
            kSecAttrService: identity.service,
            kSecAttrAccount: identity.account,
            kSecUseKeychain: keychain,
            kSecAttrSynchronizable: identity.synchronizable,
            kSecAttrAccess: access,
            kSecValueData: representation,
        ]
    }

    private static func applicationAccess() throws -> SecAccess {
        var trustedApplication: SecTrustedApplication?
        let trustedStatus = helperPath.withCString { SecTrustedApplicationCreateFromPath($0, &trustedApplication) }
        guard trustedStatus == errSecSuccess, let trustedApplication else { throw AuthorityRefusal.keychainFailure }
        var access: SecAccess?
        let trustedApplications = [trustedApplication] as CFArray
        let status = SecAccessCreate("VIP Source Authority Owner Key" as CFString, trustedApplications, &access)
        guard status == errSecSuccess, let access else { throw AuthorityRefusal.keychainFailure }
        return access
    }

    private static func withLoginKeychain<T>(_ path: String, _ operation: (SecKeychain) throws -> T) throws -> T {
        var keychain: SecKeychain?
        let status = path.withCString { SecKeychainOpen($0, &keychain) }
        guard status == errSecSuccess, let keychain else { throw refusal(status) }
        return try operation(keychain)
    }

    static func refusal(_ status: OSStatus) -> AuthorityRefusal {
        switch status {
        case errSecItemNotFound: .missingKey
        case errSecUserCanceled, errSecAuthFailed: .cancelled
        case errSecInteractionNotAllowed: .interactionRequired
        default: .keychainFailure
        }
    }
}
