import Foundation
import Darwin
import CryptoKit

/// RUL-160 static content commitments used by a future read-only Stage 2
/// preflight. These values do not assert Apple provenance or safe execution.
enum Stage2SystemToolBaseline {
    struct Commitment: Equatable {
        let path: String
        let size: UInt64
        let sha256: String
        let format: String
        let owner: UInt32 = 0
        let group: UInt32 = 0
        let mode: UInt16 = 0o100755
    }

    static let ordered: [Commitment] = [
        .init(path: "/usr/bin/codesign", size: 973_408, sha256: "d517c9be608ffd266ec106c685e880cda71abc94001450e36d2476016406dd1e", format: "FAT_MACH_O"),
        .init(path: "/usr/bin/shasum", size: 9_979, sha256: "0812595f981a26f813d98dc380af14d4af427626c9339eda29eb849ae13de1e3", format: "SCRIPT_SHEBANG"),
        .init(path: "/bin/mkdir", size: 166_816, sha256: "66709e3c4d94672a1599c16696714744dd56beabf76aa498de0c2f7b87e6736e", format: "FAT_MACH_O"),
        .init(path: "/usr/bin/hdiutil", size: 763_552, sha256: "82b49498870a824e8dcbddee86ee8f321a0b5d3577d5e171f94c357892e555ff", format: "FAT_MACH_O"),
        .init(path: "/usr/sbin/diskutil", size: 2_971_200, sha256: "81c90e225c6c28f812d2f2563be7fefa630266b592ca2fe02fe590fd67fca5ac", format: "FAT_MACH_O"),
        .init(path: "/usr/libexec/PlistBuddy", size: 239_088, sha256: "a0c4bd88dd6a4e9d1f4693a5aa4123d595fe396a6d871d5a29790a829f1831d3", format: "FAT_MACH_O"),
        .init(path: "/bin/df", size: 184_496, sha256: "eb5b6b85a37afa7b201baada03cc6b4173bbdcdd07e4fae586dfd6841ea2f1db", format: "FAT_MACH_O"),
        .init(path: "/usr/bin/stat", size: 184_112, sha256: "2dc55748b64cf63d2452300bcf2cd3fc337425e76c76f8c484212026840d5a3c", format: "FAT_MACH_O"),
    ]

    static func commitment(for path: String) -> Commitment? { ordered.first { $0.path == path } }
}

struct Stage2ObservedToolIdentity: Equatable {
    let path: String
    let device: UInt64
    let inode: UInt64
    let owner: UInt32
    let group: UInt32
    let mode: UInt16
    let size: UInt64
    let sha256: String
    let format: String
    let beforeAfterSame: Bool
    let matchesBaseline: Bool
}

enum Stage2ToolIdentityError: Error, Equatable {
    case invalidTarget
    case redirected(path: String, literalTarget: String)
    case pathFailure(path: String, code: Int32)
    case notRegularFile(String)
    case sizeLimit(String)
    case timeLimit(String)
    case changedDuringRead(String)
}

/// The only inspection entrypoint walks the frozen eight-path list. It opens
/// each directory component relative to a no-follow descriptor, rejects all
/// links, hashes regular-file descriptors with CryptoKit, and compares both
/// descriptor and directory-entry identity after reading. It must run only as
/// part of a separately authorized operational preflight; RUL-161 does not
/// invoke it.
enum Stage2SystemToolInspector {
    static func inspectBaseline(clock: MonotonicClock = SystemMonotonicClock()) throws -> [Stage2ObservedToolIdentity] {
        let start = clock.now
        var total: UInt64 = 0
        var results: [Stage2ObservedToolIdentity] = []
        for commitment in Stage2SystemToolBaseline.ordered {
            guard clock.now >= start, clock.now - start < 120_000_000_000 else { throw Stage2ToolIdentityError.timeLimit(commitment.path) }
            results.append(try inspect(commitment, start: start, totalBytes: &total, clock: clock))
        }
        return results
    }

