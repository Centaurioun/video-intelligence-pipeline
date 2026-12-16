import CryptoKit
import Darwin
import Foundation

private let targets = [
    "/usr/bin/codesign",
    "/usr/bin/shasum",
    "/bin/mkdir",
    "/usr/bin/hdiutil",
    "/usr/sbin/diskutil",
    "/usr/libexec/PlistBuddy",
    "/bin/df",
    "/usr/bin/stat",
]

private let perTargetLimit: UInt64 = 64 * 1024 * 1024
private let aggregateLimit: UInt64 = 256 * 1024 * 1024
private let targetDeadlineNs: UInt64 = 15_000_000_000
private let totalDeadlineNs: UInt64 = 120_000_000_000
private let startNs = DispatchTime.now().uptimeNanoseconds

private func elapsedNs() -> UInt64 { DispatchTime.now().uptimeNanoseconds &- startNs }

private func identity(_ value: stat) -> [String: Any] {
    [
        "device": UInt64(value.st_dev),
        "inode": UInt64(value.st_ino),
        "owner": UInt32(value.st_uid),
        "group": UInt32(value.st_gid),
        "mode": UInt32(value.st_mode),
        "size": value.st_size >= 0 ? UInt64(value.st_size) : 0,
        "mtimeSeconds": Int64(value.st_mtimespec.tv_sec),
        "mtimeNanoseconds": Int64(value.st_mtimespec.tv_nsec),
        "ctimeSeconds": Int64(value.st_ctimespec.tv_sec),
        "ctimeNanoseconds": Int64(value.st_ctimespec.tv_nsec),
    ]
}

private func sameIdentity(_ lhs: stat, _ rhs: stat) -> Bool {
    lhs.st_dev == rhs.st_dev && lhs.st_ino == rhs.st_ino && lhs.st_uid == rhs.st_uid &&
    lhs.st_gid == rhs.st_gid && lhs.st_mode == rhs.st_mode && lhs.st_size == rhs.st_size &&
    lhs.st_mtimespec.tv_sec == rhs.st_mtimespec.tv_sec && lhs.st_mtimespec.tv_nsec == rhs.st_mtimespec.tv_nsec &&
    lhs.st_ctimespec.tv_sec == rhs.st_ctimespec.tv_sec && lhs.st_ctimespec.tv_nsec == rhs.st_ctimespec.tv_nsec
}

private func literalLink(_ path: String) -> String? {
    var buffer = [CChar](repeating: 0, count: Int(PATH_MAX) + 1)
    let count = path.withCString { readlink($0, &buffer, buffer.count - 1) }
    guard count >= 0 else { return nil }
    return String(decoding: buffer.prefix(Int(count)).map { UInt8(bitPattern: $0) }, as: UTF8.self)
}

private func literalLinkAt(_ directoryFD: Int32, _ name: String) -> String? {
    var buffer = [CChar](repeating: 0, count: Int(PATH_MAX) + 1)
    let count = name.withCString { readlinkat(directoryFD, $0, &buffer, buffer.count - 1) }
    guard count >= 0 else { return nil }
    return String(decoding: buffer.prefix(Int(count)).map { UInt8(bitPattern: $0) }, as: UTF8.self)
}

private enum ComponentResult {
    case opened(targetFD: Int32, parentFD: Int32, before: stat)
    case blocked(String, String)
    case missing(String)
    case failed(String, Int32)
}

