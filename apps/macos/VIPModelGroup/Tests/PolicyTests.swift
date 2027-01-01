import XCTest
@testable import VIPModelGroup

final class PolicyTests: XCTestCase {
    func testOnlyInferenceAndLifecycleOfOwnRequests() throws {
        for operation in ["HEALTH","EMBED_TEXTS","EMBED_VIDEOS","CANCEL","SHUTDOWN","EMERGENCY_STOP","OTHER"] {
            let input: [String: Any] = ["protocol_version": 2, "kind": "request", "request_id": UUID().uuidString,
                                       "client_id": "desktop-test", "operation": operation,
                                       "release": ["release_id": "personal-rgb-v1-eg2"]]
            let allowed = ["HEALTH","EMBED_TEXTS","EMBED_VIDEOS","CANCEL"].contains(operation)
            let output = authorized(input)
            XCTAssertEqual(output != nil, allowed)
            if allowed { XCTAssertEqual(output?["client_id"] as? String, "group-desktop-test") }
            for (key,value) in ["kind":"response", "client_id":"", "request_id":"invalid", "protocol_version":"2", "release":"unknown"] {
                var changed = input
                changed[key] = value
                XCTAssertNil(authorized(changed))
            }
        }
    }
}

extension PolicyTests {
    func testRecoveryOnlyRetriesBeforeSending() throws {
        var tries = 0
        let descriptor = try connectBeforeSend(deadline: UInt64.max, pause: {}) {
            tries += 1
            if tries == 1 { throw Failure.restarting }
            return 42
        }
        XCTAssertEqual(descriptor, 42)
        XCTAssertEqual(tries, 2)
        XCTAssertThrowsError(try connectBeforeSend(deadline: UInt64.max, pause: { XCTFail() }) {
            throw Failure.owner
        })
        XCTAssertThrowsError(try connectBeforeSend(deadline: 1, pause: { XCTFail() }) {
            XCTFail()
            return 1
        })
    }
}