    private static func inspect(_ expected: Stage2SystemToolBaseline.Commitment,
                                start: UInt64, totalBytes: inout UInt64,
                                clock: MonotonicClock) throws -> Stage2ObservedToolIdentity {
        let targetStart = clock.now
        let components = expected.path.split(separator: "/").map(String.init)
        guard expected.path.hasPrefix("/"), components.count >= 2 else { throw Stage2ToolIdentityError.invalidTarget }
        var directory = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard directory >= 0 else { throw Stage2ToolIdentityError.pathFailure(path: "/", code: errno) }
        defer { close(directory) }

        for component in components.dropLast() {
            var before = stat()
            let inspected = component.withCString { fstatat(directory, $0, &before, AT_SYMLINK_NOFOLLOW) }
            guard inspected == 0 else { throw Stage2ToolIdentityError.pathFailure(path: "/" + component, code: errno) }
            guard (before.st_mode & S_IFMT) != S_IFLNK else {
                throw Stage2ToolIdentityError.redirected(path: "/" + component, literalTarget: readlinkAt(directory, component) ?? "READLINK_FAILED")
            }
            guard (before.st_mode & S_IFMT) == S_IFDIR else { throw Stage2ToolIdentityError.pathFailure(path: "/" + component, code: ENOTDIR) }
            let next = component.withCString { openat(directory, $0, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW) }
            guard next >= 0 else { throw Stage2ToolIdentityError.pathFailure(path: "/" + component, code: errno) }
            var after = stat()
            guard fstat(next, &after) == 0, sameFile(before, after) else {
                let code = errno == 0 ? ESTALE : errno
                close(next)
                throw Stage2ToolIdentityError.pathFailure(path: "/" + component, code: code)
            }
            close(directory)
            directory = next
        }

        let leaf = components.last!
        var pathBefore = stat()
        guard leaf.withCString({ fstatat(directory, $0, &pathBefore, AT_SYMLINK_NOFOLLOW) }) == 0 else {
            throw Stage2ToolIdentityError.pathFailure(path: expected.path, code: errno)
        }
        guard (pathBefore.st_mode & S_IFMT) != S_IFLNK else {
            throw Stage2ToolIdentityError.redirected(path: expected.path, literalTarget: readlinkAt(directory, leaf) ?? "READLINK_FAILED")
        }
        guard (pathBefore.st_mode & S_IFMT) == S_IFREG else { throw Stage2ToolIdentityError.notRegularFile(expected.path) }
        guard pathBefore.st_size >= 0, UInt64(pathBefore.st_size) <= 64 * 1024 * 1024,
              totalBytes <= 256 * 1024 * 1024,
              UInt64(pathBefore.st_size) <= 256 * 1024 * 1024 - totalBytes else {
            throw Stage2ToolIdentityError.sizeLimit(expected.path)
        }

        let fd = leaf.withCString { openat(directory, $0, O_RDONLY | O_CLOEXEC | O_NOFOLLOW) }
        guard fd >= 0 else { throw Stage2ToolIdentityError.pathFailure(path: expected.path, code: errno) }
        defer { close(fd) }
        var before = stat()
        guard fstat(fd, &before) == 0, sameFile(pathBefore, before) else { throw Stage2ToolIdentityError.changedDuringRead(expected.path) }
        var hasher = SHA256()
        var prefix: [UInt8] = []
        var bytes: UInt64 = 0
        var buffer = [UInt8](repeating: 0, count: 64 * 1024)
        while true {
            let count = buffer.withUnsafeMutableBytes { read(fd, $0.baseAddress, $0.count) }
            if count == 0 { break }
            guard count > 0 else { throw Stage2ToolIdentityError.pathFailure(path: expected.path, code: errno) }
            let n = UInt64(count)
            guard bytes <= 64 * 1024 * 1024 - n, totalBytes <= 256 * 1024 * 1024 - n else {
                throw Stage2ToolIdentityError.sizeLimit(expected.path)
            }
            guard clock.now >= targetStart, clock.now - targetStart < 15_000_000_000,
                  clock.now >= start, clock.now - start < 120_000_000_000 else {
                throw Stage2ToolIdentityError.timeLimit(expected.path)
            }
            hasher.update(data: Data(buffer.prefix(count)))
            if prefix.count < 8 { prefix.append(contentsOf: buffer.prefix(min(count, 8 - prefix.count))) }
            bytes += n
            totalBytes += n
        }
        var after = stat()
        var pathAfter = stat()
        guard fstat(fd, &after) == 0,
              leaf.withCString({ fstatat(directory, $0, &pathAfter, AT_SYMLINK_NOFOLLOW) }) == 0,
              sameFile(before, after), sameFile(after, pathAfter), bytes == UInt64(after.st_size) else {
            throw Stage2ToolIdentityError.changedDuringRead(expected.path)
        }
        let digest = hasher.finalize().map { String(format: "%02x", $0) }.joined()
        let format = staticFormat(prefix)
        let matches = bytes == expected.size && digest == expected.sha256 && format == expected.format &&
            after.st_uid == expected.owner && after.st_gid == expected.group && UInt16(after.st_mode) == expected.mode
        return Stage2ObservedToolIdentity(path: expected.path, device: UInt64(after.st_dev), inode: UInt64(after.st_ino),
            owner: after.st_uid, group: after.st_gid, mode: UInt16(after.st_mode), size: bytes, sha256: digest,
            format: format, beforeAfterSame: true, matchesBaseline: matches)
    }

    private static func sameFile(_ lhs: stat, _ rhs: stat) -> Bool {
        lhs.st_dev == rhs.st_dev && lhs.st_ino == rhs.st_ino && lhs.st_mode == rhs.st_mode &&
        lhs.st_uid == rhs.st_uid && lhs.st_gid == rhs.st_gid && lhs.st_size == rhs.st_size &&
        lhs.st_mtimespec.tv_sec == rhs.st_mtimespec.tv_sec && lhs.st_mtimespec.tv_nsec == rhs.st_mtimespec.tv_nsec &&
        lhs.st_ctimespec.tv_sec == rhs.st_ctimespec.tv_sec && lhs.st_ctimespec.tv_nsec == rhs.st_ctimespec.tv_nsec
    }

    private static func readlinkAt(_ directory: Int32, _ component: String) -> String? {
        var bytes = [CChar](repeating: 0, count: Int(PATH_MAX))
        let count = component.withCString { readlinkat(directory, $0, &bytes, bytes.count) }
        guard count >= 0 else { return nil }
        return String(decoding: bytes.prefix(count).map { UInt8(bitPattern: $0) }, as: UTF8.self)
    }

    private static func staticFormat(_ bytes: [UInt8]) -> String {
        guard bytes.count >= 4 else { return "UNKNOWN" }
        switch Array(bytes.prefix(4)) {
        case [0xFE, 0xED, 0xFA, 0xCE], [0xCE, 0xFA, 0xED, 0xFE], [0xFE, 0xED, 0xFA, 0xCF], [0xCF, 0xFA, 0xED, 0xFE]: return "MACH_O"
        case [0xCA, 0xFE, 0xBA, 0xBE], [0xBE, 0xBA, 0xFE, 0xCA]: return "FAT_MACH_O"
        case [0x23, 0x21, 0x2F, 0x62]: return "SCRIPT_SHEBANG"
        default: return "UNKNOWN"
        }
    }
}
