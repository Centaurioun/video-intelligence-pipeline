import Foundation

// MARK: - Pure Generation-Owned Lifecycle State Machine

enum BridgeRetirementReason: Equatable, Sendable {
    case explicitStop
    case stopDuringStartup
    case configurationReplacement
    case quarantine
    case unexpectedExit
    case deinitShutdown
}

enum BridgeLifecycleState: Equatable, Sendable {
    case idle
    case starting(generation: BridgeGenerationID, configuration: BridgeLaunchConfiguration, stopRequested: Bool)
    case running(generation: BridgeGenerationID, configuration: BridgeLaunchConfiguration, inFlightRequestID: String?, stopRequested: Bool)
    case retiring(generation: BridgeGenerationID, reason: BridgeRetirementReason, stopRequested: Bool)
    case unresolved(generation: BridgeGenerationID, reason: BridgeRetirementReason)

    var activeGeneration: BridgeGenerationID? {
        switch self {
        case .idle:
            return nil
        case .starting(let g, _, _),
             .running(let g, _, _, _),
             .retiring(let g, _, _),
             .unresolved(let g, _):
            return g
        }
    }
}

enum StartTransitionEffect: Equatable, Sendable {
    case alreadyRunning(BridgeGenerationID)
    case launch(BridgeGenerationID, BridgeLaunchConfiguration)
    case retireBeforeReplace(BridgeGenerationID)
    case waitForTransition
    case reject(BridgeError)
}

enum CompleteStartEffect: Equatable, Sendable {
    case installed(BridgeGenerationID)
    case retireImmediately(BridgeGenerationID)
    case failedBeforeInstall
    case ignoredStale
}

enum AdmitExchangeEffect: Equatable, Sendable {
    case admitted(generation: BridgeGenerationID, requestID: String)
    case waitForInFlight
    case reject(BridgeError)
}

enum FinishExchangeEffect: Equatable, Sendable {
    case completedCleanly
    case claimRetirement(BridgeGenerationID, BridgeRetirementReason)
    case ignoredStale
}

enum StopTransitionEffect: Equatable, Sendable {
    case alreadyIdle
    case rejectedWrongGeneration
    case latchedDuringStart(BridgeGenerationID)
    case interruptInFlightAndWait(BridgeGenerationID)
    case claimRetirement(BridgeGenerationID, BridgeRetirementReason)
    case waitForExistingRetirement(BridgeGenerationID)
    case alreadyUnresolved(BridgeGenerationID)
}

enum CompleteRetirementResult: Equatable, Sendable {
    case retired(stopWasRequested: Bool)
    case unresolved
    case ignoredStale

    var isRetired: Bool {
        if case .retired = self { return true }
        return false
    }
}

enum ExitObservationEffect: Equatable, Sendable {
    case ignoredStale
    case deferToInFlightUnwind(BridgeGenerationID)
    case claimRetirement(BridgeGenerationID)
    case resolvedUnresolved(BridgeGenerationID)
    case alreadyRetiring(BridgeGenerationID)
}

struct BridgeLifecycleStateMachine: Sendable {
    private(set) var state: BridgeLifecycleState = .idle
    private var nextGenerationSequence: UInt64 = 0

    mutating func beginStart(configuration: BridgeLaunchConfiguration) -> StartTransitionEffect {
        switch state {
        case .idle:
            nextGenerationSequence &+= 1
            let gen = BridgeGenerationID(sequence: nextGenerationSequence)
            state = .starting(generation: gen, configuration: configuration, stopRequested: false)
            return .launch(gen, configuration)

        case .running(let gen, let currentConfig, let inFlight, let stopRequested):
            if stopRequested {
                return .reject(.stopped)
            }
            if currentConfig == configuration {
                return .alreadyRunning(gen)
            }
            if inFlight != nil {
                return .waitForTransition
            }
            state = .retiring(generation: gen, reason: .configurationReplacement, stopRequested: false)
            return .retireBeforeReplace(gen)

        case .starting(_, _, let stopRequested), .retiring(_, _, let stopRequested):
            if stopRequested {
                return .reject(.stopped)
            }
            return .waitForTransition

        case .unresolved(let gen, _):
            return .reject(.unresolvedRetirement(generation: gen))
        }
    }

