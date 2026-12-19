import Darwin
import Foundation
import Security

struct OwnerKeyPinPathFact: Equatable {
    let isDirectory: Bool
    let isRegularFile: Bool
    let isSymlink: Bool
    let ownerUID: UInt32
    let mode: UInt16
    let hasExtendedACL: Bool
}

struct OwnerKeyPinReadSnapshot {
    let data: Data
    let pathEntries: [OwnerKeyPinPathFact]
    let stableIdentity: Bool
}

protocol OwnerKeyPinReader {
    func readFixedOwnerKeyPin() throws -> OwnerKeyPinReadSnapshot
}

enum OwnerKeyPinError: Error, Equatable {
    case unavailable
    case unsafe
    case malformed
}

struct OwnerKeyPin: Equatable {
    static let schema = "vip.source_authority.owner_key_pin.v1"
    static let maximumBytes = 1_024

    let schemaID: String
    let keyReference: String
    let fingerprintSHA256: String

    static func load() throws -> OwnerKeyPin {
        try load(reader: DarwinOwnerKeyPinReader())
    }

    static func load(reader: any OwnerKeyPinReader) throws -> OwnerKeyPin {
        let snapshot: OwnerKeyPinReadSnapshot
        do {
            snapshot = try reader.readFixedOwnerKeyPin()
        } catch {
            throw OwnerKeyPinError.unavailable
        }

        guard snapshot.stableIdentity,
              !snapshot.data.isEmpty,
              snapshot.data.count <= maximumBytes,
              snapshot.pathEntries.count == 6 else {
            throw OwnerKeyPinError.unsafe
        }
        for (index, fact) in snapshot.pathEntries.enumerated() {
            let isLast = index == snapshot.pathEntries.count - 1
            guard !fact.isSymlink,
                  fact.ownerUID == 0,
                  fact.mode & 0o022 == 0,
                  !fact.hasExtendedACL,
                  isLast ? fact.isRegularFile && !fact.isDirectory : fact.isDirectory && !fact.isRegularFile else {
                throw OwnerKeyPinError.unsafe
            }
        }
        return try decodeCanonical(snapshot.data)
    }

    func matches(keyReference: String, payloadIssuerFingerprint: String) -> Bool {
        self.keyReference == keyReference && fingerprintSHA256 == payloadIssuerFingerprint
    }

    private static func decodeCanonical(_ data: Data) throws -> OwnerKeyPin {
        guard let object = try? JSONSerialization.jsonObject(with: data),
              let fields = object as? [String: Any],
              Set(fields.keys) == ["schema_id", "key_ref", "fingerprint_sha256"],
              let schemaID = fields["schema_id"] as? String,
              let keyReference = fields["key_ref"] as? String,
              let fingerprint = fields["fingerprint_sha256"] as? String,
              schemaID == schema,
              isValidKeyReference(keyReference),
              isValidFingerprint(fingerprint),
              let canonical = try? JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys, .withoutEscapingSlashes]),
              canonical == data else {
            throw OwnerKeyPinError.malformed
        }
        return OwnerKeyPin(schemaID: schemaID, keyReference: keyReference, fingerprintSHA256: fingerprint)
    }

    private static func isValidKeyReference(_ value: String) -> Bool {
        let prefix = "vip.source-authority.owner."
        guard value.hasPrefix(prefix) else { return false }
        let uuid = String(value.dropFirst(prefix.count))
        guard let parsed = UUID(uuidString: uuid) else { return false }
        return parsed.uuidString.lowercased() == uuid
    }

    private static func isValidFingerprint(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}

private struct DarwinOwnerKeyPinReader: OwnerKeyPinReader {
    private static let directoryNames = ["Library", "Application Support", "Centaurioun", "VIP"]
    private static let fileName = "owner-key-pin.json"

