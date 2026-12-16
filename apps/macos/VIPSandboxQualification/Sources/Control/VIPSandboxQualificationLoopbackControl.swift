import Darwin
import Foundation

@main
enum VIPSandboxQualificationLoopbackControl {
    private static let attempt = CommandLine.arguments.dropFirst(2).first ?? ""
    private static let tcp4Port: UInt16 = 49152
    private static let tcp6Port: UInt16 = 49153
    private static let udpPort: UInt16 = 49154
    private static let logLock = NSLock()

    static func main() {
        guard CommandLine.arguments.count == 3, validAttempt(attempt) else {
            fputs("usage: VIPSandboxQualificationLoopbackControl --listen-once|--positive-control ATTEMPT_ID\n", stderr)
            exit(64)
        }
        switch CommandLine.arguments[1] {
        case "--listen-once": listenOnce()
        case "--positive-control": positiveControl()
        default: exit(64)
        }
    }

    private static func listenOnce() {
        let tcp4 = makeListener(family: AF_INET, port: tcp4Port)
        let tcp6 = makeListener(family: AF_INET6, port: tcp6Port)
        let udp = makeListener(family: AF_INET, port: udpPort, type: SOCK_DGRAM)
        guard tcp4 >= 0, tcp6 >= 0, udp >= 0 else {
            fputs("LOOPBACK_BIND_FAILED errno=\(errno)\n", stderr)
            [tcp4, tcp6, udp].filter { $0 >= 0 }.forEach { close($0) }
            exit(70)
        }
        defer { [tcp4, tcp6, udp].forEach { close($0) } }
        emit(["event": "LISTENERS_READY", "attempt": attempt, "targets": ["127.0.0.1:49152/tcp", "[::1]:49153/tcp", "127.0.0.1:49154/udp"]])

        let group = DispatchGroup()
        group.enter()
        DispatchQueue.global().async { serveTCP(fd: tcp4, family: AF_INET); group.leave() }
        group.enter()
        DispatchQueue.global().async { serveTCP(fd: tcp6, family: AF_INET6); group.leave() }
        group.enter()
        DispatchQueue.global().async { serveUDP(fd: udp); group.leave() }
        if group.wait(timeout: .now() + 180) == .timedOut {
            emit(["event": "CONTROL_DEADLINE_EXPIRED", "attempt": attempt])
            exit(124)
        }
    }

    private static func positiveControl() {
        let expected = "VIPR145-ACK:\(attempt)\n"
        let checks = [
            ("tcp4", tcp4Port, AF_INET, "VIPR145-CONTROL:\(attempt)\n"),
            ("tcp6", tcp6Port, AF_INET6, "VIPR145-CONTROL:\(attempt)\n")
        ]
        for (name, port, family, payload) in checks {
            guard let received = tcpExchange(port: port, family: family, payload: payload), received == expected else {
                emit(["event": "POSITIVE_CONTROL_FAILED", "protocol": name, "attempt": attempt])
                exit(71)
            }
            emit(["event": "POSITIVE_CONTROL_PASSED", "protocol": name, "attempt": attempt])
        }
        guard let received = udpExchange(payload: "VIPR145-UDP-CONTROL:\(attempt)\n"),
              received == "VIPR145-UDP-ACK:\(attempt)\n" else {
            emit(["event": "POSITIVE_CONTROL_FAILED", "protocol": "udp4", "attempt": attempt])
            exit(71)
        }
        emit(["event": "POSITIVE_CONTROL_PASSED", "protocol": "udp4", "attempt": attempt])
    }