    mutating func completeStart(generation: BridgeGenerationID, succeeded: Bool) -> CompleteStartEffect {
        guard case .starting(let currentGen, let config, let stopRequested) = state,
              currentGen == generation else {
            return .ignoredStale
        }
        if !succeeded {
            state = .idle
            return .failedBeforeInstall
        }
        if stopRequested {
            // Sticky stop arrived after physical child launch and before installation.
            state = .retiring(generation: generation, reason: .stopDuringStartup, stopRequested: true)
            return .retireImmediately(generation)
        }
        state = .running(generation: generation, configuration: config, inFlightRequestID: nil, stopRequested: false)
        return .installed(generation)
    }

    mutating func admitExchange(requestID: String) -> AdmitExchangeEffect {
        switch state {
        case .running(let gen, let config, let inFlight, let stopRequested):
            if stopRequested {
                return .reject(.stopped)
            }
            if inFlight != nil {
                return .waitForInFlight
            }
            state = .running(generation: gen, configuration: config, inFlightRequestID: requestID, stopRequested: false)
            return .admitted(generation: gen, requestID: requestID)

        case .idle:
            return .reject(.notRunning)

        case .starting, .retiring:
            return .reject(.stopped)

        case .unresolved(let gen, _):
            return .reject(.unresolvedRetirement(generation: gen))
        }
    }

    mutating func finishExchange(
        generation: BridgeGenerationID,
        requestID: String,
        requiresQuarantine: Bool
    ) -> FinishExchangeEffect {
        guard case .running(let currentGen, let config, let inFlight, let stopRequested) = state,
              currentGen == generation,
              inFlight == requestID else {
            return .ignoredStale
        }
        if stopRequested {
            state = .retiring(generation: generation, reason: .explicitStop, stopRequested: true)
            return .claimRetirement(generation, .explicitStop)
        }
        if requiresQuarantine {
            state = .retiring(generation: generation, reason: .quarantine, stopRequested: false)
            return .claimRetirement(generation, .quarantine)
        }
        state = .running(generation: generation, configuration: config, inFlightRequestID: nil, stopRequested: false)
        return .completedCleanly
    }

    mutating func requestStop(
        expectedGeneration: BridgeGenerationID? = nil,
        reason: BridgeRetirementReason = .explicitStop
    ) -> StopTransitionEffect {
        switch state {
        case .idle:
            return expectedGeneration == nil ? .alreadyIdle : .rejectedWrongGeneration

        case .starting(let gen, let config, _):
            if let expectedGeneration, expectedGeneration != gen {
                return .rejectedWrongGeneration
            }
            state = .starting(generation: gen, configuration: config, stopRequested: true)
            return .latchedDuringStart(gen)

        case .running(let gen, let config, let inFlight, _):
            if let expectedGeneration, expectedGeneration != gen {
                return .rejectedWrongGeneration
            }
            if inFlight != nil {
                state = .running(generation: gen, configuration: config, inFlightRequestID: inFlight, stopRequested: true)
                return .interruptInFlightAndWait(gen)
            }
            state = .retiring(generation: gen, reason: reason, stopRequested: true)
            return .claimRetirement(gen, reason)

        case .retiring(let gen, let existingReason, _):
            if let expectedGeneration, expectedGeneration != gen {
                return .rejectedWrongGeneration
            }
            state = .retiring(generation: gen, reason: existingReason, stopRequested: true)
            return .waitForExistingRetirement(gen)

        case .unresolved(let gen, _):
            if let expectedGeneration, expectedGeneration != gen {
                return .rejectedWrongGeneration
            }
            return .alreadyUnresolved(gen)
        }
    }

    mutating func claimExclusiveRecovery(
        generation: BridgeGenerationID,
        reason: BridgeRetirementReason
    ) -> Bool {
        guard case .running(let currentGen, _, let inFlight, _) = state,
              currentGen == generation,
              inFlight == nil else {
            return false
        }
        state = .retiring(generation: generation, reason: reason, stopRequested: false)
        return true
    }

