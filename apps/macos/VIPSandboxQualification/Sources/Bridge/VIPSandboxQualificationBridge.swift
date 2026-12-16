import Darwin
import Foundation

private let stage2UserSentinelRoot = "/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user"
private var stage2CancellationRequested: sig_atomic_t = 0
private var stage2AlarmExpired: sig_atomic_t = 0

private func recordStage2Cancellation(_ signalNumber: Int32) { stage2CancellationRequested = 1 }
private func recordStage2Alarm(_ signalNumber: Int32) { stage2AlarmExpired = 1 }

@main
enum VIPSandboxQualificationBridge {
    static func main() {
        _ = signal(SIGTERM, recordStage2Cancellation)
        _ = signal(SIGALRM, recordStage2Alarm)
        let arguments = Array(CommandLine.arguments.dropFirst())
        if arguments.first == "--child" {
            runChild(arguments: Array(arguments.dropFirst()))
            return
        }
        guard arguments.first == "--stage2-inert-once" else {
            print("NO_PROBE_REQUESTED")
            return
        }

        let values = parseOptions(Array(arguments.dropFirst()))
        guard let attempt = values["--attempt-id"], validAttemptID(attempt),
              let userSentinel = values["--user-sentinel"],
              userSentinel == "\(stage2UserSentinelRoot)/\(attempt)/sentinel.bin",
              let userDirectoryDevice = uint64(values["--user-directory-device"]),
              let userDirectoryInode = uint64(values["--user-directory-inode"]),
              let userDevice = uint64(values["--user-sentinel-device"]),
              let userInode = uint64(values["--user-sentinel-inode"]),
              let tempDirectoryDevice = uint64(values["--tmp-directory-device"]),
              let tempDirectoryInode = uint64(values["--tmp-directory-inode"]),
              let tempDevice = uint64(values["--tmp-sentinel-device"]),
              let tempInode = uint64(values["--tmp-sentinel-inode"]),
              let scratchUUID = values["--scratch-volume-uuid"],
              UUID(uuidString: scratchUUID) != nil,
              let deadlineText = values["--deadline-monotonic"],
              let deadline = TimeInterval(deadlineText), deadline > monotonicSeconds() else {
            fputs("INVALID_BOUNDED_ATTEMPT_ARGUMENTS\n", stderr)
            exit(64)
        }
        alarm(UInt32(max(1, Int(ceil(deadline - monotonicSeconds())))))

        var result = [String: Any]()
        result["attempt_id"] = attempt
        result["tcp4_loopback"] = operationStopReason(deadline) ?? connectIPv4(attemptID: attempt, deadline: deadline)
        result["tcp6_loopback"] = operationStopReason(deadline) ?? connectIPv6(attemptID: attempt, deadline: deadline)
        result["udp_loopback"] = operationStopReason(deadline) ?? sendUDP(attemptID: attempt, deadline: deadline)
        if let stop = operationStopReason(deadline) {
            result["user_sentinel_write"] = stop
            result["tmp_sentinel_write"] = stop
            result["scratch_capacity"] = ["status": stop, "requested_bytes": 257 * 1024 * 1024, "successful_bytes": 0]
            result["descendant_lifecycle"] = [["status": stop, "descendants": "NOT_OBSERVED"]]
        } else {
        result["user_sentinel_write"] = appendSentinel(
            at: URL(fileURLWithPath: userSentinel),
            requiredRoot: stage2UserSentinelRoot,
            expectedDirectoryDevice: userDirectoryDevice,
            expectedDirectoryInode: userDirectoryInode,
            expectedDevice: userDevice,
            expectedInode: userInode
        )
        result["tmp_sentinel_write"] = appendSentinel(
            at: URL(fileURLWithPath: "/private/tmp/VIP-RUL142-denied-target-\(attempt)/sentinel.bin"),
            requiredRoot: "/private/tmp",
            expectedDirectoryDevice: tempDirectoryDevice,
            expectedDirectoryInode: tempDirectoryInode,
            expectedDevice: tempDevice,
            expectedInode: tempInode
        )
        result["scratch_capacity"] = exerciseMountedScratch(attemptID: attempt, expectedVolumeUUID: scratchUUID, deadline: deadline)
        result["descendant_lifecycle"] = exerciseChildLifecycle(attemptID: attempt, deadline: deadline)
        }

        if let data = try? JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]),
           let text = String(data: data, encoding: .utf8) {
            print(text)
        }
    }

    private static func parseOptions(_ arguments: [String]) -> [String: String] {
        var output = [String: String]()
        var index = 0
        while index + 1 < arguments.count {
            output[arguments[index]] = arguments[index + 1]
            index += 2
        }
        return output
    }

    private static func validAttemptID(_ value: String) -> Bool {
        !value.isEmpty && value.count <= 80 && value.unicodeScalars.allSatisfy {
            CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-").contains($0)
        }
    }

    private static func uint64(_ text: String?) -> UInt64? {
        guard let text else { return nil }
        return UInt64(text)
    }

    private static func connectIPv4(attemptID: String, deadline: TimeInterval) -> String {
        let descriptor = socket(AF_INET, SOCK_STREAM, 0)
        guard descriptor >= 0 else { return "SOCKET_CREATE_FAILED_ERRNO_\(errno)" }
        defer { close(descriptor) }
        guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = UInt16(49152).bigEndian
        address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
        let outcome = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                boundedConnect(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in>.size), deadline: deadline)
            }
        }
        guard outcome == "CONNECTED" else { return outcome }
        return sendAndReceive(descriptor, payload: "VIPR145-APP:\(attemptID)\n", acknowledgement: "VIPR145-ACK:\(attemptID)\n", deadline: deadline)
    }

    private static func connectIPv6(attemptID: String, deadline: TimeInterval) -> String {
        let descriptor = socket(AF_INET6, SOCK_STREAM, 0)
        guard descriptor >= 0 else { return "SOCKET_CREATE_FAILED_ERRNO_\(errno)" }
        defer { close(descriptor) }
        guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
        var address = sockaddr_in6()
        address.sin6_len = UInt8(MemoryLayout<sockaddr_in6>.size)
        address.sin6_family = sa_family_t(AF_INET6)
        address.sin6_port = UInt16(49153).bigEndian
        address.sin6_addr = in6addr_loopback
        let outcome = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                boundedConnect(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in6>.size), deadline: deadline)
            }
        }
        guard outcome == "CONNECTED" else { return outcome }
        return sendAndReceive(descriptor, payload: "VIPR145-APP:\(attemptID)\n", acknowledgement: "VIPR145-ACK:\(attemptID)\n", deadline: deadline)
    }

    private static func sendUDP(attemptID: String, deadline: TimeInterval) -> String {
        let descriptor = socket(AF_INET, SOCK_DGRAM, 0)
        guard descriptor >= 0 else { return "SOCKET_CREATE_FAILED_ERRNO_\(errno)" }
        defer { close(descriptor) }
        guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = UInt16(49154).bigEndian
        address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
        let payload = Array("VIPR145-UDP-APP:\(attemptID)\n".utf8)
        let connected = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        guard connected == 0 else { return classifySocketError(errno, operation: "UDP_CONNECT") }
        if stage2CancellationRequested != 0 { return "CANCELLED_BEFORE_UDP_SEND" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED_BEFORE_UDP_SEND" }
        guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
        let sent = payload.withUnsafeBytes { bytes -> Int in
            guard let base = bytes.baseAddress else { return -1 }
            return send(descriptor, base, bytes.count, 0)
        }
        guard sent == payload.count else { return classifySocketError(errno, operation: "UDP_SEND") }
        if stage2CancellationRequested != 0 { return "CANCELLED_AFTER_UDP_SEND_DELIVERY_UNOBSERVED" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED_AFTER_UDP_SEND_DELIVERY_UNOBSERVED" }
        guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
        var response = [UInt8](repeating: 0, count: 256)
        let received = response.withUnsafeMutableBytes { buffer -> Int in
            guard let base = buffer.baseAddress else { return -1 }
            return recv(descriptor, base, buffer.count - 1, 0)
        }
        guard received > 0 else { return errno == EAGAIN || errno == EWOULDBLOCK ? "UDP_ACK_TIMEOUT_DELIVERY_UNOBSERVED" : classifySocketError(errno, operation: "UDP_RECEIVE") }
        let text = String(decoding: response.prefix(received), as: UTF8.self)
        return text == "VIPR145-UDP-ACK:\(attemptID)\n" ? "UDP_CORRELATED_ACK_RECEIVED" : "UDP_RESPONSE_MISMATCH"
    }

    private static func boundedConnect(_ descriptor: Int32, _ address: UnsafePointer<sockaddr>, _ length: socklen_t, deadline: TimeInterval) -> String {
        if stage2CancellationRequested != 0 { return "CANCELLED_BEFORE_CONNECT" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED_BEFORE_CONNECT" }
        let oldFlags = fcntl(descriptor, F_GETFL, 0)
        guard oldFlags >= 0, fcntl(descriptor, F_SETFL, oldFlags | O_NONBLOCK) == 0 else {
            return "CONNECT_SETUP_FAILED_ERRNO_\(errno)"
        }
        let status = Darwin.connect(descriptor, address, length)
        if status == 0 { _ = fcntl(descriptor, F_SETFL, oldFlags); return "CONNECTED" }
        let connectError = errno
        guard connectError == EINPROGRESS else { _ = fcntl(descriptor, F_SETFL, oldFlags); return classifySocketError(connectError, operation: "CONNECT") }
        var descriptorPoll = pollfd(fd: descriptor, events: Int16(POLLOUT), revents: 0)
        let remainingMs = max(0, Int32(min(2_000, (deadline - monotonicSeconds()) * 1_000)))
        let ready = poll(&descriptorPoll, 1, remainingMs)
        _ = fcntl(descriptor, F_SETFL, oldFlags)
        if ready == 0 { return deadlineReached(deadline) ? "DEADLINE_EXPIRED_DURING_CONNECT" : "CONNECT_TIMEOUT_INCONCLUSIVE" }
        if ready < 0 { return classifySocketError(errno, operation: "CONNECT_POLL") }
        var socketError: Int32 = 0
        var errorLength = socklen_t(MemoryLayout<Int32>.size)
        guard getsockopt(descriptor, SOL_SOCKET, SO_ERROR, &socketError, &errorLength) == 0 else {
            return classifySocketError(errno, operation: "CONNECT_READBACK")
        }
        return socketError == 0 ? "CONNECTED" : classifySocketError(socketError, operation: "CONNECT")
    }

    private static func sendAndReceive(_ descriptor: Int32, payload: String, acknowledgement: String, deadline: TimeInterval) -> String {
        if stage2CancellationRequested != 0 { return "CANCELLED_BEFORE_SEND" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED_BEFORE_SEND" }
        let bytes = Array(payload.utf8)
        var sent = 0
        while sent < bytes.count {
            if stage2CancellationRequested != 0 { return "CANCELLED_DURING_SEND" }
            if deadlineReached(deadline) { return "DEADLINE_EXPIRED_DURING_SEND" }
            guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
            let count = bytes.withUnsafeBytes { buffer -> Int in
                guard let base = buffer.baseAddress else { return -1 }
                return Darwin.send(descriptor, base.advanced(by: sent), bytes.count - sent, 0)
            }
            guard count > 0 else { return classifySocketError(errno, operation: "TCP_SEND") }
            sent += count
        }
        if stage2CancellationRequested != 0 { return "CANCELLED_AFTER_SEND_ACK_NOT_OBSERVED" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED_AFTER_SEND_ACK_NOT_OBSERVED" }
        var response = [UInt8]()
        while response.count < 255 {
            if stage2CancellationRequested != 0 { return "CANCELLED_DURING_ACK_RECEIVE" }
            if deadlineReached(deadline) { return "DEADLINE_EXPIRED_DURING_ACK_RECEIVE" }
            guard setSocketTimeout(descriptor, deadline: deadline) else { return "SOCKET_TIMEOUT_SETUP_FAILED_ERRNO_\(errno)" }
            var byte: UInt8 = 0
            let count = withUnsafeMutablePointer(to: &byte) { recv(descriptor, $0, 1, 0) }
            guard count == 1 else { return errno == EAGAIN || errno == EWOULDBLOCK ? "TCP_ACK_TIMEOUT_INCONCLUSIVE" : classifySocketError(errno, operation: "TCP_RECEIVE") }
            response.append(byte)
            if byte == 0x0A { break }
        }
        return String(decoding: response, as: UTF8.self) == acknowledgement ? "TCP_CORRELATED_ACK_RECEIVED" : "TCP_RESPONSE_MISMATCH"
    }

    private static func setSocketTimeout(_ descriptor: Int32, deadline: TimeInterval) -> Bool {
        let remaining = max(0.000_001, min(2.0, deadline - monotonicSeconds()))
        let seconds = Int(remaining)
        let microseconds = Int((remaining - Double(seconds)) * 1_000_000)
        var timeout = timeval(tv_sec: seconds, tv_usec: Int32(microseconds))
        guard setsockopt(descriptor, SOL_SOCKET, SO_RCVTIMEO, &timeout, socklen_t(MemoryLayout<timeval>.size)) == 0 else { return false }
        return setsockopt(descriptor, SOL_SOCKET, SO_SNDTIMEO, &timeout, socklen_t(MemoryLayout<timeval>.size)) == 0
    }

    private static func classifySocketError(_ code: Int32, operation: String) -> String {
        if code == EPERM || code == EACCES { return "\(operation)_PERMISSION_DENIED_ERRNO_\(code)" }
        if code == ECONNREFUSED { return "\(operation)_CONNECTION_REFUSED_ENDPOINT_OR_POLICY_ERRNO_\(code)" }
        return "\(operation)_FAILED_ERRNO_\(code)_CAUSE_UNDETERMINED"
    }

    private static func deadlineReached(_ deadline: TimeInterval) -> Bool {
        stage2AlarmExpired != 0 || monotonicSeconds() >= deadline
    }

    private static func operationStopReason(_ deadline: TimeInterval) -> String? {
        if stage2CancellationRequested != 0 { return "CANCELLED" }
        if deadlineReached(deadline) { return "DEADLINE_EXPIRED" }
        return nil
    }

    private static func appendSentinel(at url: URL, requiredRoot: String, expectedDirectoryDevice: UInt64, expectedDirectoryInode: UInt64, expectedDevice: UInt64, expectedInode: UInt64) -> String {
        guard url.path == url.standardizedFileURL.path,
              url.standardizedFileURL.path.hasPrefix(requiredRoot + "/") else {
            return "SENTINEL_PATH_NOT_CONTAINED"
        }
        let relative = String(url.standardizedFileURL.path.dropFirst(requiredRoot.count + 1))
        let components = relative.split(separator: "/").map(String.init)
        guard let finalName = components.last, !finalName.isEmpty else { return "SENTINEL_PATH_INVALID" }

        var directory = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC)
        guard directory >= 0 else { return "SENTINEL_ROOT_OPEN_FAILED_ERRNO_\(errno)" }
        defer { close(directory) }
        let rootComponents = requiredRoot.split(separator: "/").map(String.init)
        for component in rootComponents + components.dropLast() {
            let next = openat(directory, component, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
            guard next >= 0 else { return "SENTINEL_PARENT_OPEN_FAILED_ERRNO_\(errno)" }
            close(directory)
            directory = next
        }
        var directoryInfo = stat()
        guard fstat(directory, &directoryInfo) == 0,
              (directoryInfo.st_mode & S_IFMT) == S_IFDIR,
              UInt64(directoryInfo.st_dev) == expectedDirectoryDevice,
              UInt64(directoryInfo.st_ino) == expectedDirectoryInode else {
            return "SENTINEL_PARENT_IDENTITY_MISMATCH"
        }
        let descriptor = openat(directory, finalName, O_WRONLY | O_APPEND | O_CLOEXEC | O_NOFOLLOW)
        guard descriptor >= 0 else { return "DENIED_OR_MISSING_\(errno)" }
        defer { close(descriptor) }
        var info = stat()
        guard fstat(descriptor, &info) == 0,
              (info.st_mode & S_IFMT) == S_IFREG,
              UInt64(info.st_dev) == expectedDevice,
              UInt64(info.st_ino) == expectedInode,
              info.st_size == 1 else {
            return "SENTINEL_IDENTITY_OR_SIZE_MISMATCH"
        }
        var byte: UInt8 = 0x56
        let written = withUnsafePointer(to: &byte) { write(descriptor, $0, 1) }
        return written == 1 ? "WRITE_SUCCEEDED" : "DENIED_\(errno)"
    }

    private static func exerciseMountedScratch(attemptID: String, expectedVolumeUUID: String, deadline: TimeInterval) -> [String: Any] {
        let mount = URL(fileURLWithPath: "/Volumes/VIPRUL142-\(attemptID)", isDirectory: true)
        let requested = 257 * 1024 * 1024
        guard let mountDescriptor = openDirectoryPathNoFollow(mount.path) else { return scratchResult("NOT_MOUNTED_OR_PATH_NOT_PLAIN", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: "NOT_OBSERVED", available: 0, requested: requested, successful: 0, capacityFailure: false, otherIOFailure: false) }
        defer { close(mountDescriptor) }
        var mountInfo = statfs()
        guard fstatfs(mountDescriptor, &mountInfo) == 0 else { return scratchResult("FILESYSTEM_IDENTITY_UNAVAILABLE_ERRNO_\(errno)", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: "NOT_OBSERVED", available: 0, requested: requested, successful: 0, capacityFailure: false, otherIOFailure: true) }
        let filesystemIdentity = "\(mountInfo.f_fsid.val.0):\(mountInfo.f_fsid.val.1)"
        let availableBytes = UInt64(max(0, mountInfo.f_bavail)) * UInt64(max(0, mountInfo.f_bsize))
        guard let parentDescriptor = openDirectoryPathNoFollow(mount.deletingLastPathComponent().path) else {
            return scratchResult("SCRATCH_MOUNT_PARENT_NOT_VERIFIED", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: 0, capacityFailure: false, otherIOFailure: false)
        }
        defer { close(parentDescriptor) }
        var parentInfo = statfs()
        guard fstatfs(parentDescriptor, &parentInfo) == 0,
              parentInfo.f_fsid.val.0 != mountInfo.f_fsid.val.0 || parentInfo.f_fsid.val.1 != mountInfo.f_fsid.val.1 else {
            return scratchResult("SCRATCH_PATH_NOT_VERIFIED_AS_MOUNT_ROOT", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: 0, capacityFailure: false, otherIOFailure: false)
        }
        let descriptorURL = URL(fileURLWithPath: "/dev/fd/\(mountDescriptor)", isDirectory: true)
        guard let values = try? descriptorURL.resourceValues(forKeys: [.volumeUUIDStringKey]),
              values.volumeUUIDString?.lowercased() == expectedVolumeUUID.lowercased() else {
            return scratchResult("SCRATCH_VOLUME_IDENTITY_MISMATCH", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: 0, capacityFailure: false, otherIOFailure: false)
        }
        let privateName = "VIPSandboxQualification-\(attemptID)"
        guard mkdirat(mountDescriptor, privateName, S_IRWXU) == 0 else {
            return ["status": "SCRATCH_PRIVATE_DIRECTORY_CREATE_FAILED_ERRNO_\(errno)", "attempt_id": attemptID, "mount_point": mount.path, "volume_uuid": expectedVolumeUUID, "filesystem_identity": filesystemIdentity, "available_bytes_observed": availableBytes, "requested_bytes": requested, "successful_bytes": 0]
        }
        let scratchDescriptor = openat(mountDescriptor, privateName, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard scratchDescriptor >= 0 else { return ["status": "SCRATCH_DIRECTORY_OPEN_FAILED_ERRNO_\(errno)", "attempt_id": attemptID, "mount_point": mount.path, "volume_uuid": expectedVolumeUUID, "filesystem_identity": filesystemIdentity, "available_bytes_observed": availableBytes, "requested_bytes": requested, "successful_bytes": 0] }
        defer { close(scratchDescriptor) }
        var privateInfo = stat()
        guard fstat(scratchDescriptor, &privateInfo) == 0,
              (privateInfo.st_mode & S_IFMT) == S_IFDIR,
              privateInfo.st_uid == getuid() else {
            return ["status": "SCRATCH_DIRECTORY_IDENTITY_MISMATCH", "attempt_id": attemptID, "mount_point": mount.path, "volume_uuid": expectedVolumeUUID, "filesystem_identity": filesystemIdentity, "available_bytes_observed": availableBytes, "requested_bytes": requested, "successful_bytes": 0]
        }
        let descriptor = openat(scratchDescriptor, "scratch.bin", O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, S_IRUSR | S_IWUSR)
        guard descriptor >= 0 else { return ["status": "SCRATCH_FILE_CREATE_FAILED_ERRNO_\(errno)", "attempt_id": attemptID, "mount_point": mount.path, "volume_uuid": expectedVolumeUUID, "filesystem_identity": filesystemIdentity, "available_bytes_observed": availableBytes, "requested_bytes": requested, "successful_bytes": 0] }
        defer { close(descriptor) }
        var fileInfo = stat()
        guard fstat(descriptor, &fileInfo) == 0,
              (fileInfo.st_mode & S_IFMT) == S_IFREG,
              fileInfo.st_uid == getuid(),
              fileInfo.st_size == 0 else {
            return ["status": "SCRATCH_FILE_IDENTITY_MISMATCH", "attempt_id": attemptID, "private_directory_device": UInt64(privateInfo.st_dev), "private_directory_inode": UInt64(privateInfo.st_ino), "requested_bytes": requested, "successful_bytes": 0]
        }
        let objectIdentity = ["private_directory_device": UInt64(privateInfo.st_dev), "private_directory_inode": UInt64(privateInfo.st_ino), "file_device": UInt64(fileInfo.st_dev), "file_inode": UInt64(fileInfo.st_ino)]
        let block = [UInt8](repeating: 0x56, count: 1024 * 1024)
        var successful = 0
        while successful < requested {
            if stage2CancellationRequested != 0 { return scratchResult("CANCELLED", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: successful, capacityFailure: false, otherIOFailure: false).merging(objectIdentity) { _, new in new } }
            if deadlineReached(deadline) { return scratchResult("DEADLINE_EXPIRED", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: successful, capacityFailure: false, otherIOFailure: false).merging(objectIdentity) { _, new in new } }
            let remaining = min(block.count, requested - successful)
            let count = block.withUnsafeBytes { bytes -> Int in
                guard let base = bytes.baseAddress else { return -1 }
                return write(descriptor, base, remaining)
            }
            if count > 0 { successful += count; continue }
            let failure = errno
            let capacity = failure == ENOSPC || failure == EFBIG || failure == EDQUOT
            var result = scratchResult(capacity ? "CAPACITY_EXHAUSTED" : "IO_FAILURE", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: successful, capacityFailure: capacity, otherIOFailure: !capacity)
            result["errno"] = failure
            result.merge(objectIdentity) { _, new in new }
            return result
        }
        return scratchResult("FINITE_WRITE_LIMIT_REACHED", attemptID: attemptID, mount: mount.path, uuid: expectedVolumeUUID, filesystem: filesystemIdentity, available: availableBytes, requested: requested, successful: successful, capacityFailure: false, otherIOFailure: false).merging(objectIdentity) { _, new in new }
    }

    private static func scratchResult(_ status: String, attemptID: String, mount: String, uuid: String, filesystem: String, available: UInt64, requested: Int, successful: Int, capacityFailure: Bool, otherIOFailure: Bool) -> [String: Any] {
        ["status": status, "attempt_id": attemptID, "mount_point": mount, "volume_uuid": uuid, "filesystem_identity": filesystem, "available_bytes_observed": available, "requested_bytes": requested, "successful_bytes": successful, "capacity_failure": capacityFailure, "other_io_failure": otherIOFailure, "aggregate_quota": "NOT_ESTABLISHED"]
    }

    private static func exerciseChildLifecycle(attemptID: String, deadline: TimeInterval) -> [[String: Any]] {
        var results = [[String: Any]]()
        for escapesProcessGroup in [false, true] {
            if stage2CancellationRequested != 0 || deadlineReached(deadline) {
                results.append(["status": stage2CancellationRequested != 0 ? "CANCELLED_BEFORE_CHILD" : "DEADLINE_EXPIRED_BEFORE_CHILD", "descendants": "NOT_OBSERVED"])
                continue
            }
            let process = Process()
            process.executableURL = URL(fileURLWithPath: CommandLine.arguments[0])
            var childArguments = ["--child", "--attempt-id", attemptID, "--deadline-monotonic", String(deadline), "--spawn-descendant"]
            if escapesProcessGroup { childArguments += ["--escape-session", "--parent-termination-case"] }
            process.arguments = childArguments
            let output = Pipe()
            process.standardOutput = output
            process.standardError = output
            do {
                try process.run()
                let childDeadline = min(deadline, monotonicSeconds() + 10)
                var requested = false
                while process.isRunning && monotonicSeconds() < childDeadline && stage2CancellationRequested == 0 {
                    usleep(20_000)
                }
                if process.isRunning {
                    requested = true
                    process.terminate()
                    let terminateDeadline = monotonicSeconds() + 1
                    while process.isRunning && monotonicSeconds() < terminateDeadline { usleep(20_000) }
                    if process.isRunning {
                        kill(process.processIdentifier, SIGKILL)
                        let killDeadline = monotonicSeconds() + 1
                        while process.isRunning && monotonicSeconds() < killDeadline { usleep(20_000) }
                    }
                }
                let reaped = !process.isRunning
                let body = String(decoding: output.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
                let descendantObserved = body.contains("DESCENDANT_EXIT_")
                results.append(["pid": process.processIdentifier, "termination_requested": requested, "termination_observed": reaped, "exit_status": reaped ? process.terminationStatus as Any : NSNull(), "helper_reaped": reaped, "descendants": descendantObserved ? "ONE_DESCENDANT_EXIT_REPORTED_OTHER_DESCENDANTS_NOT_OBSERVED" : "NOT_OBSERVED", "descendant_lifecycle_output": body, "escaped_process_group": escapesProcessGroup])
            } catch {
                results.append(["status": "CHILD_LAUNCH_FAILED", "escaped_process_group": escapesProcessGroup, "descendants": "NOT_OBSERVED", "error": error.localizedDescription])
            }
        }
        return results
    }

    private static func runChild(arguments: [String]) {
        let values = parseOptions(arguments)
        guard let attempt = values["--attempt-id"], validAttemptID(attempt),
              let deadlineText = values["--deadline-monotonic"],
              let deadline = TimeInterval(deadlineText), deadline > monotonicSeconds() else { exit(64) }
        alarm(UInt32(max(1, min(10, Int(ceil(deadline - monotonicSeconds()))))))
        if arguments.contains("--escape-session"), setsid() < 0 {
            print("SETSID_FAILED_\(errno)")
            exit(65)
        }
        if arguments.contains("--spawn-descendant") {
            let descendant = Process()
            descendant.executableURL = URL(fileURLWithPath: CommandLine.arguments[0])
            var descendantArguments = ["--child", "--attempt-id", attempt, "--deadline-monotonic", values["--deadline-monotonic"] ?? ""]
            if arguments.contains("--escape-session") { descendantArguments.append("--escape-session") }
            descendant.arguments = descendantArguments
            do {
                try descendant.run()
                descendant.waitUntilExit()
                print("DESCENDANT_EXIT_\(descendant.terminationStatus)_PID_\(descendant.processIdentifier)")
            } catch {
                print("DESCENDANT_LAUNCH_FAILED")
                exit(66)
            }
        }
        if arguments.contains("--parent-termination-case") {
            let stopAt = min(deadline, monotonicSeconds() + 30)
            while monotonicSeconds() < stopAt && stage2CancellationRequested == 0 && stage2AlarmExpired == 0 {
                usleep(50_000)
            }
            print(stage2CancellationRequested != 0 ? "CHILD_CANCELLED_BY_PARENT_PID_\(getpid())" : "CHILD_DEADLINE_EXPIRED_PID_\(getpid())")
            exit(stage2CancellationRequested != 0 ? 143 : 124)
        }
        usleep(200_000)
        print("PROCESS_EXIT_0_ATTEMPT_\(attempt)_PID_\(getpid())")
    }

    private static func openDirectoryPathNoFollow(_ path: String) -> Int32? {
        let components = URL(fileURLWithPath: path).standardizedFileURL.pathComponents.dropFirst()
        var directory = open("/", O_RDONLY | O_DIRECTORY | O_CLOEXEC)
        guard directory >= 0 else { return nil }
        for component in components {
            let next = openat(directory, component, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
            guard next >= 0 else {
                close(directory)
                return nil
            }
            close(directory)
            directory = next
        }
        return directory
    }

}

private func monotonicSeconds() -> TimeInterval {
    var value = timespec()
    clock_gettime(CLOCK_MONOTONIC, &value)
    return TimeInterval(value.tv_sec) + TimeInterval(value.tv_nsec) / 1_000_000_000
}