private func openExactTargetNoFollow(_ path: String) -> ComponentResult {
    let parts = path.split(separator: "/").map(String.init)
    guard let leaf = parts.last else { return .failed(path, EINVAL) }
    var directoryFD = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC)
    guard directoryFD >= 0 else { return .failed("/", errno) }
    for component in parts.dropLast() {
        var observed = stat()
        let result = component.withCString { fstatat(directoryFD, $0, &observed, AT_SYMLINK_NOFOLLOW) }
        guard result == 0 else {
            let code = errno
            _ = close(directoryFD)
            return code == ENOENT ? .missing("/" + component) : .failed("/" + component, code)
        }
        if (observed.st_mode & S_IFMT) == S_IFLNK {
            let target = literalLinkAt(directoryFD, component) ?? "READLINK_FAILED"
            _ = close(directoryFD)
            return .blocked("/" + component, target)
        }
        guard (observed.st_mode & S_IFMT) == S_IFDIR else {
            _ = close(directoryFD)
            return .failed("/" + component, ENOTDIR)
        }
        let nextFD = component.withCString { openat(directoryFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        guard nextFD >= 0 else {
            let code = errno
            _ = close(directoryFD)
            return .failed("/" + component, code)
        }
        var openedDirectory = stat()
        guard fstat(nextFD, &openedDirectory) == 0, sameIdentity(observed, openedDirectory) else {
            let code = errno == 0 ? EIO : errno
            _ = close(nextFD)
            _ = close(directoryFD)
            return .failed("/" + component, code)
        }
        _ = close(directoryFD)
        directoryFD = nextFD
    }

    var observed = stat()
    let result = leaf.withCString { fstatat(directoryFD, $0, &observed, AT_SYMLINK_NOFOLLOW) }
    guard result == 0 else {
        let code = errno
        _ = close(directoryFD)
        return code == ENOENT ? .missing(path) : .failed(path, code)
    }
    if (observed.st_mode & S_IFMT) == S_IFLNK {
        let target = literalLinkAt(directoryFD, leaf) ?? "READLINK_FAILED"
        _ = close(directoryFD)
        return .blocked(path, target)
    }
    let targetFD = leaf.withCString { openat(directoryFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC) }
    guard targetFD >= 0 else {
        let code = errno
        _ = close(directoryFD)
        return .failed(path, code)
    }
    var opened = stat()
    guard fstat(targetFD, &opened) == 0, sameIdentity(observed, opened) else {
        let code = errno == 0 ? EIO : errno
        _ = close(targetFD)
        _ = close(directoryFD)
        return .failed(path, code)
    }
    return .opened(targetFD: targetFD, parentFD: directoryFD, before: opened)
}

private func format(_ bytes: [UInt8]) -> String {
    guard bytes.count >= 4 else { return "UNKNOWN" }
    let magic = Array(bytes.prefix(4))
    switch magic {
    case [0xFE, 0xED, 0xFA, 0xCE], [0xCE, 0xFA, 0xED, 0xFE],
         [0xFE, 0xED, 0xFA, 0xCF], [0xCF, 0xFA, 0xED, 0xFE]: return "MACH_O"
    case [0xCA, 0xFE, 0xBA, 0xBE], [0xBE, 0xBA, 0xFE, 0xCA]: return "FAT_MACH_O"
    case [0x7F, 0x45, 0x4C, 0x46]: return "ELF"
    case [0x23, 0x21, 0x2F, 0x62]: return "SCRIPT_SHEBANG"
    default: return "UNKNOWN"
    }
}

private func inspect(_ path: String, aggregateBytes: inout UInt64) -> [String: Any] {
    let began = elapsedNs()
    guard began < totalDeadlineNs else { return ["path": path, "status": "TOTAL_DEADLINE_REACHED"] }
    let component = openExactTargetNoFollow(path)
    let fd: Int32
    let parentFD: Int32
    let before: stat
    switch component {
    case .blocked(let linkPath, let target):
        return ["path": path, "status": "BLOCKED_PENDING_EXACT_TARGET_AUTHORITY", "symlinkPath": linkPath, "literalTarget": target]
    case .missing(let missing):
        return ["path": path, "status": "NOT_FOUND", "missingComponent": missing]
    case .failed(let failed, let code):
        return ["path": path, "status": "PATH_CHECK_FAILED", "component": failed, "errno": Int(code)]
    case .opened(let targetFD, let containingFD, let value):
        fd = targetFD
        parentFD = containingFD
        before = value
    }
    defer { _ = close(fd); _ = close(parentFD) }
    guard (before.st_mode & S_IFMT) == S_IFREG else {
        return ["path": path, "status": "NOT_REGULAR_FILE", "before": identity(before)]
    }
    guard before.st_size >= 0, UInt64(before.st_size) <= perTargetLimit else {
        return ["path": path, "status": "PER_TARGET_SIZE_LIMIT", "before": identity(before), "limitBytes": perTargetLimit]
    }
    guard aggregateBytes <= aggregateLimit, UInt64(before.st_size) <= aggregateLimit - aggregateBytes else {
        return ["path": path, "status": "AGGREGATE_SIZE_LIMIT", "before": identity(before), "aggregateBytesBefore": aggregateBytes]
    }

    var openedBefore = stat()
    guard fstat(fd, &openedBefore) == 0 else { return ["path": path, "status": "FSTAT_BEFORE_FAILED", "errno": Int(errno)] }
    guard sameIdentity(before, openedBefore), (openedBefore.st_mode & S_IFMT) == S_IFREG else {
        return ["path": path, "status": "IDENTITY_MISMATCH_BEFORE_READ", "pathBefore": identity(before), "fdBefore": identity(openedBefore)]
    }

    var hasher = SHA256()
    var count: UInt64 = 0
    var prefix: [UInt8] = []
    var buffer = [UInt8](repeating: 0, count: 64 * 1024)
    while true {
        let used = buffer.withUnsafeMutableBytes { raw in read(fd, raw.baseAddress, raw.count) }
        if used == 0 { break }
        if used < 0 {
            if errno == EINTR { continue }
            return ["path": path, "status": "READ_FAILED", "errno": Int(errno), "bytesRead": count]
        }
        let amount = UInt64(used)
        guard count <= perTargetLimit, amount <= perTargetLimit - count,
              aggregateBytes <= aggregateLimit, amount <= aggregateLimit - aggregateBytes else {
            return ["path": path, "status": "BYTE_LIMIT_REACHED", "bytesRead": count]
        }
        if elapsedNs() - began >= targetDeadlineNs || elapsedNs() >= totalDeadlineNs {
            return ["path": path, "status": "COOPERATIVE_DEADLINE_REACHED", "bytesRead": count]
        }
        hasher.update(data: Data(buffer.prefix(used)))
        if prefix.count < 8 { prefix.append(contentsOf: buffer.prefix(min(used, 8 - prefix.count))) }
        count += amount
        aggregateBytes += amount
    }

    var openedAfter = stat()
    guard fstat(fd, &openedAfter) == 0 else { return ["path": path, "status": "FSTAT_AFTER_FAILED", "errno": Int(errno)] }
    var pathAfter = stat()
    guard leafName(path).withCString({ fstatat(parentFD, $0, &pathAfter, AT_SYMLINK_NOFOLLOW) }) == 0 else {
        return ["path": path, "status": "PATH_AFTER_READ_UNAVAILABLE", "fdBefore": identity(openedBefore), "fdAfter": identity(openedAfter)]
    }
    guard sameIdentity(openedBefore, openedAfter), sameIdentity(openedAfter, pathAfter), count == UInt64(openedAfter.st_size) else {
        return ["path": path, "status": "IDENTITY_CHANGED_DURING_READ", "fdBefore": identity(openedBefore), "fdAfter": identity(openedAfter), "pathAfter": identity(pathAfter), "bytesRead": count]
    }
    let isScript = prefix.starts(with: [0x23, 0x21])
    return [
        "path": path,
        "status": "VERIFIED_STATIC_IDENTITY",
        "before": identity(openedBefore),
        "after": identity(openedAfter),
        "bytesHashed": count,
        "sha256": hasher.finalize().map { String(format: "%02x", $0) }.joined(),
        "staticFormat": format(prefix),
        "script": isScript,
        "interpreterInspected": false,
        "elapsedNanoseconds": elapsedNs() - began,
    ]
}

private func leafName(_ path: String) -> String { path.split(separator: "/").last.map(String.init) ?? "" }

var aggregateBytes: UInt64 = 0
var results: [[String: Any]] = []
for path in targets {
    results.append(inspect(path, aggregateBytes: &aggregateBytes))
    if elapsedNs() >= totalDeadlineNs {
        for remaining in targets.dropFirst(results.count) {
            results.append(["path": remaining, "status": "TOTAL_DEADLINE_REACHED"])
        }
        break
    }
}
let document: [String: Any] = [
    "schema": "vip.rul160.static-tool-identities.v1",
    "attemptedAt": ISO8601DateFormatter().string(from: Date()),
    "elapsedNanoseconds": elapsedNs(),
    "deadlineEnforcement": "cooperative_monotonic_checks; no independent hard timeout",
    "perTargetLimitBytes": perTargetLimit,
    "aggregateLimitBytes": aggregateLimit,
    "aggregateBytesHashed": aggregateBytes,
    "results": results,
]
let data = try JSONSerialization.data(withJSONObject: document, options: [.prettyPrinted, .sortedKeys])
FileHandle.standardOutput.write(data)
FileHandle.standardOutput.write(Data([0x0A]))
