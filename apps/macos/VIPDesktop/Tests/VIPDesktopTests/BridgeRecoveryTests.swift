import XCTest
@testable import VIPDesktop

final class BridgeRecoveryTests: XCTestCase {

    // MARK: - Deterministic Scripted Session Test Double (Preserves Exact Bytes)

    final class ScriptedSession: BridgeChildSession, @unchecked Sendable {
        let generationID: BridgeGenerationID
        let configuration: BridgeLaunchConfiguration
        let fakePID: Int32
        private let onExit: BridgeExitObserver

        private let lock = NSLock()
        private let readWake = DispatchSemaphore(value: 0)
        private var _isRunning = true
        private var _interrupted = false
        private var _handlesClosed = false
        private var _terminateCount = 0
        private var _writtenRequests: [Data] = []
        private var _retirementOutcome: BridgeRetirementOutcome = .retired(exitStatus: 0, reason: 1)
        private var _blockReads = false
        private var _scriptedResponder: ((Data, [String: Any]) -> BridgeReadChunk)?
        private var _pendingChunk: BridgeReadChunk?
        private var _onReadEntered: (() -> Void)?

        init(
            generationID: BridgeGenerationID,
            configuration: BridgeLaunchConfiguration,
            pid: Int32,
            onExit: @escaping BridgeExitObserver
        ) {
            self.generationID = generationID
            self.configuration = configuration
            self.fakePID = pid
            self.onExit = onExit
        }

        var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return _isRunning }
        var processIdentifier: Int32? { fakePID }
        var terminateCount: Int { lock.lock(); defer { lock.unlock() }; return _terminateCount }
        var handlesClosed: Bool { lock.lock(); defer { lock.unlock() }; return _handlesClosed }
        var writtenRequests: [Data] { lock.lock(); defer { lock.unlock() }; return _writtenRequests }

        func configure(
            retirementOutcome: BridgeRetirementOutcome = .retired(exitStatus: 0, reason: 1),
            blockReads: Bool = false,
            onReadEntered: (() -> Void)? = nil,
            responder: ((Data, [String: Any]) -> BridgeReadChunk)? = nil
        ) {
            lock.lock()
            _retirementOutcome = retirementOutcome
            _blockReads = blockReads
            _onReadEntered = onReadEntered
            _scriptedResponder = responder
            lock.unlock()
        }

        func simulateUnexpectedExit(status: Int32 = 1) {
            lock.lock()
            _isRunning = false
            lock.unlock()
            readWake.signal()
            onExit(generationID, status, .exit)
        }

        func writeAll(_ data: Data) throws {
            lock.lock()
            _writtenRequests.append(data)
            let responder = _scriptedResponder
            let running = _isRunning
            lock.unlock()
            guard running else { throw BridgeError.processExited }

            if let responder {
                let obj = (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:]
                let chunk = responder(data, obj)
                lock.lock()
                _pendingChunk = chunk
                lock.unlock()
                readWake.signal()
            }
        }

        func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk {
            lock.lock()
            let onEnter = _onReadEntered
            let shouldBlock = _blockReads
            let interrupted = _interrupted
            let pending = _pendingChunk
            _pendingChunk = nil
            lock.unlock()

            onEnter?()
            if interrupted { return .interrupted }
            if let pending, !shouldBlock { return pending }

            let waitRes = readWake.wait(timeout: .now() + timeout)
            lock.lock()
            let nowInterrupted = _interrupted
            let nowRunning = _isRunning
            let nextPending = _pendingChunk
            _pendingChunk = nil
            lock.unlock()

            if nowInterrupted { return .interrupted }
            if let nextPending { return nextPending }
            if !nowRunning { return .eof }
            return waitRes == .timedOut ? .timedOut : .eof
        }

        func interruptIO() {
            lock.lock()
            _interrupted = true
            lock.unlock()
            readWake.signal()
        }

        func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome {
            lock.lock()
            _terminateCount += 1
            let outcome = _retirementOutcome
            if case .retired = outcome {
                _isRunning = false
            }
            lock.unlock()
            interruptIO()
            return outcome
        }