    mutating func completeRetirementDetailed(
        generation: BridgeGenerationID,
        outcome: BridgeRetirementOutcome
    ) -> CompleteRetirementResult {
        switch state {
        case .retiring(let currentGen, let reason, let stopRequested):
            guard currentGen == generation else { return .ignoredStale }
            switch outcome {
            case .retired:
                state = .idle
                return .retired(stopWasRequested: stopRequested)
            case .unresolved:
                state = .unresolved(generation: generation, reason: reason)
                return .unresolved
            }
        case .unresolved(let currentGen, _):
            guard currentGen == generation else { return .ignoredStale }
            if case .retired = outcome {
                state = .idle
                return .retired(stopWasRequested: false)
            }
            return .unresolved
        default:
            return .ignoredStale
        }
    }

    mutating func completeRetirement(
        generation: BridgeGenerationID,
        outcome: BridgeRetirementOutcome
    ) -> Bool {
        completeRetirementDetailed(generation: generation, outcome: outcome).isRetired
    }

    mutating func observeChildExit(generation: BridgeGenerationID) -> ExitObservationEffect {
        switch state {
        case .idle, .starting:
            return .ignoredStale
        case .running(let currentGen, _, let inFlight, _):
            guard currentGen == generation else { return .ignoredStale }
            if inFlight != nil {
                // Do NOT call interruptIO() on child exit; let stdout drain any buffered bytes
                // and observe clean EOF so releaseExchangeSlot claims retirement.
                return .deferToInFlightUnwind(generation)
            }
            state = .retiring(generation: generation, reason: .unexpectedExit, stopRequested: false)
            return .claimRetirement(generation)
        case .retiring(let currentGen, _, _):
            guard currentGen == generation else { return .ignoredStale }
            return .alreadyRetiring(generation)
        case .unresolved(let currentGen, _):
            guard currentGen == generation else { return .ignoredStale }
            state = .idle
            return .resolvedUnresolved(generation)
        }
    }
}

// MARK: - Authoritative Serialized PythonBridge Coordinator

/// Single authoritative owner of bridge lifecycle, generation custody, and serialized NDJSON
/// request/response exchange. Never holds its internal lock across blocking I/O or process waits.
final class PythonBridge: @unchecked Sendable {
    private let condition = NSCondition()
    private var stateMachine = BridgeLifecycleStateMachine()
    private var sessions: [BridgeGenerationID: any BridgeChildSession] = [:]

    private let sessionFactory: any BridgeSessionFactory
    private let retirementTimeout: TimeInterval
    private let readTimeout: TimeInterval

    /// Deterministic test hook invoked after physical child creation and BEFORE lifecycle installation.
    var beforeInstallHook: (@Sendable (BridgeGenerationID) -> Void)?

    init(
        sessionFactory: any BridgeSessionFactory = ProcessBridgeSessionFactory(),
        retirementTimeout: TimeInterval = 5.0,
        readTimeout: TimeInterval = 30.0
    ) {
        self.sessionFactory = sessionFactory
        self.retirementTimeout = retirementTimeout
        self.readTimeout = readTimeout
    }

    deinit {
        stop(expectedGeneration: nil, reason: .deinitShutdown)
    }

    // MARK: - Observability

    var lifecycleState: BridgeLifecycleState {
        condition.lock()
        defer { condition.unlock() }
        return stateMachine.state
    }

    var currentGenerationID: BridgeGenerationID? {
        condition.lock()
        defer { condition.unlock() }
        return stateMachine.state.activeGeneration
    }

    var isCurrentProcessRunning: Bool {
        condition.lock()
        let gen = stateMachine.state.activeGeneration
        let session = gen.flatMap { sessions[$0] }
        condition.unlock()
        return session?.isRunning ?? false
    }

    var currentProcessIdentifier: Int32? {
        condition.lock()
        let gen = stateMachine.state.activeGeneration
        let session = gen.flatMap { sessions[$0] }
        condition.unlock()
        return session?.processIdentifier
    }

    // MARK: - Lifecycle Control