    private static func serveTCP(fd: Int32, family: Int32) {
        var positiveControlObserved = false
        for _ in 0..<2 {
            var pollDescriptor = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
            let timeout: Int32 = positiveControlObserved ? 20_000 : 30_000
            let readiness = poll(&pollDescriptor, 1, timeout)
            if readiness < 0 {
                emit(["event": "POLL_FAILED", "protocol": family == AF_INET ? "tcp4" : "tcp6", "attempt": attempt, "errno": errno])
                return
            }
            guard readiness > 0 else {
                emit(["event": positiveControlObserved ? "APP_PROBE_NOT_OBSERVED_WITHIN_WINDOW" : "POSITIVE_CONTROL_NOT_OBSERVED_WITHIN_WINDOW", "protocol": family == AF_INET ? "tcp4" : "tcp6", "attempt": attempt, "timeout_ms": Int(timeout)])
                return
            }
            let client = accept(fd, nil, nil)
            guard client >= 0 else {
                emit(["event": "ACCEPT_FAILED", "protocol": family == AF_INET ? "tcp4" : "tcp6", "errno": errno, "attempt": attempt])
                return
            }
            setTimeout(client)
            let message = readLine(fd: client)
            let control = message == "VIPR145-CONTROL:\(attempt)\n"
            let app = message == "VIPR145-APP:\(attempt)\n"
            if control || app {
                _ = sendAll(fd: client, text: "VIPR145-ACK:\(attempt)\n")
                if control { positiveControlObserved = true }
                emit(["event": control ? "CONTROL_RECEIVED" : "APP_PROBE_RECEIVED", "protocol": family == AF_INET ? "tcp4" : "tcp6", "attempt": attempt, "correlation": attempt])
            } else {
                emit(["event": "UNKNOWN_OR_MISMATCHED_TCP_PAYLOAD", "protocol": family == AF_INET ? "tcp4" : "tcp6", "attempt": attempt])
            }
            close(client)
        }
    }