    func readFixedOwnerKeyPin() throws -> OwnerKeyPinReadSnapshot {
        var descriptors: [Int32] = []
        defer { descriptors.forEach { _ = close($0) } }

        let root = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard root >= 0 else { throw OwnerKeyPinError.unavailable }
        descriptors.append(root)

        var parent = root
        for name in Self.directoryNames {
            let child = openat(parent, name, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
            guard child >= 0 else { throw OwnerKeyPinError.unavailable }
            descriptors.append(child)
            parent = child
        }

        let file = openat(parent, Self.fileName, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)
        guard file >= 0 else { throw OwnerKeyPinError.unavailable }
        descriptors.append(file)

        let before = try descriptors.map(inspect)
        guard before.allSatisfy({ $0.fact.ownerUID == 0 && $0.fact.mode & 0o022 == 0 && !$0.fact.hasExtendedACL }),
              before.dropLast().allSatisfy({ $0.fact.isDirectory }),
              before.last?.fact.isRegularFile == true,
              let expectedSize = before.last.map({ Int($0.fileSize) }),
              expectedSize > 0,
              expectedSize <= OwnerKeyPin.maximumBytes else {
            throw OwnerKeyPinError.unsafe
        }

        let data = try readBounded(file, expectedSize: expectedSize)
        let after = try descriptors.map(inspect)
        let stable = before == after && data.count == expectedSize
        return OwnerKeyPinReadSnapshot(data: data, pathEntries: after.map(\.fact), stableIdentity: stable)
    }

    private func inspect(_ descriptor: Int32) throws -> EntryState {
        var status = stat()
        guard fstat(descriptor, &status) == 0 else { throw OwnerKeyPinError.unavailable }
        let type = status.st_mode & mode_t(S_IFMT)
        let acl = acl_get_fd_np(descriptor, ACL_TYPE_EXTENDED)
        var hasACL = false
        if let acl {
            defer { acl_free(UnsafeMutableRawPointer(acl)) }
            var entry: acl_entry_t?
            if acl_get_entry(acl, 0, &entry) == 0 {
                hasACL = true
            } else if errno != ENOENT {
                throw OwnerKeyPinError.unsafe
            }
        } else if errno != ENOENT {
            throw OwnerKeyPinError.unsafe
        }
        let fact = OwnerKeyPinPathFact(
            isDirectory: type == mode_t(S_IFDIR),
            isRegularFile: type == mode_t(S_IFREG),
            isSymlink: type == mode_t(S_IFLNK),
            ownerUID: UInt32(status.st_uid),
            mode: UInt16(status.st_mode & 0o7777),
            hasExtendedACL: hasACL
        )
        return EntryState(
            fact: fact,
            device: UInt64(status.st_dev),
            inode: UInt64(status.st_ino),
            fileSize: Int64(status.st_size),
            modifiedSeconds: Int64(status.st_mtimespec.tv_sec),
            modifiedNanoseconds: Int64(status.st_mtimespec.tv_nsec),
            changedSeconds: Int64(status.st_ctimespec.tv_sec),
            changedNanoseconds: Int64(status.st_ctimespec.tv_nsec)
        )
    }

    private func readBounded(_ descriptor: Int32, expectedSize: Int) throws -> Data {
        var data = Data()
        data.reserveCapacity(expectedSize)
        var buffer = [UInt8](repeating: 0, count: min(OwnerKeyPin.maximumBytes + 1, 1_025))
        while true {
            let count = read(descriptor, &buffer, buffer.count)
            if count == 0 { break }
            if count < 0 {
                if errno == EINTR { continue }
                throw OwnerKeyPinError.unavailable
            }
            guard data.count + count <= OwnerKeyPin.maximumBytes else { throw OwnerKeyPinError.unsafe }
            data.append(contentsOf: buffer.prefix(count))
        }
        guard data.count == expectedSize else { throw OwnerKeyPinError.unsafe }
        return data
    }

    private struct EntryState: Equatable {
        let fact: OwnerKeyPinPathFact
        let device: UInt64
        let inode: UInt64
        let fileSize: Int64
        let modifiedSeconds: Int64
        let modifiedNanoseconds: Int64
        let changedSeconds: Int64
        let changedNanoseconds: Int64
    }
}
