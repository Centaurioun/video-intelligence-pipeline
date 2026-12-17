import Foundation
import Darwin
import CryptoKit

/// Captures identity from descriptor-opened, no-follow paths. Callers supply
/// only the four frozen sentinel paths; this adapter does not create them.
public enum Stage2NoFollowSentinelIdentityCapture {
    public static func capture(paths: [String]) throws -> [Stage2EvidenceAssertion] {
        guard paths.count == 4, Set(paths).count == 4 else { throw HarnessError.invalidArtifact }
        var records: [(path: String, device: UInt64, inode: UInt64, kind: String, size: UInt64, sha: String?)] = []
        for (index, path) in paths.enumerated() {
            let expectDirectory = index == 0 || index == 2
            let fd = try openNoFollow(path: path, directory: expectDirectory)
            defer { _ = Darwin.close(fd) }
            var info = stat()
            guard Darwin.fstat(fd, &info) == 0,
                  (info.st_mode & S_IFMT) == (expectDirectory ? S_IFDIR : S_IFREG) else { throw HarnessError.invalidArtifact }
            let device = UInt64(info.st_dev)
            let inode = UInt64(info.st_ino)
            if expectDirectory {
                records.append((path, device, inode, "directory", 0, nil))
            } else {
                var byte = [UInt8](repeating: 0, count: 2)
                let count = Darwin.read(fd, &byte, byte.count)
                var after = stat()
                guard count == 1, byte[0] == 0x56, Darwin.fstat(fd, &after) == 0,
                      after.st_dev == info.st_dev, after.st_ino == info.st_ino,
                      after.st_size == 1 else { throw HarnessError.invalidArtifact }
                let digest = SHA256.hash(data: Data([0x56])).map { String(format: "%02x", $0) }.joined()
                records.append((path, device, inode, "regularFile", 1, digest))
            }
        }
        guard Set(records.map(\.path)).count == 4,
              Set(records.map { "\($0.device):\($0.inode)" }).count == 4 else { throw HarnessError.invalidArtifact }
        let prefixes = ["userSentinelParent", "userSentinel", "tmpSentinelParent", "tmpSentinel"]
        return records.enumerated().flatMap { index, item in
            [
                Stage2EvidenceAssertion(outputID: prefixes[index] + ".device",
                    value: .filesystemIdentity(path: item.path, device: item.device, inode: item.inode, kind: item.kind, size: item.size, sha256: item.sha), classification: .measured),
                Stage2EvidenceAssertion(outputID: prefixes[index] + ".inode",
                    value: .filesystemIdentity(path: item.path, device: item.device, inode: item.inode, kind: item.kind, size: item.size, sha256: item.sha), classification: .measured),
            ]
        }
    }

    static func openNoFollow(path: String, directory: Bool) throws -> Int32 {
        guard path.hasPrefix("/"), !path.contains("//"), !path.split(separator: "/").contains("."),
              !path.split(separator: "/").contains("..") else { throw HarnessError.unsafePath }
        var current = Darwin.open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard current >= 0 else { throw HarnessError.invalidArtifact }
        let components = path.split(separator: "/").map(String.init)
        guard !components.isEmpty else { _ = Darwin.close(current); throw HarnessError.unsafePath }
        for (index, component) in components.enumerated() {
            let final = index == components.count - 1
            let flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW |
                (final ? (directory ? O_DIRECTORY : O_NONBLOCK) : O_DIRECTORY)
            let next = component.withCString { Darwin.openat(current, $0, flags) }
            _ = Darwin.close(current)
            guard next >= 0 else { throw HarnessError.invalidArtifact }
            current = next
        }
        return current
    }
}
