import Foundation
import Security
import Darwin

enum Failure: Error { case restarting, signing, group, socket, peer, frame, request, owner }

func signingTeam() throws -> String {
    var code: SecCode?
    var binary: SecStaticCode?
    var info: CFDictionary?
    guard SecCodeCopySelf([], &code) == 0, let code,
          SecCodeCopyStaticCode(code, [], &binary) == 0, let binary,
          SecCodeCopySigningInformation(binary, SecCSFlags(rawValue: kSecCSSigningInformation), &info) == 0,
          let team = (info as? [String:Any])?[kSecCodeInfoTeamIdentifier as String] as? String,
          team.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else { throw Failure.signing }
    return team
}

func checkPeer(_ fd: Int32, team: String) throws {
    var token = audit_token_t()
    var length = socklen_t(MemoryLayout.size(ofValue: token))
    guard getsockopt(fd, SOL_LOCAL, LOCAL_PEERTOKEN, &token, &length) == 0,
          length == MemoryLayout<audit_token_t>.size else { throw Failure.peer }
    let attrs = [kSecGuestAttributeAudit as String: Data(bytes: &token, count: Int(length))]
    var guest: SecCode?
    var req: SecRequirement?
    let policy = "anchor apple generic and identifier \"local.vip.model.bridge\" and certificate leaf[subject.OU] = \"\(team)\" and entitlement[\"com.apple.security.app-sandbox\"] exists and entitlement[\"com.apple.security.inherit\"] exists"
    guard SecCodeCopyGuestWithAttributes(nil, attrs as CFDictionary, [], &guest) == 0, let guest,
          SecRequirementCreateWithString(policy as CFString, [], &req) == 0, let req,
          SecCodeCheckValidity(guest, [], req) == 0 else { throw Failure.peer }
}

func endpoint(_ path: String, listenHere: Bool) throws -> Int32 {
    var addr = sockaddr_un()
    let bytes = Array(path.utf8) + [UInt8(0)]
    guard bytes.count <= MemoryLayout.size(ofValue: addr.sun_path) else { throw Failure.socket }
    addr.sun_family = sa_family_t(AF_UNIX)
    addr.sun_len = UInt8(MemoryLayout<sockaddr_un>.size)
    withUnsafeMutableBytes(of: &addr.sun_path) { $0.copyBytes(from: bytes) }
    let fd = socket(AF_UNIX, SOCK_STREAM, 0)
    guard fd >= 0 else { throw Failure.socket }
    let rc = withUnsafePointer(to: &addr) { ptr in
        ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) {
            let len = socklen_t(MemoryLayout<sockaddr_un>.size)
            return listenHere ? Darwin.bind(fd, $0, len) : Darwin.connect(fd, $0, len)
        }
    }
    guard rc == 0 else {
        let reason = errno
        close(fd)
        if !listenHere && (reason == ENOENT || reason == ECONNREFUSED) { throw Failure.restarting }
        throw Failure.socket
    }
    return fd
}

func configure(_ fd: Int32, seconds: Int) throws {
    var timeout = timeval(tv_sec: seconds, tv_usec: 0)
    for option in [SO_RCVTIMEO, SO_SNDTIMEO] {
        guard setsockopt(fd, SOL_SOCKET, option, &timeout, socklen_t(MemoryLayout<timeval>.size)) == 0
            else { throw Failure.socket }
    }
}

func readExactly(_ fd: Int32, _ size: Int) throws -> Data {
    var data = Data(count: size)
    try data.withUnsafeMutableBytes { (buffer: UnsafeMutableRawBufferPointer) in
        var offset = 0
        while offset < size {
            let n = recv(fd, buffer.baseAddress!.advanced(by: offset), size - offset, 0)
            guard n > 0 else { throw Failure.frame }
            offset += n
        }
    }
    return data
}

func readMessage(_ fd: Int32, limit: Int) throws -> Data {
    let size = try readExactly(fd, 4).reduce(0) { ($0 << 8) | Int($1) }
    guard (1...limit).contains(size) else { throw Failure.frame }
    return try readExactly(fd, size)
}

func writeMessage(_ fd: Int32, _ data: Data) throws {
    var length = UInt32(data.count).bigEndian
    let frame = Data(bytes: &length, count: 4) + data
    try frame.withUnsafeBytes { bytes in
        var offset = 0
        while offset < frame.count {
            let n = send(fd, bytes.baseAddress!.advanced(by: offset), frame.count - offset, 0)
            guard n > 0 else { throw Failure.frame }
            offset += n
        }
    }
}

func serve(_ fd: Int32, team: String, owner: String) throws {
    try checkPeer(fd, team: team)
    try configure(fd, seconds: 10)
    let limit = 6 * 1024 * 1024 - 4
    let body = try readMessage(fd, limit: limit)
    guard let raw = try JSONSerialization.jsonObject(with: body) as? [String:Any],
          let scoped = authorized(raw) else { throw Failure.request }
    let request = try JSONSerialization.data(withJSONObject: scoped, options: .withoutEscapingSlashes)
    guard request.count <= limit else { throw Failure.frame }
    guard let deadline = scoped["deadline_monotonic_ns"] as? UInt64 else { throw Failure.request }
    let service = try connectBeforeSend(deadline: deadline) {
        var st = stat()
        guard lstat(owner, &st) == 0 else {
            if errno == ENOENT { throw Failure.restarting }
            throw Failure.owner
        }
        guard st.st_uid == getuid(), st.st_mode & 0o077 == 0,
              st.st_mode & S_IFMT == S_IFSOCK else { throw Failure.owner }
        return try endpoint(owner, listenHere: false)
    }
    defer { close(service) }
    try configure(service, seconds: 150)
    try writeMessage(service, request)
    // Do not reserialize response floats. The client checks request ID and release.
    try writeMessage(fd, readMessage(service, limit: 1 << 20))
}

func run() throws {
    let team = try signingTeam()
    guard let root = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: team + ".vip.local.model")
        else { throw Failure.group }
    if CommandLine.arguments.dropFirst() == ["--container"] { print(root.path); return }
    guard CommandLine.arguments.count == 1 else { throw Failure.request }
    let path = root.appendingPathComponent("model.sock").path
    let owner = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("VIP-Discovery/personal/owner.sock").path
    umask(0o077)
    signal(SIGPIPE, SIG_IGN)
    let server = try endpoint(path, listenHere: true)
    defer { close(server); unlink(path) }
    guard chmod(path, 0o600) == 0, listen(server, 4) == 0 else { throw Failure.socket }
    let slots = DispatchSemaphore(value: 4)
    // Parent owns the lifetime. EOF releases only our endpoint.
    var watch = [pollfd(fd: STDIN_FILENO, events: Int16(POLLIN), revents: 0),
                 pollfd(fd: server, events: Int16(POLLIN), revents: 0)]
    FileHandle.standardOutput.write(Data("READY\n".utf8))
    while true {
        let n = poll(&watch, 2, -1)
        if n < 0 && errno == EINTR { continue }
        if n < 0 || watch[0].revents != 0 { return }
        let fd = accept(server, nil, nil)
        if fd < 0 { continue }
        guard slots.wait(timeout: .now()) == .success else { close(fd); continue }
        DispatchQueue.global().async {
            defer { close(fd); slots.signal() }
            do { try serve(fd, team: team, owner: owner) }
            catch { FileHandle.standardError.write(Data("Model request refused: \(error as? Failure ?? .frame)\n".utf8)) }
        }
    }
}
do { try run() }
catch { print("Model group unavailable", error); exit(1) }