        func closeHandlesAfterUnwind() {
            lock.lock()
            _handlesClosed = true
            lock.unlock()
        }
    }

    final class ScriptedSessionFactory: BridgeSessionFactory, @unchecked Sendable {
        private let lock = NSLock()
        private var nextPID: Int32 = 50_000
        private var _sessions: [ScriptedSession] = []
        private var configurator: ((Int, ScriptedSession) -> Void)?

        init(configurator: ((Int, ScriptedSession) -> Void)? = nil) {
            self.configurator = configurator
        }

        var launchedSessions: [ScriptedSession] {
            lock.lock(); defer { lock.unlock() }
            return _sessions
        }

        func launch(
            generationID: BridgeGenerationID,
            configuration: BridgeLaunchConfiguration,
            onExit: @escaping BridgeExitObserver
        ) throws -> any BridgeChildSession {
            lock.lock()
            nextPID += 1
            let pid = nextPID
            let index = _sessions.count
            let session = ScriptedSession(
                generationID: generationID,
                configuration: configuration,
                pid: pid,
                onExit: onExit
            )
            _sessions.append(session)
            let cfg = configurator
            lock.unlock()
            cfg?(index, session)
            return session
        }
    }

    private func cfg(_ tag: String) -> BridgeLaunchConfiguration {
        BridgeLaunchConfiguration(executable: "/usr/bin/python3", arguments: ["-m", "vip_fvs.bridge", tag], environment: [:])
    }

    // MARK: - 1. Pure Lifecycle State Machine Invariants

    func testStateMachineStickyStopDuringStartupRefusesInstallAndRetiresExactGeneration() {
        var sm = BridgeLifecycleStateMachine()
        let startEffect = sm.beginStart(configuration: cfg("A"))
        guard case .launch(let genA, _) = startEffect else {
            return XCTFail("Expected launch, got \(startEffect)")
        }

        // Stop arrives while starting (after physical child created, before install)
        let stopEffect = sm.requestStop()
        XCTAssertEqual(stopEffect, .latchedDuringStart(genA))

        // Startup completes -> MUST NOT install; must retire genA immediately!
        let completeEffect = sm.completeStart(generation: genA, succeeded: true)
        XCTAssertEqual(completeEffect, .retireImmediately(genA))

        // Queued admission cannot reopen stopped/retiring generation
        XCTAssertEqual(sm.admitExchange(requestID: "r1"), .reject(.stopped))

        // Retirement succeeds -> idle
        XCTAssertTrue(sm.completeRetirement(generation: genA, outcome: .retired(exitStatus: 0, reason: 1)))
        XCTAssertEqual(sm.state, .idle)
    }

    func testStateMachineBlocksReplacementWhenPreviousGenerationIsUnresolved() {
        var sm = BridgeLifecycleStateMachine()
        guard case .launch(let genA, _) = sm.beginStart(configuration: cfg("A")) else { return XCTFail() }
        XCTAssertEqual(sm.completeStart(generation: genA, succeeded: true), .installed(genA))

        // Request replacement with B -> must retire A first
        XCTAssertEqual(sm.beginStart(configuration: cfg("B")), .retireBeforeReplace(genA))

        // Timeout / unresolved retirement of A -> state becomes .unresolved(genA)
        XCTAssertFalse(sm.completeRetirement(generation: genA, outcome: .unresolved))
        XCTAssertEqual(sm.state, .unresolved(generation: genA, reason: .configurationReplacement))

        // Attempting to start B while A is unresolved MUST fail closed
        XCTAssertEqual(sm.beginStart(configuration: cfg("B")), .reject(.unresolvedRetirement(generation: genA)))

        // Late exit for A resolves custody back to .idle
        XCTAssertEqual(sm.observeChildExit(generation: genA), .resolvedUnresolved(genA))
        XCTAssertEqual(sm.state, .idle)
    }

    func testStateMachineFencesWrongGenerationStopDuplicateRecoveryAndLateExits() {
        var sm = BridgeLifecycleStateMachine()
        guard case .launch(let genA, _) = sm.beginStart(configuration: cfg("A")) else { return XCTFail() }
        XCTAssertEqual(sm.completeStart(generation: genA, succeeded: true), .installed(genA))
        XCTAssertEqual(sm.beginStart(configuration: cfg("B")), .retireBeforeReplace(genA))
        XCTAssertTrue(sm.completeRetirement(generation: genA, outcome: .retired(exitStatus: 0, reason: 1)))

        guard case .launch(let genB, _) = sm.beginStart(configuration: cfg("B")) else { return XCTFail() }
        XCTAssertEqual(sm.completeStart(generation: genB, succeeded: true), .installed(genB))

        // Wrong-generation stop for A must be rejected while B stays running
        XCTAssertEqual(sm.requestStop(expectedGeneration: genA), .rejectedWrongGeneration)
        // Late exit for A must be ignored
        XCTAssertEqual(sm.observeChildExit(generation: genA), .ignoredStale)
        // Exclusive recovery claim on A must fail
        XCTAssertFalse(sm.claimExclusiveRecovery(generation: genA, reason: .quarantine))

        // Exclusive recovery on B succeeds ONCE; duplicate claim fails
        XCTAssertTrue(sm.claimExclusiveRecovery(generation: genB, reason: .quarantine))
        XCTAssertFalse(sm.claimExclusiveRecovery(generation: genB, reason: .quarantine))
        // Competing stop while already retiring waits for existing owner
        XCTAssertEqual(sm.requestStop(expectedGeneration: genB), .waitForExistingRetirement(genB))
    }

    // MARK: - 2. Production PythonBridge Adversarial Challenges (A-J)

    func testStopDuringStartupBeforeInstallRetiresChildImmediately() {
        let factory = ScriptedSessionFactory()
        let bridge = PythonBridge(sessionFactory: factory)

        let stopDispatched = DispatchSemaphore(value: 0)
        bridge.beforeInstallHook = { [weak bridge] _ in
            let target = bridge
            DispatchQueue.global().async {
                stopDispatched.signal()
                target?.stop()
            }
            // Wait briefly for stop() to latch while still inside beforeInstallHook
            _ = stopDispatched.wait(timeout: .now() + 2.0)
            Thread.sleep(forTimeInterval: 0.02)
        }

        XCTAssertThrowsError(try bridge.start(configuration: cfg("A"))) { error in
            XCTAssertEqual(error as? BridgeError, .stopped)
        }
        XCTAssertEqual(factory.launchedSessions.count, 1)
        XCTAssertEqual(factory.launchedSessions[0].terminateCount, 1)
        XCTAssertTrue(factory.launchedSessions[0].handlesClosed)
        XCTAssertEqual(bridge.lifecycleState, .idle)
    }

    func testWrongGenerationStopDoesNotTouchReplacementGenerationB() throws {
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, obj in
                let reqID = obj["request_id"] as! String
                let body = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","result":{"status":"OK","candidates":[]}}"# + "\n"
                return .data(Data(body.utf8))
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        defer { bridge.stop() }

        try bridge.start(configuration: cfg("A"))
        let genA = try XCTUnwrap(bridge.currentGenerationID)

        try bridge.start(configuration: cfg("B"))
        let genB = try XCTUnwrap(bridge.currentGenerationID)
        XCTAssertNotEqual(genA, genB)
        XCTAssertEqual(factory.launchedSessions[0].terminateCount, 1)
        XCTAssertFalse(factory.launchedSessions[0].isRunning)

        // Wrong-generation cleanup for genA must fail and leave genB running
        XCTAssertFalse(bridge.stop(expectedGeneration: genA))
        XCTAssertTrue(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.currentGenerationID, genB)

        // genB still serves requests cleanly
        let data = try bridge.search(query: "arabesque", topK: 5)
        XCTAssertFalse(data.isEmpty)

        // Exact-generation stop for genB succeeds
        XCTAssertTrue(bridge.stop(expectedGeneration: genB))
        XCTAssertFalse(bridge.isCurrentProcessRunning)
        XCTAssertEqual(bridge.lifecycleState, .idle)
    }

    func testBlockedIOUnwindsCleanlyOnConcurrentStop() throws {
        let readEntered = DispatchSemaphore(value: 0)
        let factory = ScriptedSessionFactory { _, session in
            session.configure(blockReads: true, onReadEntered: {
                readEntered.signal()
            })
        }
        let bridge = PythonBridge(sessionFactory: factory, retirementTimeout: 2.0, readTimeout: 10.0)
        try bridge.start(configuration: cfg("blocked"))

        final class ErrorBox: @unchecked Sendable {
            private let lock = NSLock()
            private var _error: Error?
            var error: Error? {
                get { lock.lock(); defer { lock.unlock() }; return _error }
                set { lock.lock(); _error = newValue; lock.unlock() }
            }
        }
        let exchangeDone = expectation(description: "blocked exchange unwound")
        let errorBox = ErrorBox()
        DispatchQueue.global().async {
            do {
                _ = try bridge.search(query: "blocked-query", topK: 5)
            } catch {
                errorBox.error = error
            }
            exchangeDone.fulfill()
        }

        XCTAssertEqual(readEntered.wait(timeout: .now() + 2.0), .success)
        bridge.stop()
        wait(for: [exchangeDone], timeout: 3.0)

        guard let bridgeError = errorBox.error as? BridgeError else {
            return XCTFail("Expected BridgeError, got \(String(describing: errorBox.error))")
        }
        XCTAssertTrue(bridgeError.mayHaveBeenExecutedOrDebited)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertTrue(factory.launchedSessions[0].handlesClosed)
    }

    func testContradictoryNominalSuccessEnvelopeQuarantinesTransportAtomically() throws {
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, obj in
                let reqID = obj["request_id"] as! String
                // Contradictory: outer status OK with outer error_code!
                let body = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","error_code":"CONTRADICTORY","result":{"status":"OK","candidates":[]}}"# + "\n"
                return .data(Data(body.utf8))
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        try bridge.start(configuration: cfg("corrupt"))

        XCTAssertThrowsError(try bridge.search(query: "q", topK: 5)) { error in
            guard case BridgeError.protocolViolation(.contradictoryEnvelope) = error else {
                return XCTFail("Expected contradictoryEnvelope, got \(error)")
            }
        }
        // Transport must have been quarantined and retired BEFORE admission reopened
        XCTAssertEqual(factory.launchedSessions[0].terminateCount, 1)
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertThrowsError(try bridge.search(query: "q2", topK: 5)) { error in
            XCTAssertEqual(error as? BridgeError, .notRunning)
        }
    }

    func testAuthorizationDenialKeepsSynchronizedTransportHealthyAndReusable() throws {
        var callCount = 0
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, obj in
                callCount += 1
                let reqID = obj["request_id"] as! String
                if callCount == 1 {
                    let denied = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"ERROR","result":{"status":"ERROR","error_code":"PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED","hits":[]}}"# + "\n"
                    return .data(Data(denied.utf8))
                }
                let ok = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","result":{"status":"OK","candidates":[]}}"# + "\n"
                return .data(Data(ok.utf8))
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        defer { bridge.stop() }
        try bridge.start(configuration: cfg("auth-denial"))

        let deniedResp = try bridge.searchPersonalLocalLibrary(query: "test", topK: 5)
        XCTAssertEqual(deniedResp.status, "ERROR")
        XCTAssertEqual(deniedResp.error_code, "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED")
        // Healthy child must NOT have been killed!
        XCTAssertTrue(bridge.isCurrentProcessRunning)
        XCTAssertEqual(factory.launchedSessions[0].terminateCount, 0)

        // Subsequent request succeeds on the SAME generation
        _ = try bridge.search(query: "follow-up", topK: 5)
        XCTAssertEqual(factory.launchedSessions.count, 1)
    }

    func testLegacyOccurrenceOnlyAndAggregateExactPairPlaybackAreDistinct() throws {
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, obj in
                let reqID = obj["request_id"] as! String
                let args = obj["arguments"] as! [String: Any]
                let occ = args["occurrence_id"] as! String
                // Return rev-server-1 regardless of what was requested so aggregate mismatch can be tested
                let body = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","result":{"status":"OK","availability":"AVAILABLE","source_locator":"/tmp/original.mp4","occurrence_id":"\#(occ)","occurrence_identity_state":"VERIFIED","custody_state":"PRESERVED","source_revision_id":"rev-server-1","playback_identity_continuity":"NOT_ESTABLISHED"}}"# + "\n"
                return .data(Data(body.utf8))
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        defer { bridge.stop() }
        try bridge.start(configuration: cfg("playback"))

        // 1. Legacy occurrence-only succeeds without fabricating a revision pin
        let legacyData = try bridge.sourceIdentityPlayback(occurrenceID: "occ-1")
        XCTAssertFalse(legacyData.isEmpty)
        let firstReqObj = try JSONSerialization.jsonObject(with: factory.launchedSessions[0].writtenRequests[0]) as! [String: Any]
        let firstArgs = firstReqObj["arguments"] as! [String: Any]
        XCTAssertNil(firstArgs["source_revision_id"], "Legacy playback must not fabricate source_revision_id")

        // 2. Aggregate exact-pair matching rev-server-1 succeeds
        let exact = try bridge.sourceIdentityPlaybackExactPair(occurrenceID: "occ-1", sourceRevisionID: "rev-server-1")
        XCTAssertEqual(exact.source_revision_id, "rev-server-1")
        XCTAssertEqual(exact.source_locator, "/tmp/original.mp4")

        // 3. Aggregate exact-pair with mismatched revision fails closed and quarantines
        XCTAssertThrowsError(
            try bridge.sourceIdentityPlaybackExactPair(occurrenceID: "occ-1", sourceRevisionID: "rev-expected-different")
        ) { error in
            guard case BridgeError.protocolViolation(.invalidOperationPayload) = error else {
                return XCTFail("Expected invalidOperationPayload on revision mismatch, got \(error)")
            }
        }
    }

    func testPostWriteChildExitReturnsUncertainErrorWithZeroAutoRetry() throws {
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, _ in
                session.simulateUnexpectedExit(status: 9)
                return .eof
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        try bridge.start(configuration: cfg("crash"))

        XCTAssertThrowsError(try bridge.searchPersonalLocalLibrary(query: "debit-sensitive", topK: 5)) { error in
            guard let bridgeError = error as? BridgeError else {
                return XCTFail("Expected BridgeError, got \(error)")
            }
            XCTAssertTrue(bridgeError.mayHaveBeenExecutedOrDebited)
        }
        // Exactly 1 launch and 1 written request -> ZERO automatic retries!
        XCTAssertEqual(factory.launchedSessions.count, 1)
        XCTAssertEqual(factory.launchedSessions[0].writtenRequests.count, 1)
    }

    @MainActor
    func testPersonalLocalBridgeAdapterIntegratesWithPersonalLocalDiscoveryModel() async throws {
        let query = "ballet leap"
        let querySHA = BridgeWireCodec.sha256Hex(query)
        let factory = ScriptedSessionFactory { _, session in
            session.configure(responder: { _, obj in
                let reqID = obj["request_id"] as! String
                let op = obj["operation"] as! String
                if op == "search_personal_local_library" {
                    let body = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","result":{"status":"OK","operation":"personal-local-library-search","query_id":"q-1","snapshot_sha256":"\#(String(repeating: "1", count: 64))","query_sha256":"\#(querySHA)","compatibility_sha256":"\#(String(repeating: "2", count: 64))","hits":[{"rank":1,"score":0.88,"generation_id":"gen-1","revision_id":"rev-1","row_id":1,"expected_ordinal":0,"window_fingerprint":"fp-1","occurrence_id":"occ-1","source_revision_id":"srev-1","source_sha256":"\#(String(repeating: "3", count: 64))","stream_index":0,"start_pts":-500,"end_pts_exclusive":9007199254740995,"timebase_num":1,"timebase_den":1000,"processor_receipt":{"v":"1"},"policy":{"local":true},"evidence_class":"MATCHED","binding_eligible":true}]}}"# + "\n"
                    return .data(Data(body.utf8))
                }
                let playback = #"{"protocol_version":1,"request_id":"\#(reqID)","status":"OK","result":{"status":"OK","availability":"AVAILABLE","source_locator":"/tmp/original-clip.mp4","occurrence_id":"occ-1","occurrence_identity_state":"VERIFIED","custody_state":"PRESERVED","source_revision_id":"srev-1","playback_identity_continuity":"NOT_ESTABLISHED"}}"# + "\n"
                return .data(Data(playback.utf8))
            })
        }
        let bridge = PythonBridge(sessionFactory: factory)
        defer { bridge.stop() }
        let settings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            personalLocalLibraryAuthorizationRecordPath: "/tmp/auth-record.json",
            expectedPersonalLocalLibraryAuthorizationSHA256: String(repeating: "a", count: 64),
            personalLocalLibraryModelRoot: "/tmp/model-root",
            personalLocalLibraryModelRevision: "rev-001",
            personalLocalLibraryWeightsSHA256: String(repeating: "b", count: 64),
            personalLocalLibraryProcessorDigest: String(repeating: "c", count: 64)
        )
        let adapter = PersonalLocalBridgeAdapter(bridge: bridge, settings: settings)
        let plModel = PersonalLocalDiscoveryModel()
        plModel.query = query
        await plModel.search(using: adapter)

        XCTAssertEqual(plModel.hits.count, 1)
        XCTAssertEqual(plModel.hits[0].start_pts, -500)
        XCTAssertEqual(plModel.hits[0].end_pts_exclusive, 9_007_199_254_740_995)

        let playbackResp = try await adapter.playOriginalSource(occurrenceID: "occ-1", sourceRevisionID: "srev-1")
        XCTAssertEqual(playbackResp.source_locator, "/tmp/original-clip.mp4")
        XCTAssertEqual(factory.launchedSessions.count, 1, "Shared PythonBridge must serve both search and playback on one session")
    }

    func testStopWithExpectedGenerationReturnsTrueWhenMatchingGenerationRetiresFromInFlight() throws {
        let readEntered = DispatchSemaphore(value: 0)
        let factory = ScriptedSessionFactory { _, session in
            session.configure(blockReads: true, onReadEntered: {
                readEntered.signal()
            })
        }
        let bridge = PythonBridge(sessionFactory: factory, retirementTimeout: 2.0, readTimeout: 10.0)
        try bridge.start(configuration: cfg("inflight-exact-stop"))
        let genA = try XCTUnwrap(bridge.currentGenerationID)

        let exchangeDone = expectation(description: "in-flight exchange unwound")
        DispatchQueue.global().async {
            _ = try? bridge.search(query: "blocked", topK: 5)
            exchangeDone.fulfill()
        }

        XCTAssertEqual(readEntered.wait(timeout: .now() + 2.0), .success)
        // Exact-generation stop on matching in-flight genA MUST return true once genA retires cleanly.
        let stopped = bridge.stop(expectedGeneration: genA)
        wait(for: [exchangeDone], timeout: 3.0)

        XCTAssertTrue(stopped, "stop(expectedGeneration: genA) must return true when genA actually retired")
        XCTAssertEqual(bridge.lifecycleState, .idle)
        XCTAssertEqual(factory.launchedSessions[0].terminateCount, 1)
    }

    func testStopDuringConfigurationReplacementAbortsReplacementAndNeverLaunchesGenB() throws {
        let retireEntered = DispatchSemaphore(value: 0)
        let allowRetireComplete = DispatchSemaphore(value: 0)

        final class BlockingRetireSession: BridgeChildSession, @unchecked Sendable {
            let generationID: BridgeGenerationID
            let configuration: BridgeLaunchConfiguration
            let retireEntered: DispatchSemaphore
            let allowRetireComplete: DispatchSemaphore
            private let lock = NSLock()
            private var _running = true
            var isRunning: Bool { lock.lock(); defer { lock.unlock() }; return _running }
            var processIdentifier: Int32? { 55_001 }

            init(
                generationID: BridgeGenerationID,
                configuration: BridgeLaunchConfiguration,
                retireEntered: DispatchSemaphore,
                allowRetireComplete: DispatchSemaphore
            ) {
                self.generationID = generationID
                self.configuration = configuration
                self.retireEntered = retireEntered
                self.allowRetireComplete = allowRetireComplete
            }

            func writeAll(_ data: Data) throws {}
            func readChunk(maxBytes: Int, timeout: TimeInterval) throws -> BridgeReadChunk { .eof }
            func interruptIO() {}
            func terminateAndWait(timeout: TimeInterval) -> BridgeRetirementOutcome {
                retireEntered.signal()
                _ = allowRetireComplete.wait(timeout: .now() + 3.0)
                lock.lock()
                _running = false
                lock.unlock()
                return .retired(exitStatus: 0, reason: 1)
            }
            func closeHandlesAfterUnwind() {}
        }

        final class CountingFactory: BridgeSessionFactory, @unchecked Sendable {
            let retireEntered: DispatchSemaphore
            let allowRetireComplete: DispatchSemaphore
            private let lock = NSLock()
            private var _launchCount = 0
            var launchCount: Int { lock.lock(); defer { lock.unlock() }; return _launchCount }

            init(retireEntered: DispatchSemaphore, allowRetireComplete: DispatchSemaphore) {
                self.retireEntered = retireEntered
                self.allowRetireComplete = allowRetireComplete
            }

            func launch(
                generationID: BridgeGenerationID,
                configuration: BridgeLaunchConfiguration,
                onExit: @escaping BridgeExitObserver
            ) throws -> any BridgeChildSession {
                lock.lock()
                _launchCount += 1
                lock.unlock()
                return BlockingRetireSession(
                    generationID: generationID,
                    configuration: configuration,
                    retireEntered: retireEntered,
                    allowRetireComplete: allowRetireComplete
                )
            }
        }

        let factory = CountingFactory(retireEntered: retireEntered, allowRetireComplete: allowRetireComplete)
        let bridge = PythonBridge(sessionFactory: factory)
        try bridge.start(configuration: cfg("A"))
        let genA = try XCTUnwrap(bridge.currentGenerationID)

        final class Box: @unchecked Sendable {
            private let lock = NSLock()
            private var _error: Error?
            var error: Error? {
                get { lock.lock(); defer { lock.unlock() }; return _error }
                set { lock.lock(); _error = newValue; lock.unlock() }
            }
        }
        let cfgB = cfg("B")
        let replaceError = Box()
        let replaceDone = expectation(description: "replacement start finished")
        DispatchQueue.global().async {
            do {
                try bridge.start(configuration: cfgB)
            } catch {
                replaceError.error = error
            }
            replaceDone.fulfill()
        }

        // Wait until start(B) has transitioned genA into .retiring
        XCTAssertEqual(retireEntered.wait(timeout: .now() + 2.0), .success)

        let stopResult = Box()
        let stopDone = expectation(description: "concurrent stop finished")
        DispatchQueue.global().async {
            let ok = bridge.stop(expectedGeneration: genA)
            stopResult.error = ok ? nil : BridgeError.staleGeneration
            stopDone.fulfill()
        }

        // Give stop() a moment to latch stopRequested on .retiring(genA), then release retirement
        Thread.sleep(forTimeInterval: 0.03)
        allowRetireComplete.signal()

        wait(for: [replaceDone, stopDone], timeout: 3.0)
        XCTAssertEqual(replaceError.error as? BridgeError, .stopped, "Stop during replacement must abort launch of genB")
        XCTAssertNil(stopResult.error, "stop(expectedGeneration: genA) joining retirement must return true")
        XCTAssertEqual(factory.launchCount, 1, "genB must NEVER be launched after stop() during replacement")
        XCTAssertEqual(bridge.lifecycleState, .idle)
    }

    @MainActor
    func testPersonalLocalBridgeAdapterFailsClosedWhenSixStartupFieldsMissing() async {
        let factory = ScriptedSessionFactory()
        let bridge = PythonBridge(sessionFactory: factory)
        let incompleteSettings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index"
        )
        let adapter = PersonalLocalBridgeAdapter(bridge: bridge, settings: incompleteSettings)

        do {
            _ = try await adapter.searchPersonalLocalLibrary(query: "ballet", topK: 5)
            XCTFail("Expected invalidStartupConfiguration when all 6 Personal Local startup fields are missing")
        } catch let error as BridgeError {
            if case .invalidStartupConfiguration(let detail) = error {
                XCTAssertTrue(detail.contains("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_REQUIRED"))
            } else {
                XCTFail("Unexpected BridgeError: \(error)")
            }
        } catch {
            XCTFail("Unexpected error: \(error)")
        }
        XCTAssertEqual(factory.launchedSessions.count, 0, "Fail-closed startup validation must not launch any child")
    }

    @MainActor
    func testPersonalLocalBridgeAdapterRespectsTaskCancellationBeforeLaunch() async {
        let factory = ScriptedSessionFactory()
        let bridge = PythonBridge(sessionFactory: factory)
        let validSettings = BridgeStartupSettings(
            pythonPath: "/usr/bin/python3",
            projectRoot: "/tmp/project",
            manifestPath: "/tmp/manifest.json",
            indexRoot: "/tmp/index",
            personalLocalLibraryAuthorizationRecordPath: "/tmp/auth-record.json",
            expectedPersonalLocalLibraryAuthorizationSHA256: String(repeating: "a", count: 64),
            personalLocalLibraryModelRoot: "/tmp/model-root",
            personalLocalLibraryModelRevision: "rev-001",
            personalLocalLibraryWeightsSHA256: String(repeating: "b", count: 64),
            personalLocalLibraryProcessorDigest: String(repeating: "c", count: 64)
        )
        let adapter = PersonalLocalBridgeAdapter(bridge: bridge, settings: validSettings)

        let task = Task<Void, Error> { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            _ = try await adapter.searchPersonalLocalLibrary(query: "ballet", topK: 5)
        }
        do {
            _ = try await task.value
            XCTFail("Expected CancellationError when task is cancelled before launch")
        } catch is CancellationError {
            // Expected
        } catch {
            XCTFail("Expected CancellationError, got \(error)")
        }
        XCTAssertEqual(factory.launchedSessions.count, 0, "Cancelled task must never launch a child process")
    }
}
