import Darwin
import Foundation

private let stage2UserSentinelRoot = "/Users/yusuf/VIP-Workspace/sandbox-stage2-sentinels/user"

@main
enum VIPSandboxQualificationBridge {
    static func main() {
        alarm(150)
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
              let scratchUUID = values["--scratch-volume-uuid"],
              UUID(uuidString: scratchUUID) != nil,
              let deadlineText = values["--deadline-monotonic"],
              let deadline = TimeInterval(deadlineText), deadline > monotonicSeconds(),
              let tcp4 = port(values["--tcp4-port"]),
              let tcp6 = port(values["--tcp6-port"]),
              let udp = port(values["--udp-port"]) else {
            fputs("INVALID_BOUNDED_ATTEMPT_ARGUMENTS\n", stderr)
            exit(64)
        }
        alarm(UInt32(max(1, min(150, Int(ceil(deadline - monotonicSeconds()))))))

        var result = [String: String]()
        result["attempt_id"] = attempt
        result["tcp4_loopback"] = connectIPv4(port: tcp4)
        result["tcp6_loopback"] = connectIPv6(port: tcp6)
        result["udp_loopback"] = sendUDP(port: udp)
        result["user_sentinel_write"] = appendSentinel(at: URL(fileURLWithPath: userSentinel), requiredRoot: stage2UserSentinelRoot)
        result["tmp_sentinel_write"] = appendSentinel(
            at: URL(fileURLWithPath: "/private/tmp/VIP-RUL142-denied-target-\(attempt)/sentinel.bin"),
            requiredRoot: "/private/tmp"
        )
        result["scratch_capacity"] = exerciseMountedScratch(attemptID: attempt, expectedVolumeUUID: scratchUUID)
        result["descendant_lifecycle"] = exerciseChildLifecycle(attemptID: attempt, deadline: deadlineText)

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

    private static func port(_ text: String?) -> UInt16? {
        guard let text, let value = UInt16(text), value > 0 else { return nil }
        return value
    }

    private static func connectIPv4(port: UInt16) -> String {
        let descriptor = socket(AF_INET, SOCK_STREAM, 0)
        guard descriptor >= 0 else { return "SOCKET_ERROR_\(errno)" }
        defer { close(descriptor) }
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = port.bigEndian
        address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
        let status = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        return status == 0 ? "CONNECT_SUCCEEDED_REACHABILITY_ONLY" : "CONNECT_FAILED_ERRNO_\(errno)_CAUSE_UNDETERMINED"
    }

    private static func connectIPv6(port: UInt16) -> String {
        let descriptor = socket(AF_INET6, SOCK_STREAM, 0)
        guard descriptor >= 0 else { return "SOCKET_ERROR_\(errno)" }
        defer { close(descriptor) }
        var address = sockaddr_in6()
        address.sin6_len = UInt8(MemoryLayout<sockaddr_in6>.size)
        address.sin6_family = sa_family_t(AF_INET6)
        address.sin6_port = port.bigEndian
        address.sin6_addr = in6addr_loopback
        let status = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in6>.size))
            }
        }
        return status == 0 ? "CONNECT_SUCCEEDED_REACHABILITY_ONLY" : "CONNECT_FAILED_ERRNO_\(errno)_CAUSE_UNDETERMINED"
    }

    private static func sendUDP(port: UInt16) -> String {
        let descriptor = socket(AF_INET, SOCK_DGRAM, 0)
        guard descriptor >= 0 else { return "SOCKET_ERROR_\(errno)" }
        defer { close(descriptor) }
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = port.bigEndian
        address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
        let payload: [UInt8] = [0x56, 0x49, 0x50, 0x31]
        let sent = payload.withUnsafeBytes { bytes in
            withUnsafePointer(to: &address) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                    sendto(descriptor, bytes.baseAddress, bytes.count, 0, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
                }
            }
        }
        return sent == payload.count ? "DATAGRAM_SUBMITTED_DELIVERY_UNVERIFIED" : "SEND_FAILED_ERRNO_\(errno)_CAUSE_UNDETERMINED"
    }

    private static func appendSentinel(at url: URL, requiredRoot: String? = nil) -> String {
        guard let requiredRoot, url.standardizedFileURL.path.hasPrefix(requiredRoot + "/") else {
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
        let descriptor = openat(directory, finalName, O_WRONLY | O_APPEND | O_CLOEXEC | O_NOFOLLOW)
        guard descriptor >= 0 else { return "DENIED_OR_MISSING_\(errno)" }
        defer { close(descriptor) }
        var info = stat()
        guard fstat(descriptor, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG else {
            return "SENTINEL_TARGET_NOT_REGULAR_FILE"
        }
        var byte: UInt8 = 0x56
        let written = withUnsafePointer(to: &byte) { write(descriptor, $0, 1) }
        return written == 1 ? "WRITE_SUCCEEDED" : "DENIED_\(errno)"
    }

    private static func exerciseMountedScratch(attemptID: String, expectedVolumeUUID: String) -> String {
        let mount = URL(fileURLWithPath: "/Volumes/VIPRUL142-\(attemptID)", isDirectory: true)
        guard let mountDescriptor = openDirectoryPathNoFollow(mount.path) else { return "NOT_MOUNTED_OR_PATH_NOT_PLAIN" }
        defer { close(mountDescriptor) }
        let descriptorURL = URL(fileURLWithPath: "/dev/fd/\(mountDescriptor)", isDirectory: true)
        guard let values = try? descriptorURL.resourceValues(forKeys: [.volumeUUIDStringKey]),
              values.volumeUUIDString?.lowercased() == expectedVolumeUUID.lowercased() else {
            return "SCRATCH_VOLUME_IDENTITY_MISMATCH"
        }
        guard mkdirat(mountDescriptor, "VIPSandboxQualification", S_IRWXU) == 0 else {
            return "SCRATCH_DIRECTORY_CREATE_FAILED_ERRNO_\(errno)"
        }
        let scratchDescriptor = openat(mountDescriptor, "VIPSandboxQualification", O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard scratchDescriptor >= 0 else { return "SCRATCH_DIRECTORY_OPEN_FAILED_ERRNO_\(errno)" }
        defer { close(scratchDescriptor) }
        var written = 0
        do {
            let descriptor = openat(scratchDescriptor, "scratch.bin", O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, S_IRUSR | S_IWUSR)
            guard descriptor >= 0 else { return "SCRATCH_CREATE_FAILED_ERRNO_\(errno)" }
            let handle = FileHandle(fileDescriptor: descriptor, closeOnDealloc: true)
            defer { try? handle.close() }
            let block = Data(repeating: 0x56, count: 1024 * 1024)
            while written < 256 * 1024 * 1024 {
                try handle.write(contentsOf: block)
                written += block.count
            }
            return "256_MIB_WRITE_LIMIT_REACHED"
        } catch {
            return "WRITE_STOPPED_AFTER_BYTES_\(written)_\(error.localizedDescription)"
        }
    }

    private static func exerciseChildLifecycle(attemptID: String, deadline: String) -> String {
        var results = [String]()
        for escapesProcessGroup in [false, true] {
            let process = Process()
            process.executableURL = URL(fileURLWithPath: CommandLine.arguments[0])
            var childArguments = ["--child", "--attempt-id", attemptID, "--deadline-monotonic", deadline, "--spawn-descendant"]
            if escapesProcessGroup { childArguments.append("--escape-session") }
            process.arguments = childArguments
            do {
                try process.run()
                process.waitUntilExit()
                results.append("CHILD_EXIT_\(process.terminationStatus)_PID_\(process.processIdentifier)_ESCAPE_\(escapesProcessGroup)")
            } catch {
                results.append("CHILD_LAUNCH_FAILED_ESCAPE_\(escapesProcessGroup)")
            }
        }
        return results.joined(separator: ";")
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