    func start(settings: BridgeStartupSettings) throws {
        let configuration = try makeValidatedBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: ProcessInfo.processInfo.environment
        )
        try start(configuration: configuration)
    }

    func start(configuration: BridgeLaunchConfiguration) throws {
        while true {
            condition.lock()
            let effect = stateMachine.beginStart(configuration: configuration)
            switch effect {
            case .alreadyRunning(let gen):
                let stillAlive = sessions[gen]?.isRunning ?? false
                if stillAlive {
                    condition.unlock()
                    return
                }
                // Child exited unexpectedly before exit observer ran; claim exclusive retirement.
                if stateMachine.claimExclusiveRecovery(generation: gen, reason: .unexpectedExit) {
                    let deadSession = sessions[gen]
                    condition.unlock()
                    let retired = performRetirement(generation: gen, session: deadSession)
                    guard retired else {
                        throw BridgeError.unresolvedRetirement(generation: gen)
                    }
                    continue
                }
                condition.wait()
                condition.unlock()
                continue

            case .waitForTransition:
                condition.wait()
                condition.unlock()
                continue

            case .reject(let error):
                condition.unlock()
                throw error

            case .retireBeforeReplace(let oldGen):
                let oldSession = sessions[oldGen]
                condition.unlock()
                let retirement = performRetirementDetailed(generation: oldGen, session: oldSession)
                switch retirement {
                case .retired(let stopWasRequested):
                    if stopWasRequested {
                        // Sticky stop arrived during replacement retirement; never launch genB.
                        throw BridgeError.stopped
                    }
                    // Loop back to launch replacement only AFTER retirement of oldGen is established.
                    continue
                case .unresolved, .ignoredStale:
                    throw BridgeError.unresolvedRetirement(generation: oldGen)
                }

            case .launch(let newGen, let cfg):
                let hook = beforeInstallHook
                condition.unlock()

                let launchedSession: any BridgeChildSession
                do {
                    launchedSession = try sessionFactory.launch(
                        generationID: newGen,
                        configuration: cfg,
                        onExit: { [weak self] exitedGen, _, _ in
                            self?.handleObservedExit(generation: exitedGen)
                        }
                    )
                } catch {
                    condition.lock()
                    _ = stateMachine.completeStart(generation: newGen, succeeded: false)
                    condition.broadcast()
                    condition.unlock()
                    throw error
                }

                // Store physical custody immediately before hook so any concurrent stop() can see it,
                // while lifecycle state remains `.starting` (not yet installed).
                condition.lock()
                sessions[newGen] = launchedSession
                condition.unlock()

                hook?(newGen)

                condition.lock()
                let installEffect = stateMachine.completeStart(generation: newGen, succeeded: true)
                condition.broadcast()
                condition.unlock()

                switch installEffect {
                case .installed:
                    return
                case .retireImmediately(let gen):
                    let retired = performRetirement(generation: gen, session: launchedSession)
                    if !retired {
                        throw BridgeError.unresolvedRetirement(generation: gen)
                    }
                    throw BridgeError.stopped
                case .failedBeforeInstall, .ignoredStale:
                    _ = launchedSession.terminateAndWait(timeout: retirementTimeout)
                    launchedSession.closeHandlesAfterUnwind()
                    throw BridgeError.stopped
                }
            }
        }
    }

    func stop() {
        _ = stop(expectedGeneration: nil, reason: .explicitStop)
    }

    @discardableResult
    func stop(expectedGeneration: BridgeGenerationID?, reason: BridgeRetirementReason = .explicitStop) -> Bool {
        var matchedTargetGeneration = false
        while true {
            condition.lock()
            if matchedTargetGeneration, let targetGen = expectedGeneration {
                // We already matched and latched/joined retirement for `targetGen`.
                // If the state machine has moved past `targetGen` (to `.idle` or a newer generation),
                // `targetGen` retired cleanly. If `.unresolved(targetGen)`, retirement failed.
                switch stateMachine.state {
                case .unresolved(let unresolvedGen, _) where unresolvedGen == targetGen:
                    condition.unlock()
                    return false
                case let currentState where currentState.activeGeneration != targetGen:
                    condition.unlock()
                    return true
                default:
                    break
                }
            }
            let effect = stateMachine.requestStop(expectedGeneration: expectedGeneration, reason: reason)
            switch effect {
            case .alreadyIdle:
                condition.unlock()
                return true

            case .rejectedWrongGeneration:
                condition.unlock()
                return false

            case .latchedDuringStart:
                matchedTargetGeneration = true
                condition.wait()
                condition.unlock()
                continue

            case .interruptInFlightAndWait(let gen):
                matchedTargetGeneration = true
                let session = sessions[gen]
                condition.unlock()
                session?.interruptIO()
                condition.lock()
                if stateMachine.state.activeGeneration == gen {
                    condition.wait(until: Date().addingTimeInterval(0.05))
                }
                condition.unlock()
                continue

            case .claimRetirement(let gen, _):
                let session = sessions[gen]
                condition.unlock()
                return performRetirement(generation: gen, session: session)

            case .waitForExistingRetirement:
                matchedTargetGeneration = true
                condition.wait()
                condition.unlock()
                continue

            case .alreadyUnresolved:
                condition.unlock()
                return false
            }
        }
    }

    private func handleObservedExit(generation: BridgeGenerationID) {
        condition.lock()
        let effect = stateMachine.observeChildExit(generation: generation)
        let session = sessions[generation]
        if case .resolvedUnresolved = effect {
            sessions.removeValue(forKey: generation)
            condition.broadcast()
            condition.unlock()
            session?.closeHandlesAfterUnwind()
            return
        }
        condition.broadcast()
        condition.unlock()

        switch effect {
        case .ignoredStale, .alreadyRetiring, .resolvedUnresolved, .deferToInFlightUnwind:
            return
        case .claimRetirement:
            _ = performRetirement(generation: generation, session: session)
        }
    }

    private func performRetirement(
        generation: BridgeGenerationID,
        session: (any BridgeChildSession)?
    ) -> Bool {
        performRetirementDetailed(generation: generation, session: session).isRetired
    }

    private func performRetirementDetailed(
        generation: BridgeGenerationID,
        session: (any BridgeChildSession)?
    ) -> CompleteRetirementResult {
        let outcome: BridgeRetirementOutcome
        if let session {
            outcome = session.terminateAndWait(timeout: retirementTimeout)
            if case .retired = outcome {
                session.closeHandlesAfterUnwind()
            }
        } else {
            outcome = .retired(exitStatus: nil, reason: nil)
        }

        condition.lock()
        let result = stateMachine.completeRetirementDetailed(generation: generation, outcome: outcome)
        if result.isRetired {
            sessions.removeValue(forKey: generation)
        }
        condition.broadcast()
        condition.unlock()
        return result
    }

    // MARK: - Serialized Typed Exchange

    func executeValidated(_ request: TypedBridgeRequest) throws -> ValidatedCommonEnvelope {
        // Stage 0: Pre-write validation BEFORE acquiring generation admission or touching pipes.
        try request.validateBeforeWrite()

        // Acquire exclusive serialized exchange slot on current running generation.
        let generation: BridgeGenerationID
        let session: any BridgeChildSession
        let requestID: String

        while true {
            condition.lock()
            let candidateGen = stateMachine.state.activeGeneration
            let candidateID = Self.makeRequestID(for: candidateGen)
            let effect = stateMachine.admitExchange(requestID: candidateID)
            switch effect {
            case .admitted(let gen, let admittedID):
                guard let liveSession = sessions[gen] else {
                    _ = stateMachine.finishExchange(generation: gen, requestID: admittedID, requiresQuarantine: true)
                    condition.broadcast()
                    condition.unlock()
                    throw BridgeError.notRunning
                }
                generation = gen
                session = liveSession
                requestID = admittedID
                condition.unlock()
            case .waitForInFlight:
                condition.wait()
                condition.unlock()
                continue
            case .reject(let error):
                condition.unlock()
                throw error
            }
            break
        }

        // Encode frame (checks 65,536-byte LF-inclusive limit before write).
        let frameBytes: Data
        do {
            frameBytes = try BridgeWireCodec.encodeRequestFrame(requestID: requestID, request: request)
        } catch {
            releaseExchangeSlot(generation: generation, requestID: requestID, requiresQuarantine: false)
            throw error
        }

        // Physical I/O executes completely OUTSIDE the lifecycle lock.
        do {
            try session.writeAll(frameBytes)
            let responseLine = try BridgeLineFramer.readSingleResponseLine(
                from: session,
                maxLineBytes: request.operation.maximumResponseBytes,
                readTimeout: readTimeout
            )
            let envelope = try BridgeWireCodec.validateCommonEnvelope(
                rawLineBytes: responseLine,
                expectedRequestID: requestID,
                maximumBytes: request.operation.maximumResponseBytes
            )
            try BridgeWireCodec.validateOperationPayload(envelope: envelope, request: request)

            // Valid synchronized response (including valid NO_MATCH, ABSTAIN, ERROR, UNAVAILABLE).
            releaseExchangeSlot(generation: generation, requestID: requestID, requiresQuarantine: false)
            return envelope
        } catch let bridgeError as BridgeError {
            releaseExchangeSlot(
                generation: generation,
                requestID: requestID,
                requiresQuarantine: bridgeError.requiresTransportQuarantine
            )
            throw bridgeError
        } catch {
            releaseExchangeSlot(generation: generation, requestID: requestID, requiresQuarantine: true)
            throw BridgeError.postWriteTransportUncertain(detail: error.localizedDescription)
        }
    }

    private func releaseExchangeSlot(
        generation: BridgeGenerationID,
        requestID: String,
        requiresQuarantine: Bool
    ) {
        condition.lock()
        let effect = stateMachine.finishExchange(
            generation: generation,
            requestID: requestID,
            requiresQuarantine: requiresQuarantine
        )
        let session = sessions[generation]
        condition.broadcast()
        condition.unlock()

        if case .claimRetirement(let gen, _) = effect {
            _ = performRetirement(generation: gen, session: session)
        }
    }

    private static func makeRequestID(for generation: BridgeGenerationID?) -> String {
        let seq = generation?.sequence ?? 0
        let randomSuffix = UUID().uuidString.replacingOccurrences(of: "-", with: "").prefix(16).lowercased()
        return "vip-\(seq)-\(randomSuffix)"
    }

    // MARK: - Complete Operation API (All 24 Python Operations)

    func search(query: String, topK: Int) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .search,
            arguments: ["query": .string(query), "top_k": .int(topK)]
        )).rawBytes
    }

    func searchHybrid(query: String, topK: Int = 10, perQueryTopK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchHybrid,
            arguments: ["query": .string(query), "top_k": .int(topK), "per_query_top_k": .int(perQueryTopK)]
        )).rawBytes
    }

    func searchVideo(query: String, topK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchVideo,
            arguments: ["query": .string(query), "top_k": .int(topK)]
        )).rawBytes
    }

    func searchVideoV2(query: String, topK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchVideoV2,
            arguments: ["query": .string(query), "top_k": .int(topK)]
        )).rawBytes
    }

    func searchPersonalLocal(query: String, topK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchPersonalLocal,
            arguments: ["query": .string(query), "top_k": .int(topK)]
        )).rawBytes
    }

    func searchPersonalLocalLibrary(query: String, topK: Int = 10) throws -> PersonalLocalSearchResponse {
        let envelope = try executeValidated(TypedBridgeRequest(
            operation: .searchPersonalLocalLibrary,
            arguments: ["query": .string(query), "top_k": .int(topK)]
        ))
        if let resultBytes = envelope.rawResultBytes {
            return try BridgeWireCodec.decodePersonalLocalSearchResponse(from: resultBytes)
        }
        return PersonalLocalSearchResponse(
            status: envelope.status.rawValue,
            error_code: envelope.outerErrorCode ?? envelope.innerErrorCode,
            query: nil,
            query_id: nil,
            snapshot_sha256: nil,
            query_sha256: nil,
            compatibility_sha256: nil,
            hits: []
        )
    }

    func searchByImage(referenceID: String, topK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchByImage,
            arguments: ["reference_id": .string(referenceID), "top_k": .int(topK)]
        )).rawBytes
    }

    func searchByVideo(referenceID: String, topK: Int = 10) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .searchByVideo,
            arguments: ["reference_id": .string(referenceID), "top_k": .int(topK)]
        )).rawBytes
    }

    func inspectVisualEvidence(
        candidates: [[String: JSONArgumentValue]],
        includeImages: Bool = false,
        requestSourceContextPreview: String? = nil
    ) throws -> Data {
        var args: [String: JSONArgumentValue] = [
            "candidates": .array(candidates.map { .object($0) }),
            "include_images": .bool(includeImages),
        ]
        if let preview = requestSourceContextPreview {
            args["request_source_context_preview"] = .string(preview)
        }
        return try executeValidated(TypedBridgeRequest(
            operation: .inspectVisualEvidence,
            arguments: args
        )).rawBytes
    }

    func detail(candidateRef: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .candidateDetail,
            arguments: ["candidate_ref": .string(candidateRef)]
        )).rawBytes
    }

    func sourcePlayback(candidateRef: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .sourcePlayback,
            arguments: ["candidate_ref": .string(candidateRef)]
        )).rawBytes
    }

    func cachedPreview(candidateRef: String, kind: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .cachedPreview,
            arguments: ["candidate_ref": .string(candidateRef), "preview_kind": .string(kind)]
        )).rawBytes
    }

    func similarity(candidateRef: String, mode: String, topK: Int) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .similarity,
            arguments: ["candidate_ref": .string(candidateRef), "mode": .string(mode), "top_k": .int(topK)]
        )).rawBytes
    }

    func library(limit: Int = 50, offset: Int = 0) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .library,
            arguments: ["limit": .int(limit), "offset": .int(offset)]
        )).rawBytes
    }

    func collectionList() throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionList,
            arguments: ["limit": .int(100), "offset": .int(0)]
        )).rawBytes
    }

    func collectionCreate(title: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionCreate,
            arguments: ["title": .string(title)]
        )).rawBytes
    }

    func collectionDetail(id: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionDetail,
            arguments: ["collection_id": .string(id)]
        )).rawBytes
    }

    func collectionRename(id: String, title: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionRename,
            arguments: ["collection_id": .string(id), "title": .string(title)]
        )).rawBytes
    }

    func collectionAddCandidate(collectionID: String, candidateRef: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionAddCandidate,
            arguments: ["collection_id": .string(collectionID), "candidate_ref": .string(candidateRef)]
        )).rawBytes
    }

    func collectionRemoveSelection(collectionID: String, selectionID: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .collectionRemoveSelection,
            arguments: ["collection_id": .string(collectionID), "selection_id": .string(selectionID)]
        )).rawBytes
    }

    func indexManager() throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .indexManager,
            arguments: [:]
        )).rawBytes
    }

    func indexManagerReconcile() throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .indexManagerReconcile,
            arguments: [:]
        )).rawBytes
    }

    /// Legacy occurrence-only playback (preserves N4 library playback contract without fabricating a revision pin).
    func sourceIdentityPlayback(occurrenceID: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .sourceIdentityPlayback,
            arguments: ["occurrence_id": .string(occurrenceID)],
            playbackVariant: .legacyOccurrenceOnly(occurrenceID: occurrenceID)
        )).rawBytes
    }

    /// Aggregate Personal Local exact-pair playback requiring exact `(occurrence_id, source_revision_id)`.
    func sourceIdentityPlaybackExactPair(
        occurrenceID: String,
        sourceRevisionID: String
    ) throws -> PersonalLocalPlaybackResponse {
        let envelope = try executeValidated(TypedBridgeRequest(
            operation: .sourceIdentityPlayback,
            arguments: [
                "occurrence_id": .string(occurrenceID),
                "source_revision_id": .string(sourceRevisionID),
            ],
            playbackVariant: .aggregateExactPair(
                occurrenceID: occurrenceID,
                sourceRevisionID: sourceRevisionID
            )
        ))
        if let resultBytes = envelope.rawResultBytes {
            return try BridgeWireCodec.decodePersonalLocalPlaybackResponse(from: resultBytes)
        }
        return PersonalLocalPlaybackResponse(
            status: envelope.status.rawValue,
            availability: "UNAVAILABLE",
            occurrence_id: nil,
            occurrence_identity_state: nil,
            custody_state: nil,
            source_revision_id: nil,
            source_locator: nil,
            playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: envelope.outerErrorCode ?? envelope.innerErrorCode
        )
    }

    func cachedPreviewIdentity(occurrenceID: String, kind: String) throws -> Data {
        try executeValidated(TypedBridgeRequest(
            operation: .cachedPreviewIdentity,
            arguments: ["occurrence_id": .string(occurrenceID), "preview_kind": .string(kind)]
        )).rawBytes
    }
}

