import XCTest
@testable import VIPDesktop

final class PersonalLibraryManagementTests: XCTestCase {
    func testRejectsMismatchedJobProgressAndDisablesUncertainRetry() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"INTERRUPTED_UNCERTAIN","job_id":"j","completed":1,"total":2,"coverage":"PARTIAL","excluded":1,"availability":"AVAILABLE","can_index":true}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        XCTAssertThrowsError(try reply.validateStatus(for: "b"))
        try reply.validateStatus(for: "a")
        XCTAssertFalse(reply.mayStart)
        XCTAssertFalse(reply.mayCancel)
        XCTAssertTrue(reply.summary.contains("1 excluded"))
        XCTAssertTrue(reply.summary.contains("interrupted"))
    }

    func testRejectsExcessProgress() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"RUNNING","job_id":"j","completed":3,"total":2,"coverage":"UNPUBLISHED","availability":"OFFLINE"}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        XCTAssertThrowsError(try reply.validateStatus(for: "a"))
    }

    func testFixtureBindingRequiresExplicitDevelopmentAndNoFallback() throws {
        let env = ["VIP_CP05_FIXTURE": "/private/tmp/vip-generated-test"]
        var settings = BridgeStartupSettings(pythonPath: "/test/python", projectRoot: "/test")
        settings.developmentRuntimeOverride = true
        let config = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: env)
        XCTAssertNil(config.environment["PYTHONPATH"])
        XCTAssertEqual(config.arguments, ["-I", "-B", "/test/tests/vip_fvs/integration/personal_library_fixture.py",
                                          "desktop", "/private/tmp/vip-generated-test"])
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: ["VIP_CP05_FIXTURE": "/Users/example/Movies"]))
    }

    func testGeneratedSearchResponsePreservesNativePTS() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"fixture","status":"OK","result":{"status":"OK","hits":[{"occurrence_id":"occ","window_fingerprint":"win","score":1.0000000238418578,"start_pts":0,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}]}}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryEnvelope.self, from: data).result
        XCTAssertEqual(reply.hits?.first?.end_pts_exclusive, 2)
    }
}

extension PersonalLibraryManagementTests {
    func testPreparationHasNoWindowCountAndCanCancel() throws {
        let data = Data(#"{"status":"OK","library_id":"a","state":"PREPARING","job_id":"j","completed":0,"total":0,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: data)
        try reply.validateStatus(for: "a")
        XCTAssertFalse(reply.mayStart)
        XCTAssertTrue(reply.mayCancel)
        XCTAssertNotNil(BridgeOperation(rawValue: "library_playback"))
    }
}
