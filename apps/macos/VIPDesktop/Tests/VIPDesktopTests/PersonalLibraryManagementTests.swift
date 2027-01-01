import AVFoundation
import XCTest
@testable import VIPDesktop

final class PersonalLibraryManagementTests: XCTestCase {
    func testUnverifiedCompletedLibraryOffersExplicitRebuild() throws {
        let record = #"{"status":"OK","state":"COMPLETE","availability":"AVAILABLE","coverage":"INVALID","can_index":true,"error_code":"LIBRARY_INDEX_VERIFICATION_FAILED"}"#
        let detail = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(record.utf8))
        XCTAssertTrue(detail.mayStart)
        XCTAssertEqual(detail.indexActionTitle, "Rebuild index")
        XCTAssertTrue(detail.recoveryGuidance?.contains("Rebuild index") == true)
        let disabled = record.replacingOccurrences(of: "true", with: "false")
        let denied = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(disabled.utf8))
        XCTAssertFalse(denied.mayStart)
        XCTAssertTrue(denied.recoveryGuidance?.contains("permissions") == true)
        XCTAssertFalse(detail.summary.contains("Complete"))
        XCTAssertFalse(detail.summary.contains("Library Index Verification Failed"))
    }

    func testInvalidIndexDoesNotOverrideJobAndDriveRecovery() throws {
        for (state, availability, expected) in [
            ("COMPLETE", "OFFLINE", "Reconnect"),
            ("INTERRUPTED_UNCERTAIN", "AVAILABLE", "interrupted"),
            ("FAILED", "AVAILABLE", "retry")
        ] {
            let record = #"{"status":"OK","state":"\#(state)","availability":"\#(availability)","coverage":"INVALID","can_index":true}"#
            let detail = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(record.utf8))
            XCTAssertTrue(detail.recoveryGuidance?.contains(expected) == true)
        }
    }

    func testBrowserProgressIsOnlyVisibleDuringActiveJobs() {
        for state in ["PREPARING", "QUEUED", "RUNNING", "CANCELLING"] {
            XCTAssertTrue(ManagedLibraryReply.showsIndexProgress(state))
        }
        for state in ["COMPLETE", "FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN", "IDLE", nil] {
            XCTAssertFalse(ManagedLibraryReply.showsIndexProgress(state))
        }
    }

    func testBoundWorkspaceSelectsPersonalDesktopAndIgnoresParentOverrides() throws {
        let settings = BridgeStartupSettings(pythonPath: "/unused/python", projectRoot: "/unused/project")
        let workspace = "/qualification/Bound Workspace"
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ["VIP_WORKSPACE": "/legacy", "PYTHONPATH": "/legacy/src"],
            bundleWorkspace: workspace
        )
        XCTAssertEqual(configuration.executable, "/bin/sh")
        XCTAssertEqual(configuration.arguments, [workspace + "/runtime/current/launchers/vip-runtime.sh", "personal-desktop"])
        XCTAssertEqual(configuration.environment["VIP_WORKSPACE"], workspace)
        XCTAssertNil(configuration.environment["PYTHONPATH"])
    }

    func testBoundWorkspaceRejectsDevelopmentOverrideAndRelativeBinding() {
        var settings = BridgeStartupSettings(pythonPath: "/unused/python", projectRoot: "/unused/project")
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: [:], bundleWorkspace: "relative"))
        settings.developmentRuntimeOverride = true
        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings,
            parentEnvironment: [:], bundleWorkspace: "/qualification"))
    }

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

    func testDevelopmentLauncherResolvesSelectedPythonEnvironmentFolder() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("vip-python-env-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        let bin = root.appendingPathComponent("bin", isDirectory: true)
        try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
        let executable = bin.appendingPathComponent("python3")
        try Data("#!/bin/sh\nexit 0\n".utf8).write(to: executable)
        try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: executable.path)

        var settings = BridgeStartupSettings(pythonPath: root.path, projectRoot: root.path)
        settings.developmentRuntimeOverride = true
        let configuration = try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:])

        XCTAssertEqual(configuration.executable, executable.path)
    }

    func testDevelopmentLauncherRejectsEnvironmentWithoutPythonExecutable() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("vip-python-empty-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)

        var settings = BridgeStartupSettings(pythonPath: root.path, projectRoot: root.path)
        settings.developmentRuntimeOverride = true

        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:]))
    }

    func testDevelopmentLauncherRejectsSearchableDirectoryNamedPython() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("vip-python-dir-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        try FileManager.default.createDirectory(at: root.appendingPathComponent("bin/python3"),
                                                withIntermediateDirectories: true)
        XCTAssertThrowsError(try resolveDevelopmentPythonExecutable(root.path))
    }

    func testDevelopmentLauncherRejectsNonExecutablePythonCandidate() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("vip-python-nonexec-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        let bin = root.appendingPathComponent("bin", isDirectory: true)
        try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
        let candidate = bin.appendingPathComponent("python3")
        try Data("not executable".utf8).write(to: candidate)
        try FileManager.default.setAttributes([.posixPermissions: 0o644], ofItemAtPath: candidate.path)

        var settings = BridgeStartupSettings(pythonPath: root.path, projectRoot: root.path)
        settings.developmentRuntimeOverride = true

        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:]))
    }

    func testDevelopmentLauncherRejectsPythonSymlinkOutsideSelectedEnvironment() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("vip-python-linked-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: root) }
        let env = root.appendingPathComponent("env", isDirectory: true)
        let outside = root.appendingPathComponent("outside", isDirectory: true)
        let bin = env.appendingPathComponent("bin", isDirectory: true)
        try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
        try FileManager.default.createDirectory(at: outside, withIntermediateDirectories: true)
        let externalPython = outside.appendingPathComponent("python3")
        try Data("#!/bin/sh\nexit 0\n".utf8).write(to: externalPython)
        try FileManager.default.setAttributes([.posixPermissions: 0o755], ofItemAtPath: externalPython.path)
        try FileManager.default.createSymbolicLink(at: bin.appendingPathComponent("python3"),
                                                   withDestinationURL: externalPython)

        var settings = BridgeStartupSettings(pythonPath: env.path, projectRoot: env.path)
        settings.developmentRuntimeOverride = true

        XCTAssertThrowsError(try makeBridgeLaunchConfiguration(settings: settings, parentEnvironment: [:]))
    }

    func testGeneratedSearchResponsePreservesNativePTS() throws {
        let data = Data(#"{"protocol_version":1,"request_id":"fixture","status":"OK","result":{"status":"OK","hits":[{"occurrence_id":"occ","window_fingerprint":"win","score":1.0000000238418578,"start_pts":0,"end_pts_exclusive":2,"timebase_num":1,"timebase_den":30}]}}"#.utf8)
        let reply = try JSONDecoder().decode(ManagedLibraryEnvelope.self, from: data).result
        XCTAssertEqual(reply?.hits?.first?.end_pts_exclusive, 2)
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

    func testPlaybackControllerMapsContiguousMultiSegmentSourceTimes() {
        let seg1 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 10, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let seg2 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 90, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 70, timescale: 30), duration: CMTime(value: 90, timescale: 30))
        )
        let mapped1 = PlaybackController.mapSourceOffsetToTarget(CMTime(value: 30, timescale: 30), segments: [seg1, seg2])
        XCTAssertEqual(mapped1, CMTime(value: 40, timescale: 30))
        let mapped2 = PlaybackController.mapSourceOffsetToTarget(CMTime(value: 75, timescale: 30), segments: [seg2, seg1])
        XCTAssertEqual(mapped2, CMTime(value: 85, timescale: 30))
        // Unmapped time beyond end fails closed
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(CMTime(value: 150, timescale: 30), segments: [seg1, seg2]))
    }

    func testPlaybackControllerFailsClosedOnGapsEmptyAndOverlappingSegments() {
        let seg1 = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 0, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let gapped = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 61, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 61, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let overlapping = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 59, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 59, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let empty = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 60, timescale: 30)),
            target: CMTimeRange(start: CMTime(value: 60, timescale: 30), duration: CMTime(value: 60, timescale: 30))
        )
        let probe = CMTime(value: 30, timescale: 30)
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: []))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, gapped]))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, overlapping]))
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(probe, segments: [seg1, empty]))
    }

    func testPlaybackControllerMapsFFmpegPresentationTimeThroughAVFoundationTargetTimeline() {
        let editListSegment = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 1024, timescale: 12_288),
                                duration: CMTime(value: 61_440, timescale: 12_288)),
            target: CMTimeRange(start: .zero,
                                duration: CMTime(value: 61_440, timescale: 12_288))
        )

        let target = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 0, timescale: 12_288), segments: [editListSegment]
        )

        XCTAssertEqual(target, CMTime.zero)
    }

    func testPlaybackControllerMapsNonzeroStreamOriginAfterLeadingEmptyEditListSegment() {
        let emptyEditList = PlaybackSegmentMapping(
            isEmpty: true,
            source: CMTimeRange(start: .zero, duration: .zero),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 5, timescale: 1))
        )
        let media = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: .zero, duration: CMTime(value: 4, timescale: 1)),
            target: CMTimeRange(start: CMTime(value: 5, timescale: 1), duration: CMTime(value: 4, timescale: 1))
        )

        let valid = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 5, timescale: 1), segments: [emptyEditList, media]
        )
        let empty = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 4, timescale: 1), segments: [emptyEditList, media]
        )

        XCTAssertEqual(CMTimeCompare(valid ?? .invalid, CMTime(value: 5, timescale: 1)), 0)
        XCTAssertNil(empty)
    }

    func testPlaybackControllerMapsObservedEditListFixtureFromFFmpegPTS() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_EDIT_LIST_FIXTURE_PATH"] else {
            throw XCTSkip("Generated edit-list fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let ffmpegPTS = CMTime(value: 0, timescale: 12_288)

        let target = PlaybackController.mapPresentationTimeToTarget(ffmpegPTS, trackSegments: segments)
        let mapped = try XCTUnwrap(target, "No playback target for the first frame")
        XCTAssertEqual(CMTimeCompare(mapped, .zero), 0)
        XCTAssertNil(PlaybackController.mapSourceOffsetToTarget(ffmpegPTS, trackSegments: segments))
    }

    func testPlaybackControllerCorrelatesDistinguishableGeneratedFramesWithNonzeroStreamOrigin() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_NONZERO_STREAM_FIXTURE_PATH"] else {
            throw XCTSkip("Generated nonzero-origin fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        ])
        reader.add(output)
        XCTAssertTrue(reader.startReading())

        let expected: [(Int64, String)] = [
            (81_920, "red"),
            (98_304, "green"),
            (114_688, "blue"),
            (131_072, "yellow"),
        ]
        var observed: [Int64: (UInt8, UInt8, UInt8)] = [:]
        while let sample = output.copyNextSampleBuffer() {
            let pts = CMSampleBufferGetPresentationTimeStamp(sample)
            guard let match = expected.first(where: { CMTimeCompare(CMTime(value: $0.0, timescale: 16_384), pts) == 0 }),
                  let pixel = CMSampleBufferGetImageBuffer(sample) else { continue }
            CVPixelBufferLockBaseAddress(pixel, .readOnly)
            let bytes = CVPixelBufferGetBaseAddress(pixel)!.assumingMemoryBound(to: UInt8.self)
            let stride = CVPixelBufferGetBytesPerRow(pixel)
            let x = CVPixelBufferGetWidth(pixel) / 2, y = CVPixelBufferGetHeight(pixel) / 2
            let address = bytes + y * stride + x * 4
            observed[match.0] = (address[0], address[1], address[2])
            CVPixelBufferUnlockBaseAddress(pixel, .readOnly)
        }
        XCTAssertEqual(reader.status, .completed)
        for (pts, colorName) in expected {
            let presentation = CMTime(value: pts, timescale: 16_384)
            let target = PlaybackController.mapPresentationTimeToTarget(presentation, trackSegments: segments)
            let mapped = try XCTUnwrap(target, "No playback target for PTS \(pts)")
            XCTAssertEqual(CMTimeCompare(mapped, presentation), 0)
            let color = try XCTUnwrap(observed[pts])
            switch colorName {
            case "red": XCTAssertTrue(color.0 < 40 && color.1 < 40 && color.2 > 200, "Unexpected red frame: \(color)")
            case "green": XCTAssertTrue(color.0 < 40 && color.1 > 90 && color.2 < 40, "Unexpected green frame: \(color)")
            case "blue": XCTAssertTrue(color.0 > 200 && color.1 < 40 && color.2 < 40, "Unexpected blue frame: \(color)")
            case "yellow": XCTAssertTrue(color.0 < 40 && color.1 > 200 && color.2 > 200, "Unexpected yellow frame: \(color)")
            default: XCTFail("Unknown expected color \(colorName)")
            }
        }
    }

    func testPlaybackControllerSeeksObservedVFRPresentationTimestamps() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIP_RC03_VFR_FIXTURE_PATH"] else {
            throw XCTSkip("Generated VFR fixture was not supplied for this qualification run.")
        }
        let asset = AVURLAsset(url: URL(fileURLWithPath: path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        let track = try XCTUnwrap(tracks.first)
        let segments = try await track.load(.segments)
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA,
        ])
        reader.add(output)
        XCTAssertTrue(reader.startReading())

        var presentationTimes: [CMTime] = []
        while let sample = output.copyNextSampleBuffer() {
            guard CMSampleBufferGetImageBuffer(sample) != nil else { continue }
            presentationTimes.append(CMSampleBufferGetPresentationTimeStamp(sample))
        }
        XCTAssertEqual(reader.status, .completed)
        presentationTimes = presentationTimes
            .filter { $0.isValid && $0.isNumeric && !$0.isIndefinite }
            .sorted { CMTimeCompare($0, $1) < 0 }
        XCTAssertGreaterThanOrEqual(presentationTimes.count, 5)
        let intervals = zip(presentationTimes, presentationTimes.dropFirst()).map {
            CMTimeSubtract($1, $0)
        }
        XCTAssertGreaterThan(Set(intervals.map { CMTimeConvertScale($0, timescale: 1_000_000, method: .roundHalfAwayFromZero).value }).count, 1,
                             "The fixture must exercise variable presentation intervals, not nominal-FPS arithmetic.")

        let item = AVPlayerItem(asset: asset)
        let player = AVPlayer(playerItem: item)
        defer { player.pause() }
        let ready = await PlaybackController.awaitReadyToPlay(item)
        XCTAssertTrue(ready)
        for presentationTime in presentationTimes {
            let target = try XCTUnwrap(PlaybackController.mapPresentationTimeToTarget(
                presentationTime, trackSegments: segments
            ), "Cannot map VFR PTS \(presentationTime) through \(segments.map { String(describing: $0.timeMapping) }).")
            XCTAssertEqual(CMTimeCompare(target, presentationTime), 0)
            let sought = await PlaybackController.seekWhenReady(player: player, to: target)
            XCTAssertTrue(sought, "AVPlayer must complete an exact-tolerance seek at each observed source-native presentation PTS.")
            XCTAssertEqual(CMTimeCompare(player.currentTime(), target), 0,
                           "AVPlayer must land on the requested source-native presentation PTS.")
        }
    }

    func testPlaybackControllerMapsNonzeroPresentationTimeAcrossContiguousTargetSegments() {
        let first = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 1024, timescale: 1000),
                                duration: CMTime(value: 2000, timescale: 1000)),
            target: CMTimeRange(start: .zero, duration: CMTime(value: 2, timescale: 1))
        )
        let second = PlaybackSegmentMapping(
            isEmpty: false,
            source: CMTimeRange(start: CMTime(value: 3024, timescale: 1000),
                                duration: CMTime(value: 3000, timescale: 1000)),
            target: CMTimeRange(start: CMTime(value: 2, timescale: 1), duration: CMTime(value: 3, timescale: 1))
        )

        let mapped = PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 3500, timescale: 1000), segments: [second, first]
        )
        XCTAssertNotNil(mapped)
        XCTAssertEqual(CMTimeCompare(mapped!, CMTime(value: 7, timescale: 2)), 0)
    }

    func testPlaybackControllerFailsClosedForPresentationGapsOverlapsAndWarpedSegments() {
        func segment(_ sourceStart: Int64, _ targetStart: Int64, _ duration: Int64,
                     targetDuration: Int64? = nil) -> PlaybackSegmentMapping {
            PlaybackSegmentMapping(
                isEmpty: false,
                source: CMTimeRange(start: CMTime(value: sourceStart, timescale: 1000),
                                    duration: CMTime(value: duration, timescale: 1000)),
                target: CMTimeRange(start: CMTime(value: targetStart, timescale: 1000),
                                    duration: CMTime(value: targetDuration ?? duration, timescale: 1000))
            )
        }

        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 1500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 1100, 1000)]
        ))
        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 1500, timescale: 1000), segments: [segment(1000, 0, 1000), segment(2000, 900, 1000)]
        ))
        XCTAssertNil(PlaybackController.mapPresentationTimeToTarget(
            CMTime(value: 500, timescale: 1000), segments: [segment(1000, 0, 1000, targetDuration: 900)]
        ))
    }

    @MainActor
    func testPlaybackControllerRejectsStaleTokenAndTracksSingleOwner() {
        let controller = PlaybackController()
        let ownerA = PlaybackPresentationOwner.candidate("personal-library:lib-1:gen-1:hit-a")
        let ownerB = PlaybackPresentationOwner.candidate("personal-library:lib-1:gen-1:hit-b")

        let tokenA = controller.beginPlayback(owner: ownerA)
        XCTAssertTrue(controller.isCurrent(token: tokenA, owner: ownerA))

        let tokenB = controller.beginPlayback(owner: ownerB)
        XCTAssertGreaterThan(tokenB, tokenA)
        XCTAssertFalse(controller.isCurrent(token: tokenA, owner: ownerA))
        XCTAssertTrue(controller.isCurrent(token: tokenB, owner: ownerB))

        controller.invalidate()
        XCTAssertFalse(controller.isCurrent(token: tokenB, owner: ownerB))
        XCTAssertNil(controller.currentOwner)
    }

    func testPlaybackControllerStrictBindingEligibilityFailsClosed() {
        XCTAssertFalse(PlaybackController.isBindingEligible(nil))
        XCTAssertFalse(PlaybackController.isBindingEligible(false))
        XCTAssertTrue(PlaybackController.isBindingEligible(true))
    }

    func testLibraryPlaybackDecodesExplicitSourceAndStreamOriginWhileKeepingRC02FieldsOptional() throws {
        let legacy = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(
            #"{"status":"OK","source_path":"/generated/clip.mp4","relative_pts":0,"timebase_num":1,"timebase_den":1000}"#.utf8
        ))
        XCTAssertNil(legacy.source_pts)
        XCTAssertNil(legacy.stream_start_pts)

        let explicit = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(
            #"{"status":"OK","source_path":"/generated/clip.mp4","source_pts":1024,"stream_start_pts":1024,"relative_pts":0,"timebase_num":1,"timebase_den":1000}"#.utf8
        ))
        XCTAssertEqual(explicit.source_pts, 1024)
        XCTAssertEqual(explicit.stream_start_pts, 1024)
    }

    func testPlaybackControllerAwaitReadyToPlayReturnsFalseWhenCancelled() async {
        let item = AVPlayerItem(url: URL(fileURLWithPath: "/nonexistent/vip-cancel-probe.mov"))
        let task = Task {
            await PlaybackController.awaitReadyToPlay(item)
        }
        try? await Task.sleep(for: .milliseconds(20))
        task.cancel()
        let ready = await task.value
        XCTAssertFalse(ready)
    }

    func testSavedCollectionReferenceFormattingAndErrorMapping() throws {
        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"fp-1","score":0.9,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        let ref = formatSavedCollectionReference(library: "lib-1", generation: "gen-2", hit: hit)
        XCTAssertEqual(ref, "lib-1:gen-2:occ-1:fp-1:10-20@1/30")
        let fallbackRef = formatSavedCollectionReference(library: "lib-1", generation: nil, hit: hit)
        XCTAssertEqual(fallbackRef, "lib-1:unknown:occ-1:fp-1:10-20@1/30")
        XCTAssertEqual(
            personalLibraryErrorMessage(BridgeError.operationFailure("COLLECTION_UNAVAILABLE")),
            "Local operation failed (COLLECTION_UNAVAILABLE). Refresh the library and try again."
        )
    }

    @MainActor
    func testPersonalCollectionCreateAndSaveSetSanitizedErrorOnInvalidInput() async throws {
        let model = DiscoveryModel()
        do {
            _ = try await model.createPersonalCollection(title: "   ")
            XCTFail("Expected invalidArguments error")
        } catch {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.invalidArguments))
        }

        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"fp-1","score":0.9,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        do {
            _ = try await model.savePersonalHitToCollection(collectionID: "", libraryID: "lib-1", generationID: "g1", hit: hit)
            XCTFail("Expected invalidArguments error")
        } catch {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.invalidArguments))
        }
    }

    @MainActor
    func testPersonalCollectionMutationsRejectBusyStateWithoutClearingActiveOperation() async throws {
        let model = DiscoveryModel()
        let activeOp = UUID()
        model.activeCollectionOperationID = activeOp
        model.isWorking = true

        do {
            _ = try await model.createPersonalCollection(title: "Draft")
            XCTFail("Expected staleOperation while another collection operation is active")
        } catch BridgeError.staleOperation {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.staleOperation))
        }

        let hit = try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: Data("""
        {"occurrence_id":"occ-1","window_fingerprint":"fp-1","score":0.9,"start_pts":10,"end_pts_exclusive":20,"timebase_num":1,"timebase_den":30}
        """.utf8))
        do {
            _ = try await model.savePersonalHitToCollection(
                collectionID: "col-1", libraryID: "lib-1", generationID: "g1",
                hit: hit, query: "jump", rank: 1, evidenceClass: "MATCHED"
            )
            XCTFail("Expected staleOperation while another collection operation is active")
        } catch BridgeError.staleOperation {
            XCTAssertEqual(model.personalCollectionError, personalLibraryErrorMessage(BridgeError.staleOperation))
        }

        XCTAssertTrue(model.isWorking)
        XCTAssertEqual(model.activeCollectionOperationID, activeOp)
    }

    @MainActor
    func testPersonalLibraryManagementModelReconcilesInterruptedJobAndRefreshesStatus() async throws {
        let interruptedJSON = Data(#"{"status":"OK","library_id":"lib-1","state":"INTERRUPTED_UNCERTAIN","job_id":"job-1","execution_id":"exec-1","completed":1,"total":2,"coverage":"PARTIAL","excluded":1,"availability":"AVAILABLE","can_index":true}"#.utf8)
        let failedAfterReconcileJSON = Data(#"{"status":"OK","library_id":"lib-1","state":"FAILED","job_id":"job-1","completed":1,"total":2,"coverage":"PARTIAL","excluded":1,"availability":"AVAILABLE","can_index":true,"error_code":"RECONCILED_AFTER_INTERRUPTION"}"#.utf8)
        let listJSON = Data(#"{"status":"OK","libraries":[{"library_id":"lib-1","name":"Clips"}]}"#.utf8)
        let reconcileReplyJSON = Data(#"{"status":"OK","library_id":"lib-1","state":"FAILED"}"#.utf8)

        let interruptedDetail = try JSONDecoder().decode(ManagedLibraryReply.self, from: interruptedJSON)
        try interruptedDetail.validateStatus(for: "lib-1")
        XCTAssertTrue(interruptedDetail.mayReconcile)
        XCTAssertFalse(interruptedDetail.mayStart)

        var recordedOps: [(BridgeOperation, [String: Any])] = []
        let libraryModel = PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1",
            detail: interruptedDetail
        ) { operation, args in
            recordedOps.append((operation, args))
            switch operation {
            case .library_reconcile:
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: reconcileReplyJSON)
            case .library_list:
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: listJSON)
            case .library_status:
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: failedAfterReconcileJSON)
            default:
                XCTFail("Unexpected operation \(operation)")
                throw BridgeError.unsupportedOperation
            }
        }

        let succeeded = await libraryModel.reconcileInterruptedJob()
        XCTAssertTrue(succeeded)
        XCTAssertEqual(recordedOps.map(\.0), [.library_reconcile, .library_list, .library_status])
        XCTAssertEqual(recordedOps[0].1["library_id"] as? String, "lib-1")
        XCTAssertEqual(recordedOps[0].1["job_id"] as? String, "job-1")
        XCTAssertEqual(recordedOps[0].1["execution_id"] as? String, "exec-1")
        XCTAssertEqual(libraryModel.detail?.state, "FAILED")
        XCTAssertTrue(libraryModel.detail?.mayStart == true)
        XCTAssertFalse(libraryModel.detail?.mayReconcile == true)
        XCTAssertFalse(libraryModel.busy)
    }

    @MainActor
    func testPersonalLibraryManagementModelReconcileOmitsMissingExecutionIDAndRejectsNonInterruptedState() async throws {
        let interruptedNoExec = try JSONDecoder().decode(
            ManagedLibraryReply.self,
            from: Data(#"{"status":"OK","library_id":"lib-1","state":"INTERRUPTED_UNCERTAIN","job_id":"job-2","completed":0,"total":2,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8)
        )
        var reconcileArgs: [String: Any]?
        let modelWithoutExec = PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1",
            detail: interruptedNoExec
        ) { operation, args in
            switch operation {
            case .library_reconcile:
                reconcileArgs = args
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(#"{"status":"OK","library_id":"lib-1","state":"FAILED"}"#.utf8))
            case .library_list:
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(#"{"status":"OK","libraries":[{"library_id":"lib-1","name":"Clips"}]}"#.utf8))
            case .library_status:
                return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(#"{"status":"OK","library_id":"lib-1","state":"FAILED","job_id":"job-2","completed":0,"total":2,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8))
            default:
                throw BridgeError.unsupportedOperation
            }
        }
        let ok = await modelWithoutExec.reconcileInterruptedJob()
        XCTAssertTrue(ok)
        XCTAssertEqual(reconcileArgs?["library_id"] as? String, "lib-1")
        XCTAssertEqual(reconcileArgs?["job_id"] as? String, "job-2")
        XCTAssertNil(reconcileArgs?["execution_id"])

        let runningDetail = try JSONDecoder().decode(
            ManagedLibraryReply.self,
            from: Data(#"{"status":"OK","library_id":"lib-1","state":"RUNNING","job_id":"job-3","completed":1,"total":2,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8)
        )
        XCTAssertFalse(runningDetail.mayReconcile)
        var called = false
        let runningModel = PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1",
            detail: runningDetail
        ) { _, _ in
            called = true
            throw BridgeError.unsupportedOperation
        }
        let rejected = await runningModel.reconcileInterruptedJob()
        XCTAssertFalse(rejected)
        XCTAssertFalse(called)
        XCTAssertEqual(runningModel.message, "No interrupted job is available to reconcile.")
    }
}

extension PersonalLibraryManagementTests {
    @MainActor
    func testStartupFailureSuggestsCheckingOtherClientsOnlyWhileListing() async {
        let model = PersonalLibraryManagementModel { _, _ in
            throw BridgeError.transportUncertain("/private/diagnostic")
        }
        _ = await model.perform(.library_list)
        XCTAssertTrue(model.message.contains("MCP"))
        XCTAssertFalse(model.message.contains("/private"))
        _ = await model.perform(.library_search, query: "dance")
        XCTAssertFalse(model.message.contains("MCP"))
        XCTAssertTrue(model.message.contains("uncertain"))
    }
}

extension PersonalLibraryManagementTests {
    @MainActor
    func testPersonalSearchTrimsOnlyOuterWhitespaceAndSkipsBlankRequests() async {
        var sent: [String] = []
        let model = PersonalLibraryManagementModel { _, args in
            sent.append(args["query"] as? String ?? "")
            throw BridgeError.invalidArguments
        }
        _ = await model.perform(.library_search, query: "   \n")
        _ = await model.perform(.library_search, query: "  Bale  sahnesi\n")
        XCTAssertEqual(sent, ["Bale  sahnesi"])
        XCTAssertFalse(model.busy)
    }
}

extension PersonalLibraryManagementTests {
    func testPersonalTimingUsesExactUngroupedTicksAndExclusiveEnd() {
        let hit = ManagedLibraryReply.Hit(occurrence_id: "a", window_fingerprint: "b",
            score: 0.5, start_pts: 245760, end_pts_exclusive: 368640,
            timebase_num: 1, timebase_den: 15360, evidence_class: "MATCHED")
        XCTAssertEqual(hit.windowTiming, "PTS 245760..<368640 · timebase 1/15360 · MATCHED")
    }
}

extension PersonalLibraryManagementTests {
    func testPlaybackFailuresOfferSpecificRecoveryWithoutPrivateDetails() {
        let cases = ["STALE_PLAYBACK_GENERATION": "index changed",
                     "STALE_PLAYBACK_SOURCE": "source file changed",
                     "LIBRARY_OFFLINE": "Reconnect",
                     "PLAYBACK_NOT_FOUND": "no longer available"]
        for (code, hint) in cases {
            XCTAssertTrue(personalPlaybackErrorMessage(BridgeError.operationFailure(code)).contains(hint))
        }
        XCTAssertFalse(personalPlaybackErrorMessage(BridgeError.operationFailure("/private/file")).contains("/private"))
    }
}

extension PersonalLibraryManagementTests {
    func testTimingDoesNotInventMatchForUnclassifiedSamples() {
        func timing(_ evidence: String?) -> String {
            ManagedLibraryReply.Hit(occurrence_id: "a", window_fingerprint: "b",
                score: 0, start_pts: -10, end_pts_exclusive: 50,
                timebase_num: 1, timebase_den: 600, evidence_class: evidence).windowTiming
        }
        XCTAssertEqual(timing(nil), "PTS -10..<50 · timebase 1/600")
        XCTAssertEqual(timing("MEASURED"), "PTS -10..<50 · timebase 1/600 · MEASURED")
    }

    func testValidateStatusAcceptsPreUnitZeroTotalAndFormatsErrorCode() throws {
        let cases: [(state: String, errorCode: String?, expectedSummaryFragment: String?)] = [
            ("FAILED", "STAGING_EXHAUSTED", "Staging Exhausted"),
            ("CANCELLED", nil, nil),
            ("INTERRUPTED_UNCERTAIN", "LIVE_OWNERSHIP_UNCONFIRMED", "Live Ownership Unconfirmed"),
        ]
        for entry in cases {
            let errorField = entry.errorCode.map { #","error_code":"\#($0)""# } ?? ""
            let json = #"{"status":"OK","library_id":"a","state":"\#(entry.state)","job_id":"j","completed":0,"total":0,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true\#(errorField)}"#
            let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
            try reply.validateStatus(for: "a")
            XCTAssertEqual(reply.total, 0)
            XCTAssertEqual(reply.completed, 0)
            XCTAssertEqual(reply.error_code, entry.errorCode)
            if let fragment = entry.expectedSummaryFragment {
                XCTAssertTrue(reply.summary.contains(fragment), "Expected summary '\(reply.summary)' to contain '\(fragment)'")
            }
        }
    }

    func testValidateStatusRejectsZeroTotalForActiveAndCompleteStates() throws {
        for state in ["QUEUED", "RUNNING", "CANCELLING", "COMPLETE"] {
            let json = #"{"status":"OK","library_id":"a","state":"\#(state)","job_id":"j","completed":0,"total":0,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#
            let reply = try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
            XCTAssertThrowsError(try reply.validateStatus(for: "a"), "Expected \(state) with total == 0 to fail validation")
        }
    }
}

extension PersonalLibraryManagementTests {
    func testDiscoverInlineRelinkPolicyCoversOfflinePlaybackPermissionAndActiveJobGuards() throws {
        func makeDetail(state: String, availability: String, jobID: String? = "job-1") throws -> ManagedLibraryReply {
            let jobField = jobID.map { #","job_id":"\#($0)""# } ?? ""
            let total = (state == "IDLE" || state == "PREPARING") ? 0 : 2
            let completed = state == "COMPLETE" ? total : 0
            let json = #"{"status":"OK","library_id":"lib-1","state":"\#(state)"\#(jobField),"completed":\#(completed),"total":\#(total),"coverage":"COMPLETE","availability":"\#(availability)","can_index":true}"#
            return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
        }

        let offlineIdle = try makeDetail(state: "IDLE", availability: "OFFLINE", jobID: nil)
        let availableIdle = try makeDetail(state: "IDLE", availability: "AVAILABLE", jobID: nil)
        XCTAssertTrue(PersonalLibraryRelinkPolicy.shouldShowDiscoverInlineRelink(
            detail: offlineIdle, playbackPermissionDenied: false
        ))
        XCTAssertTrue(PersonalLibraryRelinkPolicy.shouldShowDiscoverInlineRelink(
            detail: availableIdle, playbackPermissionDenied: true
        ))
        XCTAssertFalse(PersonalLibraryRelinkPolicy.shouldShowDiscoverInlineRelink(
            detail: availableIdle, playbackPermissionDenied: false
        ))

        // Enabled when OFFLINE and idle/terminal and not busy.
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isRelinkDisabled(
            detail: offlineIdle, libraryBusy: false, modelWorking: false
        ))
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isRelinkDisabled(
            detail: try makeDetail(state: "COMPLETE", availability: "OFFLINE"),
            libraryBusy: false, modelWorking: false
        ))
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isRelinkDisabled(
            detail: try makeDetail(state: "FAILED", availability: "OFFLINE"),
            libraryBusy: false, modelWorking: false
        ))

        // Disabled during active indexing, cancelling, interrupted, or busy states.
        for guardedState in ["PREPARING", "QUEUED", "RUNNING", "CANCELLING", "INTERRUPTED_UNCERTAIN"] {
            XCTAssertTrue(PersonalLibraryRelinkPolicy.isRelinkDisabled(
                detail: try makeDetail(state: guardedState, availability: "OFFLINE"),
                libraryBusy: false, modelWorking: false
            ), "Expected relink disabled in state \(guardedState)")
        }
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isRelinkDisabled(
            detail: offlineIdle, libraryBusy: true, modelWorking: false
        ))
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isRelinkDisabled(
            detail: offlineIdle, libraryBusy: false, modelWorking: true
        ))

        // Playback error classification for permission/offline errors.
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(
            BridgeError.operationFailure("LIBRARY_OFFLINE")
        ))
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(
            CocoaError(.fileReadNoPermission)
        ))
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(
            NSError(domain: NSPOSIXErrorDomain, code: Int(POSIXErrorCode.EACCES.rawValue))
        ))
        let wrappedPermission = NSError(
            domain: "AVFoundationErrorDomain",
            code: -11800,
            userInfo: [NSUnderlyingErrorKey: NSError(domain: NSCocoaErrorDomain, code: NSFileReadNoPermissionError)]
        )
        XCTAssertTrue(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(wrappedPermission))
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(
            BridgeError.operationFailure("STALE_PLAYBACK_GENERATION")
        ))
    }

    @MainActor
    func testPersonalLibraryCreateInvokesOnLibraryCreatedWithServerAssignedID() async throws {
        var createdLibraryIDs: [String] = []
        let libraryModel = PersonalLibraryManagementModel { operation, args in
            switch operation {
            case .library_create:
                XCTAssertEqual(args["path"] as? String, "/private/tmp/synth-folder")
                return try JSONDecoder().decode(
                    ManagedLibraryReply.self,
                    from: Data(#"{"status":"OK","library_id":"lib-created-99"}"#.utf8)
                )
            case .library_list:
                return try JSONDecoder().decode(
                    ManagedLibraryReply.self,
                    from: Data(#"{"status":"OK","libraries":[{"library_id":"lib-created-99","name":"Synth"}]}"#.utf8)
                )
            case .library_status:
                return try JSONDecoder().decode(
                    ManagedLibraryReply.self,
                    from: Data(#"{"status":"OK","library_id":"lib-created-99","state":"IDLE","completed":0,"total":0,"coverage":"UNPUBLISHED","availability":"AVAILABLE","can_index":true}"#.utf8)
                )
            default:
                XCTFail("Unexpected operation \(operation)")
                throw BridgeError.unsupportedOperation
            }
        }

        let succeeded = await libraryModel.perform(
            .library_create,
            path: "/private/tmp/synth-folder",
            onLibraryCreated: { createdLibraryIDs.append($0) }
        )

        XCTAssertTrue(succeeded)
        XCTAssertEqual(createdLibraryIDs, ["lib-created-99"])
        XCTAssertEqual(libraryModel.selection, "lib-created-99")
    }

    @MainActor
    func testWarmingAndStartupTimeoutErrorsShowAccurateGuidanceWithoutMultiClientHint() async {
        let timeoutModel = PersonalLibraryManagementModel { _, _ in
            throw BridgeError.transportUncertain("pipe_read_timeout")
        }
        _ = await timeoutModel.perform(.library_list)
        XCTAssertTrue(timeoutModel.message.contains("timed out"))
        XCTAssertTrue(timeoutModel.message.contains("warming up"))
        XCTAssertFalse(timeoutModel.message.contains("MCP"))
        XCTAssertFalse(timeoutModel.message.contains("pipe_read_timeout"))

        let warmingModel = PersonalLibraryManagementModel { _, _ in
            throw BridgeError.operationFailure("MODEL_WARMING")
        }
        _ = await warmingModel.perform(.library_search, query: "sunset")
        XCTAssertTrue(warmingModel.message.contains("warming up"))
        XCTAssertFalse(warmingModel.message.contains("MCP"))

        let ownerFailedModel = PersonalLibraryManagementModel { _, _ in
            throw BridgeError.operationFailure("OWNER_START_FAILED")
        }
        _ = await ownerFailedModel.perform(.library_search, query: "sunset")
        XCTAssertTrue(ownerFailedModel.message.contains("failed to start"))
    }
}

extension PersonalLibraryManagementTests {
    func testResolveSeekFailurePreservesPermissionErrorsForRelinkAndSanitizedMessage() {
        let permissionFixtures: [(underlying: NSError, leakedPath: String)] = [
            (
                NSError(
                    domain: NSCocoaErrorDomain,
                    code: NSFileReadNoPermissionError,
                    userInfo: [
                        NSFilePathErrorKey: "/Users/private/secret.mov",
                        NSLocalizedDescriptionKey: "No permission for /Users/private/secret.mov",
                    ]
                ),
                "/Users/private"
            ),
            (
                NSError(
                    domain: NSPOSIXErrorDomain,
                    code: Int(POSIXErrorCode.EACCES.rawValue),
                    userInfo: [NSLocalizedDescriptionKey: "Permission denied at /Volumes/Private/clip.mp4"]
                ),
                "/Volumes/Private"
            ),
        ]

        for fixture in permissionFixtures {
            let itemError = NSError(
                domain: AVFoundationErrorDomain,
                code: -11800,
                userInfo: [
                    NSUnderlyingErrorKey: fixture.underlying,
                    NSLocalizedDescriptionKey: "Failed to open \(fixture.leakedPath)/clip.mov",
                ]
            )
            let resolved = PlaybackController.resolveSeekFailure(itemError: itemError, isCancelled: false)
            let nsResolved = resolved as NSError
            XCTAssertEqual(nsResolved.domain, AVFoundationErrorDomain)
            XCTAssertEqual(nsResolved.code, -11800)
            XCTAssertTrue(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(resolved))

            let message = personalPlaybackErrorMessage(resolved)
            XCTAssertTrue(message.contains("Folder access"))
            XCTAssertTrue(message.contains("Relink folder"))
            XCTAssertFalse(message.contains(fixture.leakedPath))
        }
    }

    func testResolveSeekFailureHandlesNonPermissionNilAndCancelledCases() {
        let nonPermission = NSError(
            domain: AVFoundationErrorDomain,
            code: -11828,
            userInfo: [NSLocalizedDescriptionKey: "Cannot open /private/tmp/corrupt.mov"]
        )
        let resolvedNonPermission = PlaybackController.resolveSeekFailure(
            itemError: nonPermission, isCancelled: false
        )
        XCTAssertEqual((resolvedNonPermission as NSError).domain, AVFoundationErrorDomain)
        XCTAssertEqual((resolvedNonPermission as NSError).code, -11828)
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(resolvedNonPermission))
        let nonPermissionMessage = personalPlaybackErrorMessage(resolvedNonPermission)
        XCTAssertTrue(nonPermissionMessage.contains("Could not verify or play"))
        XCTAssertFalse(nonPermissionMessage.contains("/private/tmp"))

        let resolvedNil = PlaybackController.resolveSeekFailure(itemError: nil, isCancelled: false)
        XCTAssertEqual(resolvedNil as? PlaybackController.SeekError, .playbackUnavailable)
        XCTAssertFalse(PersonalLibraryRelinkPolicy.isPlaybackPermissionOrOfflineError(resolvedNil))
        XCTAssertTrue(personalPlaybackErrorMessage(resolvedNil).contains("Could not verify or play"))

        let cancelledNil = PlaybackController.resolveSeekFailure(itemError: nil, isCancelled: true)
        XCTAssertTrue(cancelledNil is CancellationError)

        let cancelledWithError = PlaybackController.resolveSeekFailure(
            itemError: nonPermission, isCancelled: true
        )
        XCTAssertTrue(cancelledWithError is CancellationError)
    }
}

extension PersonalLibraryManagementTests {
    private func decodeStatusReply(
        libraryID: String = "lib-1",
        state: String?,
        jobID: String? = "job-1",
        completed: Int?,
        total: Int?,
        coverage: String = "UNPUBLISHED",
        availability: String = "AVAILABLE"
    ) throws -> ManagedLibraryReply {
        var fields: [String] = [
            #""status":"OK""#,
            #""library_id":"\#(libraryID)""#,
            #""coverage":"\#(coverage)""#,
            #""availability":"\#(availability)""#,
            #""can_index":true"#
        ]
        if let state { fields.append(#""state":"\#(state)""#) }
        if let jobID { fields.append(#""job_id":"\#(jobID)""#) }
        if let completed { fields.append(#""completed":\#(completed)"#) }
        if let total { fields.append(#""total":\#(total)"#) }
        let json = "{\(fields.joined(separator: ","))}"
        return try JSONDecoder().decode(ManagedLibraryReply.self, from: Data(json.utf8))
    }

    func testIndexProgressPresentationCoversPreparingDeterminateAndHiddenStates() throws {
        let preparing = try decodeStatusReply(state: "PREPARING", completed: 0, total: 0)
        try preparing.validateStatus(for: "lib-1")
        XCTAssertEqual(preparing.indexProgressPresentation, .indeterminate)

        for activeState in ["QUEUED", "RUNNING", "CANCELLING"] {
            let active = try decodeStatusReply(state: activeState, completed: 2, total: 5)
            try active.validateStatus(for: "lib-1")
            XCTAssertEqual(active.indexProgressPresentation, .determinate(completed: 2, total: 5))
        }

        let missingCompleted = try decodeStatusReply(state: "RUNNING", completed: nil, total: 5)
        XCTAssertEqual(missingCompleted.indexProgressPresentation, .determinate(completed: 0, total: 5))

        let missingTotal = try decodeStatusReply(state: "PREPARING", completed: 0, total: nil)
        XCTAssertEqual(missingTotal.indexProgressPresentation, .hidden)

        let negativeTotal = try decodeStatusReply(state: "PREPARING", completed: 0, total: -1)
        XCTAssertEqual(negativeTotal.indexProgressPresentation, .hidden)

        for inactiveState in ["IDLE", "COMPLETE", "FAILED", "CANCELLED", "INTERRUPTED_UNCERTAIN", nil] {
            let jobID = inactiveState == "IDLE" ? nil : "job-1"
            let zeroTotal = try decodeStatusReply(state: inactiveState, jobID: jobID, completed: 0, total: 0)
            let positiveTotal = try decodeStatusReply(state: inactiveState, jobID: jobID, completed: 5, total: 5)
            XCTAssertEqual(zeroTotal.indexProgressPresentation, .hidden)
            XCTAssertEqual(positiveTotal.indexProgressPresentation, .hidden)
        }
    }

    private func decodeStandardListAndIndexReplies() throws -> (list: ManagedLibraryReply, index: ManagedLibraryReply) {
        let listReply = try JSONDecoder().decode(
            ManagedLibraryReply.self,
            from: Data(#"{"status":"OK","libraries":[{"library_id":"lib-1","name":"Clips"}]}"#.utf8)
        )
        let indexReply = try JSONDecoder().decode(
            ManagedLibraryReply.self,
            from: Data(#"{"status":"OK","library_id":"lib-1","state":"PREPARING"}"#.utf8)
        )
        return (listReply, indexReply)
    }

    @MainActor
    private func makeStatusObservationModel(
        pollDelay: Duration = .milliseconds(10),
        retryDelays: [Duration] = [.milliseconds(20), .milliseconds(40), .milliseconds(80)],
        statusSleep: @escaping PersonalLibraryManagementModel.SleepHandler,
        statusHandler: @escaping @MainActor (Int) throws -> ManagedLibraryReply
    ) throws -> PersonalLibraryManagementModel {
        let replies = try decodeStandardListAndIndexReplies()
        var statusCalls = 0
        return PersonalLibraryManagementModel(
            libraries: [ManagedLibraryReply.Item(library_id: "lib-1", name: "Clips")],
            selection: "lib-1",
            statusPollDelay: pollDelay,
            statusRetryDelays: retryDelays,
            manageHandler: { operation, _ in
            switch operation {
            case .library_index:
                return replies.index
            case .library_list:
                return replies.list
            case .library_status:
                statusCalls += 1
                return try statusHandler(statusCalls)
            default:
                throw BridgeError.unsupportedOperation
            }
            }, statusSleep: statusSleep
        )
    }

    @MainActor
    func testObserveStatusRecoversAfterTransientErrorsAndResetsFailureCount() async throws {
        let preparing = try decodeStatusReply(state: "PREPARING", completed: 0, total: 0)
        let running = try decodeStatusReply(state: "RUNNING", completed: 2, total: 4)
        let complete = try decodeStatusReply(state: "COMPLETE", completed: 4, total: 4, coverage: "COMPLETE")
        let statusOutcomes: [Result<ManagedLibraryReply, Error>] = [
            .success(preparing),
            .failure(BridgeError.operationFailure("BRIDGE_BUSY")),
            .failure(BridgeError.invalidPayload),
            .success(running),
            .failure(BridgeError.processExited),
            .success(complete)
        ]

        let pollDelay: Duration = .milliseconds(10)
        let retryDelays: [Duration] = [.milliseconds(20), .milliseconds(40), .milliseconds(80)]
        var recordedDelays: [Duration] = []
        var messageDuringRetry: [String] = []
        var statusCallCount = 0

        weak var weakModel: PersonalLibraryManagementModel?
        let model = try makeStatusObservationModel(
            pollDelay: pollDelay,
            retryDelays: retryDelays,
            statusSleep: { delay in
                recordedDelays.append(delay)
                messageDuringRetry.append(weakModel?.message ?? "")
                await Task.yield()
            },
            statusHandler: { call in
                statusCallCount = call
                let outcome = statusOutcomes[min(call - 1, statusOutcomes.count - 1)]
                return try outcome.get()
            }
        )
        weakModel = model

        let started = await model.perform(.library_index)
        XCTAssertTrue(started)
        await model.waitForStatusObservation()

        XCTAssertEqual(statusCallCount, 6)
        XCTAssertEqual(recordedDelays, [pollDelay, retryDelays[0], retryDelays[1], pollDelay, retryDelays[0]])
        XCTAssertEqual(messageDuringRetry, [
            "",
            PersonalLibraryManagementModel.transientStatusRetryMessage,
            PersonalLibraryManagementModel.transientStatusRetryMessage,
            "",
            PersonalLibraryManagementModel.transientStatusRetryMessage
        ])
        XCTAssertEqual(model.detail?.state, "COMPLETE")
        XCTAssertEqual(model.detail?.indexProgressPresentation, .hidden)
        XCTAssertEqual(model.message, "")
    }

    @MainActor
    func testObserveStatusSurfacesSanitizedErrorAndStopsAfterRetryLimit() async throws {
        let preparing = try decodeStatusReply(state: "PREPARING", completed: 0, total: 0)

        let pollDelay: Duration = .milliseconds(10)
        let retryDelays: [Duration] = [.milliseconds(20), .milliseconds(40), .milliseconds(80)]
        var recordedDelays: [Duration] = []
        var statusCallCount = 0

        let model = try makeStatusObservationModel(
            pollDelay: pollDelay,
            retryDelays: retryDelays,
            statusSleep: { delay in
                recordedDelays.append(delay)
                await Task.yield()
            },
            statusHandler: { call in
                statusCallCount = call
                if call == 1 { return preparing }
                throw BridgeError.operationFailure("/private/secret/path")
            }
        )

        let started = await model.perform(.library_index)
        XCTAssertTrue(started)
        await model.waitForStatusObservation()

        XCTAssertEqual(statusCallCount, 5)
        XCTAssertEqual(recordedDelays, [pollDelay, retryDelays[0], retryDelays[1], retryDelays[2]])
        XCTAssertEqual(model.detail?.state, "PREPARING")
        XCTAssertEqual(
            model.message,
            personalLibraryErrorMessage(BridgeError.operationFailure("/private/secret/path"))
        )
        XCTAssertFalse(model.message.contains("/private"))
    }

    @MainActor
    func testObserveStatusCancelsCleanlyOnInvalidation() async throws {
        let preparing = try decodeStatusReply(state: "PREPARING", jobID: "job-1", completed: 0, total: 0)
        let pollDelay: Duration = .milliseconds(10)
        let retryDelays: [Duration] = [.milliseconds(20), .milliseconds(40), .milliseconds(80)]

        var statusCalls = 0
        var recordedDelays: [Duration] = []
        weak var weakModel: PersonalLibraryManagementModel?
        let model = try makeStatusObservationModel(
            pollDelay: pollDelay,
            retryDelays: retryDelays,
            statusSleep: { delay in
                recordedDelays.append(delay)
                if recordedDelays.count == 2 {
                    weakModel?.invalidateStatusObservation()
                }
                try Task.checkCancellation()
            },
            statusHandler: { call in
                statusCalls = call
                if call == 1 { return preparing }
                throw BridgeError.processExited
            }
        )
        weakModel = model

        _ = await model.perform(.library_index)
        await model.waitForStatusObservation()

        XCTAssertEqual(statusCalls, 2)
        XCTAssertEqual(recordedDelays, [pollDelay, retryDelays[0]])
        XCTAssertEqual(model.message, PersonalLibraryManagementModel.transientStatusRetryMessage)
    }

    @MainActor
    func testObserveStatusStopsWhenLibrarySelectionChanges() async throws {
        let preparing = try decodeStatusReply(state: "PREPARING", jobID: "job-1", completed: 0, total: 0)

        var statusCalls = 0
        weak var weakModel: PersonalLibraryManagementModel?
        let model = try makeStatusObservationModel(
            statusSleep: { _ in
                weakModel?.selection = "lib-2"
                await Task.yield()
            },
            statusHandler: { call in
                statusCalls = call
                return preparing
            }
        )
        weakModel = model

        _ = await model.perform(.library_index)
        await model.waitForStatusObservation()

        XCTAssertEqual(statusCalls, 1)
    }

    @MainActor
    func testObserveStatusStopsWhenJobIsReplaced() async throws {
        let preparing = try decodeStatusReply(state: "PREPARING", jobID: "job-1", completed: 0, total: 0)
        let replacedJob = try decodeStatusReply(state: "RUNNING", jobID: "job-2", completed: 1, total: 4)

        var statusCalls = 0
        let model = try makeStatusObservationModel(
            statusSleep: { _ in
                await Task.yield()
            },
            statusHandler: { call in
                statusCalls = call
                return call == 1 ? preparing : replacedJob
            }
        )

        _ = await model.perform(.library_index)
        await model.waitForStatusObservation()

        XCTAssertEqual(statusCalls, 2)
        XCTAssertEqual(model.detail?.job_id, "job-1")
        XCTAssertEqual(model.detail?.state, "PREPARING")
    }
}
