import Foundation

// The owner still validates the complete request, release, deadline and capability.
// Never let a desktop request act as an existing MCP client or control host lifetime.
func authorized(_ message: [String: Any]) -> [String: Any]? {
    guard message["protocol_version"] as? Int == 2,
          message["kind"] as? String == "request",
          let request = message["request_id"] as? String, UUID(uuidString: request) != nil,
          let client = message["client_id"] as? String, (1...122).contains(client.utf8.count),
          let release = message["release"] as? [String:String],
          release["release_id"] == "personal-rgb-v1-eg2",
          let op = message["operation"] as? String,
          ["HEALTH", "EMBED_TEXTS", "EMBED_VIDEOS", "CANCEL"].contains(op) else { return nil }
    var scoped = message
    scoped["client_id"] = "group-" + client
    return scoped
}

func connectBeforeSend(deadline: UInt64, pause: () -> Void = { Thread.sleep(forTimeInterval: 0.1) },
                       connect: () throws -> Int32) throws -> Int32 {
    // Never replay an inference after writing any request bytes.
    let limit = min(deadline, DispatchTime.now().uptimeNanoseconds + 15_000_000_000)
    while DispatchTime.now().uptimeNanoseconds < limit {
        do { return try connect() }
        catch Failure.restarting {
            let now = DispatchTime.now().uptimeNanoseconds
            guard now < limit, limit - now > 100_000_000 else { break }
            pause()
        }
    }
    throw Failure.owner
}