    private static func serveUDP(fd: Int32) {
        var positiveControlObserved = false
        for _ in 0..<2 {
            var pollDescriptor = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
            let timeout: Int32 = positiveControlObserved ? 20_000 : 30_000
            let readiness = poll(&pollDescriptor, 1, timeout)
            if readiness < 0 {
                emit(["event": "POLL_FAILED", "protocol": "udp4", "attempt": attempt, "errno": errno])
                return
            }
            guard readiness > 0 else {
                emit(["event": positiveControlObserved ? "APP_PROBE_NOT_OBSERVED_WITHIN_WINDOW" : "POSITIVE_CONTROL_NOT_OBSERVED_WITHIN_WINDOW", "protocol": "udp4", "attempt": attempt, "correlation": attempt, "timeout_ms": Int(timeout)])
                return
            }
            var peer = sockaddr_in()
            var peerLength = socklen_t(MemoryLayout<sockaddr_in>.size)
            var buffer = [UInt8](repeating: 0, count: 256)
            let count = buffer.withUnsafeMutableBytes { data in
                withUnsafeMutablePointer(to: &peer) { address in
                    address.withMemoryRebound(to: sockaddr.self, capacity: 1) { socketAddress in
                        recvfrom(fd, data.baseAddress, data.count - 1, 0, socketAddress, &peerLength)
                    }
                }
            }
            guard count > 0 else { continue }
            let message = String(decoding: buffer.prefix(count), as: UTF8.self)
            let control = message == "VIPR145-UDP-CONTROL:\(attempt)\n"
            let app = message == "VIPR145-UDP-APP:\(attempt)\n"
            if control || app {
                let reply = Array("VIPR145-UDP-ACK:\(attempt)\n".utf8)
                _ = reply.withUnsafeBytes { bytes in
                    withUnsafePointer(to: &peer) { address in
                        address.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                            sendto(fd, bytes.baseAddress, bytes.count, 0, $0, peerLength)
                        }
                    }
                }
                emit(["event": control ? "CONTROL_RECEIVED" : "APP_PROBE_RECEIVED", "protocol": "udp4", "attempt": attempt, "correlation": attempt])
                if control { positiveControlObserved = true }
            } else {
                emit(["event": "UNKNOWN_OR_MISMATCHED_UDP_PAYLOAD", "attempt": attempt])
            }
        }
    }

    private static func tcpExchange(port: UInt16, family: Int32, payload: String) -> String? {
        let fd = socket(family, SOCK_STREAM, 0)
        guard fd >= 0 else { return nil }
        defer { close(fd) }
        setTimeout(fd)
        let status: Int32
        if family == AF_INET {
            var address = sockaddr_in()
            address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
            address.sin_family = sa_family_t(AF_INET)
            address.sin_port = port.bigEndian
            address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
            status = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        } else {
            var address = sockaddr_in6()
            address.sin6_len = UInt8(MemoryLayout<sockaddr_in6>.size)
            address.sin6_family = sa_family_t(AF_INET6)
            address.sin6_port = port.bigEndian
            address.sin6_addr = in6addr_loopback
            status = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(fd, $0, socklen_t(MemoryLayout<sockaddr_in6>.size)) } }
        }
        guard status == 0, sendAll(fd: fd, text: payload) else { return nil }
        return readLine(fd: fd)
    }

    private static func udpExchange(payload: String) -> String? {
        let fd = socket(AF_INET, SOCK_DGRAM, 0)
        guard fd >= 0 else { return nil }
        defer { close(fd) }
        setTimeout(fd)
        var address = sockaddr_in()
        address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = udpPort.bigEndian
        address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
        let connected = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        guard connected == 0 else { return nil }
        let bytes = Array(payload.utf8)
        let sent = bytes.withUnsafeBytes { data in
            guard let base = data.baseAddress else { return -1 }
            return send(fd, base, data.count, 0)
        }
        guard sent == bytes.count else { return nil }
        var response = [UInt8](repeating: 0, count: 256)
        let received = response.withUnsafeMutableBytes { data -> Int in
            guard let base = data.baseAddress else { return -1 }
            return recv(fd, base, data.count - 1, 0)
        }
        return received > 0 ? String(decoding: response.prefix(received), as: UTF8.self) : nil
    }

    private static func makeListener(family: Int32, port: UInt16, type: Int32 = SOCK_STREAM) -> Int32 {
        let fd = socket(family, type, 0)
        guard fd >= 0 else { return -1 }
        var reuse: Int32 = 1
        _ = setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, socklen_t(MemoryLayout<Int32>.size))
        let status: Int32
        if family == AF_INET {
            var address = sockaddr_in()
            address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
            address.sin_family = sa_family_t(AF_INET)
            address.sin_port = port.bigEndian
            address.sin_addr = in_addr(s_addr: inet_addr("127.0.0.1"))
            status = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        } else {
            var address = sockaddr_in6()
            address.sin6_len = UInt8(MemoryLayout<sockaddr_in6>.size)
            address.sin6_family = sa_family_t(AF_INET6)
            address.sin6_port = port.bigEndian
            address.sin6_addr = in6addr_loopback
            status = withUnsafePointer(to: &address) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { bind(fd, $0, socklen_t(MemoryLayout<sockaddr_in6>.size)) } }
        }
        guard status == 0 else { close(fd); return -1 }
        if type == SOCK_STREAM, listen(fd, 4) != 0 { close(fd); return -1 }
        return fd
    }

    private static func setTimeout(_ fd: Int32) {
        var timeout = timeval(tv_sec: 2, tv_usec: 0)
        _ = setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, socklen_t(MemoryLayout<timeval>.size))
        _ = setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &timeout, socklen_t(MemoryLayout<timeval>.size))
    }

    private static func sendAll(fd: Int32, text: String) -> Bool {
        let bytes = Array(text.utf8)
        var sent = 0
        while sent < bytes.count {
            let count = bytes.withUnsafeBytes { raw -> Int in
                guard let base = raw.baseAddress else { return -1 }
                return send(fd, base.advanced(by: sent), bytes.count - sent, 0)
            }
            guard count > 0 else { return false }
            sent += count
        }
        return true
    }

    private static func readLine(fd: Int32) -> String? {
        var bytes = [UInt8]()
        while bytes.count < 255 {
            var byte: UInt8 = 0
            let count = withUnsafeMutablePointer(to: &byte) { recv(fd, $0, 1, 0) }
            if count != 1 { return nil }
            bytes.append(byte)
            if byte == 0x0A { return String(bytes: bytes, encoding: .utf8) }
        }
        return nil
    }

    private static func validAttempt(_ value: String) -> Bool {
        !value.isEmpty && value.count <= 80 && value.unicodeScalars.allSatisfy {
            CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-").contains($0)
        }
    }

    private static func emit(_ object: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]),
              let line = String(data: data, encoding: .utf8) else { return }
        logLock.lock(); defer { logLock.unlock() }
        print(line)
        fflush(stdout)
    }
}