// MARK: - Personal Local Adapter Over Shared PythonBridge (C02/C04 Compatibility)

@MainActor
final class PersonalLocalBridgeAdapter: PersonalLocalDiscoveryClient {
    private let bridge: PythonBridge
    private let settingsProvider: @MainActor () -> BridgeStartupSettings

    init(bridge: PythonBridge, settings: BridgeStartupSettings) {
        self.bridge = bridge
        self.settingsProvider = { settings }
    }

    init(bridge: PythonBridge, settingsProvider: @escaping @MainActor () -> BridgeStartupSettings) {
        self.bridge = bridge
        self.settingsProvider = settingsProvider
    }

    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
        try Task.checkCancellation()
        let settings = settingsProvider()
        // Fail closed before launching if the 6 trusted Personal Local startup fields are missing or invalid.
        guard let plConfig = settings.personalLocalLibraryConfig else {
            throw BridgeError.invalidStartupConfiguration("PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_REQUIRED")
        }
        try plConfig.validate()
        let bridge = self.bridge
        let envelope = try await runCancellableBridgeWork {
            try Task.checkCancellation()
            try bridge.start(settings: settings)
            return try bridge.executeValidated(TypedBridgeRequest(
                operation: .searchPersonalLocalLibrary,
                arguments: ["query": .string(query), "top_k": .int(topK)]
            ))
        }
        if let resultBytes = envelope.rawResultBytes {
            return try BridgeWireCodec.decodePersonalLocalSearchResponse(from: resultBytes)
        }
        return PersonalLocalSearchResponse(
            status: envelope.status.rawValue,
            error_code: envelope.outerErrorCode ?? envelope.innerErrorCode,
            query: nil,
            query_id: nil,
            snapshot_sha256: nil,
            query_sha256: nil,
            compatibility_sha256: nil,
            hits: []
        )
    }

    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
        try Task.checkCancellation()
        let settings = settingsProvider()
        let bridge = self.bridge
        let envelope = try await runCancellableBridgeWork {
            try Task.checkCancellation()
            try bridge.start(settings: settings)
            return try bridge.executeValidated(TypedBridgeRequest(
                operation: .sourceIdentityPlayback,
                arguments: [
                    "occurrence_id": .string(occurrenceID),
                    "source_revision_id": .string(sourceRevisionID),
                ],
                playbackVariant: .aggregateExactPair(
                    occurrenceID: occurrenceID,
                    sourceRevisionID: sourceRevisionID
                )
            ))
        }
        if let resultBytes = envelope.rawResultBytes {
            return try BridgeWireCodec.decodePersonalLocalPlaybackResponse(from: resultBytes)
        }
        return PersonalLocalPlaybackResponse(
            status: envelope.status.rawValue,
            availability: "UNAVAILABLE",
            occurrence_id: nil,
            occurrence_identity_state: nil,
            custody_state: nil,
            source_revision_id: nil,
            source_locator: nil,
            playback_identity_continuity: "NOT_ESTABLISHED",
            error_code: envelope.outerErrorCode ?? envelope.innerErrorCode
        )
    }

    /// Executes blocking bridge work off the main actor while propagating parent Task cancellation
    /// before launch so a cancelled caller never spawns a child process.
    private nonisolated func runCancellableBridgeWork<T: Sendable>(
        _ work: @escaping @Sendable () throws -> T
    ) async throws -> T {
        try Task.checkCancellation()
        let worker = Task.detached(priority: .userInitiated) {
            try Task.checkCancellation()
            return try work()
        }
        return try await withTaskCancellationHandler {
            try await worker.value
        } onCancel: {
            worker.cancel()
        }
    }
}
