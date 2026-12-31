import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

let maximumBridgeLineBytes = 65_536

private final class BridgeIOWorkBox<Value>: @unchecked Sendable {
    let work: () throws -> Value
    init(_ work: @escaping () throws -> Value) { self.work = work }
}

struct BridgeCorrelatedExchange: Sendable {
    let requestID: String
    let data: Data
}

/// Serializes all IO so a live reference context cannot be used concurrently or out of order.
final class PythonBridge: @unchecked Sendable {
    static let defaultOperationTimeout: TimeInterval = 5
    static let defaultStartupTimeout: TimeInterval = 15
    static let defaultModelOperationTimeout: TimeInterval = 60
    static let extendedTimeoutOperations: Set<String> = [
        "library_search",
        "library_playback",
        "search_personal_local_library",
        "source_identity_playback",
    ]

    private let controller: BridgeChildController
    private let ioWorker = DispatchQueue(label: "vip.bridge.io.\(UUID().uuidString)", qos: .userInitiated)
    private let operationOwnership = BridgeOperationOwnership()
    private let timeoutStateLock = NSLock()
    private var completedStartupGeneration: UUID?
    private let operationTimeout: TimeInterval
    private let startupTimeout: TimeInterval
    private let modelOperationTimeout: TimeInterval
    private let childExitTimeout: TimeInterval
    private let parentEnvironmentProvider: @Sendable () -> [String: String]

    init(
        controller: BridgeChildController = ProcessBridgeChildController(),
        operationTimeout: TimeInterval = PythonBridge.defaultOperationTimeout,
        startupTimeout: TimeInterval? = nil,
        modelOperationTimeout: TimeInterval? = nil,
        childExitTimeout: TimeInterval = 5,
        parentEnvironmentProvider: @escaping @Sendable () -> [String: String] = { ProcessInfo.processInfo.environment }
    ) {
        self.controller = controller
        self.operationTimeout = operationTimeout
        let usesDefaultTimeout = operationTimeout == Self.defaultOperationTimeout
        self.startupTimeout = startupTimeout ?? (usesDefaultTimeout ? Self.defaultStartupTimeout : operationTimeout)
        self.modelOperationTimeout = modelOperationTimeout ?? (usesDefaultTimeout ? Self.defaultModelOperationTimeout : operationTimeout)
        self.childExitTimeout = childExitTimeout
        self.parentEnvironmentProvider = parentEnvironmentProvider
    }

    func performOnIOWorker<Value>(_ work: @escaping () throws -> Value) async throws -> Value {
        let box = BridgeIOWorkBox(work)
        return try await withCheckedThrowingContinuation { continuation in
            ioWorker.async {
                do { continuation.resume(returning: try box.work()) }
                catch { continuation.resume(throwing: error) }
            }
        }
    }

    func start(settings: BridgeStartupSettings) throws {
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: parentEnvironmentProvider()
        )
        try start(configuration: configuration)
    }

    func start(configuration: BridgeLaunchConfiguration) throws {
        let transition = try beginTransition()
        do {
            _ = try launchOrReuseChild(configuration: configuration, transition: transition)
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
        } catch {
            let pending = operationOwnership.currentUninstalledChildGeneration()
            if pending != nil { operationOwnership.markTransitionUnresolved(.childExitTimedOut) }
            let active = operationOwnership.currentChildGeneration()
            if pending == nil, active == nil, !controller.isRunning {
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
            } else {
                _ = operationOwnership.finishTransition(
                    transition, configuration: operationOwnership.activeChildConfiguration(),
                    childRunning: controller.isRunning || pending != nil, success: false
                )
            }
            throw error
        }
    }

    func run(settings: BridgeStartupSettings, operation: String, arguments: [String: Any]) throws -> Data {
        try withConfigurationBoundExchange(settings: settings, operation: operation, arguments: arguments).data
    }

    func runCorrelated(settings: BridgeStartupSettings, operation: String,
                       arguments: [String: Any]) throws -> BridgeCorrelatedExchange {
        let exchange = try withConfigurationBoundExchange(settings: settings, operation: operation, arguments: arguments)
        return BridgeCorrelatedExchange(requestID: exchange.requestID, data: exchange.data)
    }

    func search(query: String, topK: Int) throws -> Data {
        try exchange(operation: "search", arguments: ["query": query, "top_k": topK])
    }

    func searchHybrid(query: String, topK: Int = 10, perQueryTopK: Int = 10) throws -> Data {
        try exchange(operation: "search_hybrid", arguments: [
            "query": query, "top_k": topK, "per_query_top_k": perQueryTopK,
        ])
    }

    func searchVideo(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video", arguments: ["query": query, "top_k": topK])
    }

    func searchVideoV2(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video_v2", arguments: ["query": query, "top_k": topK])
    }

    func searchActualPilotVideo(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_actual_pilot_video", arguments: ["query": query, "top_k": topK])
    }

    func searchActualPilotVideo(query: String, topK: Int = 10, settings: BridgeStartupSettings) throws -> Data {
        try run(settings: settings, operation: "search_actual_pilot_video", arguments: ["query": query, "top_k": topK])
    }

    func detail(candidateRef: String) throws -> Data {
        try exchange(operation: "candidate_detail", arguments: ["candidate_ref": candidateRef])
    }

    func sourcePlayback(candidateRef: String) throws -> Data {
        try exchange(operation: "source_playback", arguments: ["candidate_ref": candidateRef])
    }

    func cachedPreview(candidateRef: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview", arguments: [
            "candidate_ref": candidateRef, "preview_kind": kind,
        ])
    }

    func similarity(candidateRef: String, mode: String, topK: Int) throws -> Data {
        try exchange(operation: "similarity", arguments: [
            "candidate_ref": candidateRef, "mode": mode, "top_k": topK,
        ])
    }

    func library(limit: Int = 50, offset: Int = 0) throws -> Data {
        try exchange(operation: "library", arguments: ["limit": limit, "offset": offset])
    }

    func collectionList() throws -> Data {
        try exchange(operation: "collection_list", arguments: ["limit": 100, "offset": 0])
    }

    func collectionCreate(title: String) throws -> Data {
        try exchange(operation: "collection_create", arguments: ["title": title])
    }

    func collectionDetail(id: String) throws -> Data {
        try exchange(operation: "collection_detail", arguments: ["collection_id": id])
    }

    func collectionRename(id: String, title: String) throws -> Data {
        try exchange(operation: "collection_rename", arguments: ["collection_id": id, "title": title])
    }

    func collectionAddCandidate(collectionID: String, candidateRef: String) throws -> Data {
        try exchange(operation: "collection_add_candidate", arguments: [
            "collection_id": collectionID, "candidate_ref": candidateRef,
        ])
    }

    func collectionAddWindowReference(settings: BridgeStartupSettings, collectionID: String,
                                      hit: [String: Any]) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_add_window.rawValue, arguments: [
            "collection_id": collectionID, "hit": hit,
        ])
    }

    func collectionRemoveSelection(collectionID: String, selectionID: String) throws -> Data {
        try exchange(operation: "collection_remove_selection", arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func collectionListReferences(settings: BridgeStartupSettings, collectionID: String,
                                  limit: Int, offset: Int) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_list_references.rawValue, arguments: [
            "collection_id": collectionID, "limit": limit, "offset": offset,
        ])
    }

    func collectionSeekRequest(settings: BridgeStartupSettings, collectionID: String,
                               selectionID: String) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_seek_request.rawValue, arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func collectionRemoveWindow(settings: BridgeStartupSettings, collectionID: String,
                                selectionID: String) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_remove_window.rawValue, arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func indexManager() throws -> Data {
        try exchange(operation: "index_manager", arguments: [:])
    }

    func indexManagerReconcile() throws -> Data {
        try exchange(operation: "index_manager_reconcile", arguments: [:])
    }

    func searchPersonalLocalLibrary(query: String, topK: Int, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "search_personal_local_library", arguments: [
            "query": query, "top_k": topK,
        ])
    }

    func sourceIdentityPlayback(occurrenceID: String) throws -> Data {
        // An occurrence alone does not identify the exact source revision eligible for playback.
        // Keep this legacy entry point fail-closed before any bridge write.
        throw BridgeError.invalidArguments
    }

    func sourceIdentityPlayback(occurrenceID: String, sourceRevisionID: String, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "source_identity_playback", arguments: sourceIdentityPlaybackArguments(
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID
        ))
    }

    func cachedPreviewIdentity(occurrenceID: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview_identity", arguments: [
            "occurrence_id": occurrenceID, "preview_kind": kind,
        ])
    }

    func invalidatePresentation() { operationOwnership.invalidatePresentation() }

    func stop() -> BridgeShutdownDisposition {
        guard let transition = operationOwnership.beginStop(seconds: operationTimeout) else {
            return stopAfterDrainTimeout()
        }
        let activeGeneration = currentChildGeneration()
        let generation = activeGeneration ?? operationOwnership.currentUninstalledChildGeneration()
        if let failure = stopChild(generation, transition: transition) { return failure }
        if let generation {
            if activeGeneration != nil { clearActiveConfiguration(generation: generation) }
            else if !operationOwnership.reconcileUninstalledChild(generation: generation, transition: transition) {
                operationOwnership.markTransitionUnresolved(.unresolved)
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
                return .unresolved
            }
        }
        _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
        return .stopped
    }

    private func stopChild(_ generation: UUID?, transition: UUID) -> BridgeShutdownDisposition? {
        guard let generation else {
            return controller.isRunning ? failStop(.unresolved, transition: transition) : nil
        }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        guard exited, !controller.isRunning else { return failStop(.childExitTimedOut, transition: transition) }
        guard controller.cleanupAfterExit(generation: generation) else {
            return failStop(.unresolved, transition: transition)
        }
        return nil
    }

    private func failStop(_ reason: BridgeShutdownDisposition, transition: UUID) -> BridgeShutdownDisposition {
        operationOwnership.markTransitionUnresolved(reason)
        _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
        return reason
    }

    private var needsDrainRecovery: Bool {
        if operationOwnership.hasActiveExchange { return true }
        if operationOwnership.blockedDisposition != nil { return true }
        return operationOwnership.currentUninstalledChildGeneration() != nil
    }

    private func stopAfterDrainTimeout() -> BridgeShutdownDisposition {
        if needsDrainRecovery {
            let recovery = recoverAfterDrainTimeout()
            if recovery == .unresolved, operationOwnership.transitionInProgress { return .drainTimedOut }
            return recovery
        }
        return .drainTimedOut
    }

    private func exchange(operation: String, arguments: [String: Any]) throws -> Data {
        try exchangeWithRequestID(operation: operation, arguments: arguments).data
    }

    private func exchangeWithRequestID(operation: String, arguments: [String: Any]) throws -> (requestID: String, data: Data) {
        guard let ownershipToken = operationOwnership.beginExchange(seconds: operationTimeout) else { throw BridgeError.notRunning }
        let generation = currentChildGeneration()
        do {
            let response = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(ownershipToken) else { throw BridgeError.staleOperation }
            return response
        } catch {
            let corrupt = isBridgeCorruption(error)
            let current = operationOwnership.finishExchange(ownershipToken, terminal: corrupt)
            if current && corrupt { quarantineIfCorrupt(error, generation: generation, alreadyTerminal: true) }
            throw error
        }
    }

    private func withConfigurationBoundExchange(
        settings: BridgeStartupSettings,
        operation: String,
        arguments: [String: Any]
    ) throws -> (requestID: String, data: Data) {
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings, parentEnvironment: parentEnvironmentProvider()
        )
        let transition = try beginTransition()
        var operationToken: BridgeOperationOwnership.ExchangeToken?
        do {
            let generation = try launchOrReuseChild(configuration: configuration, transition: transition)
            guard operationOwnership.bindTransition(transition, configuration: configuration, childRunning: controller.isRunning),
                  let token = operationOwnership.beginTransitionExchange(transition, configuration: configuration) else {
                throw BridgeError.notRunning
            }
            operationToken = token
            let outcome = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(token) else { throw BridgeError.staleOperation }
            operationToken = nil
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
            return outcome
        } catch {
            finishFailedExchange(operationToken, error: error)
            reconcileTransitionFailure(transition, configuration: configuration, error: error)
            throw error
        }
    }

    private func finishFailedExchange(_ operationToken: BridgeOperationOwnership.ExchangeToken?, error: Error) {
        if let operationToken {
            let corrupt = isBridgeCorruption(error)
            _ = operationOwnership.finishExchange(operationToken, terminal: corrupt)
            if corrupt { quarantineIfCorrupt(error, generation: currentChildGeneration(), alreadyTerminal: true) }
        }
    }

    private func recordPendingChildFailure(_ error: Error) {
        if case BridgeError.childExitTimedOut = error { operationOwnership.markTransitionUnresolved(.childExitTimedOut) }
        if let pending = operationOwnership.currentUninstalledChildGeneration(),
           let current = operationOwnership.currentChildGeneration(), current != pending {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
        }
    }

    private func reconcileTransitionFailure(
        _ transition: UUID, configuration: BridgeLaunchConfiguration, error: Error
    ) {
        recordPendingChildFailure(error)
        if operationOwnership.currentChildGeneration() == nil,
           operationOwnership.currentUninstalledChildGeneration() == nil, !controller.isRunning {
            _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
            return
        }
        if isNonCorruptOperationError(error), controller.isRunning {
            _ = operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: true, success: true
            )
        } else {
            _ = operationOwnership.finishTransition(
                transition, configuration: nil, childRunning: controller.isRunning, success: false
            )
        }
    }

    /// One transaction owns configuration replacement from reservation through activation or exact retirement.
    private func launchOrReuseChild(configuration: BridgeLaunchConfiguration, transition: UUID) throws -> UUID {
        if operationOwnership.activeChildConfiguration() == configuration,
           let active = operationOwnership.currentChildGeneration(), controller.isRunning {
            return active
        }

        let generation = UUID()
        guard operationOwnership.reserveChildStart(
            transition: transition, generation: generation, configuration: configuration
        ) else { throw BridgeError.notRunning }

        try retirePreviousChild(transition: transition, generation: generation)
        do {
            let started = try controller.start(configuration: configuration, generation: generation)
            guard started == generation else { throw BridgeError.staleOperation }
            guard operationOwnership.installChild(
                transition: transition, generation: generation, configuration: configuration
            ) else {
                throw BridgeError.notRunning
            }
            return generation
        } catch {
            cleanFailedStart(transition: transition, generation: generation)
            throw error
        }
    }

    private func retirePreviousChild(transition: UUID, generation: UUID) throws {
        if let previous = operationOwnership.currentChildGeneration() {
            let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: previous)
            guard exited, !controller.isRunning, controller.cleanupAfterExit(generation: previous) else {
                _ = operationOwnership.cancelReservedChildStart(transition: transition, generation: generation)
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
                throw BridgeError.childExitTimedOut
            }
            guard operationOwnership.retireActiveForReplacement(transition: transition, generation: previous) else {
                operationOwnership.markTransitionUnresolved(.unresolved)
                throw BridgeError.lifecycleUnresolved
            }
        }
    }

    private func cleanFailedStart(transition: UUID, generation: UUID) {
        if operationOwnership.currentUninstalledChildGeneration() == generation {
            let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
            if exited, !controller.isRunning, controller.cleanupAfterExit(generation: generation) {
                _ = operationOwnership.reconcileUninstalledChild(generation: generation, transition: transition)
            } else {
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            }
        }
    }

    private func exchangeOnController(
        operation: String, arguments: [String: Any], generation: UUID?
    ) throws -> (requestID: String, data: Data) {
        guard controller.isRunning else { throw BridgeError.notRunning }
        guard let generation else { throw BridgeError.notRunning }
        let requestID = operationOwnership.nextRequestID(generation: generation)
        let bytes = try BridgeRequestContract.encode(requestID: requestID, operation: operation, arguments: arguments)
        let readTimeout = timeoutBudget(for: operation, isFirstExchange: isFirstExchange(for: generation))
        do { try controller.writeRequest(bytes, generation: generation) }
        catch { throw BridgeError.transportUncertain(String(describing: error)) }
        let response = try readExchange(generation: generation, timeout: readTimeout)
        try validateEnvelope(response, operation: operation, requestID: requestID)
        try validatePayload(response, operation: operation, requestID: requestID, arguments: arguments)
        markStartupCompleted(for: generation)
        return (requestID, response)
    }

    private func readExchange(generation: UUID, timeout: TimeInterval) throws -> Data {
        do { return try readResponse(generation: generation, timeout: timeout) }
        catch let error as BridgeError {
            switch error {
            case .notRunning, .processExited:
                throw BridgeError.transportUncertain(String(describing: error))
            default: throw error
            }
        } catch {
            throw BridgeError.transportUncertain(String(describing: error))
        }
    }

    private func validateEnvelope(_ response: Data, operation: String, requestID: String) throws {
        guard response.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
        var scanner = BridgeJSONSpanScanner(response)
        _ = try scanner.resultSpan(required: false)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: response)
        guard envelope.protocol_version == 1, envelope.request_id == requestID,
              ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
            throw BridgeError.responseMismatch
        }
        guard let typedOperation = BridgeOperation(rawValue: operation) else { throw BridgeError.unsupportedOperation }
        try BridgeResponseContract.validate(envelope, operation: typedOperation)
    }

    private func validatePayload(
        _ response: Data, operation: String, requestID: String, arguments: [String: Any]
    ) throws {
        switch operation {
        case "search_personal_local_library":
            guard let query = arguments["query"] as? String else { throw BridgeError.invalidPayload }
            _ = try decodePersonalLocalSearchResponse(
                from: response, expectedRequestID: requestID, submittedQuery: query,
                requestedTopK: arguments["top_k"] as? Int
            )
        case "search_actual_pilot_video":
            _ = try decodeActualPilotVideoSearchResponse(
                from: response, expectedRequestID: requestID,
                requestedTopK: arguments["top_k"] as? Int
            )
        case "source_identity_playback":
            guard let occurrenceID = arguments["occurrence_id"] as? String,
                  let sourceRevisionID = arguments["source_revision_id"] as? String else {
                throw BridgeError.invalidPayload
            }
            _ = try decodePersonalLocalPlaybackResponse(
                from: response, expectedRequestID: requestID, occurrenceID: occurrenceID,
                sourceRevisionID: sourceRevisionID
            )
        default: break
        }
    }

    private func recoverAfterDrainTimeout() -> BridgeShutdownDisposition {
        let activeGeneration = currentChildGeneration()
        guard let generation = activeGeneration ?? operationOwnership.currentUninstalledChildGeneration() else { return .unresolved }
        guard let recoveryOwner = operationOwnership.beginRecovery(generation: generation) else { return .unresolved }
        defer { _ = operationOwnership.finishRecovery(recoveryOwner) }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        guard exited else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            return .childExitTimedOut
        }
        guard controller.cleanupAfterExit(generation: generation), !controller.isRunning else {
            operationOwnership.markTransitionUnresolved(.unresolved)
            return .unresolved
        }
        let reconciled = activeGeneration != nil
            ? operationOwnership.reconcileChildExit(generation: generation, recovery: recoveryOwner)
            : operationOwnership.reconcilePendingChild(generation: generation, recovery: recoveryOwner)
        guard reconciled else { return .unresolved }
        return .drainTimedOut
    }

    private func beginTransition() throws -> UUID {
        if let transition = operationOwnership.beginTransition(seconds: operationTimeout) { return transition }
        guard operationOwnership.hasActiveExchange || operationOwnership.blockedDisposition != nil else {
            throw BridgeError.drainTimedOut
        }
        let recovery = recoverAfterDrainTimeout()
        guard recovery == .drainTimedOut,
              let retry = operationOwnership.beginTransition(seconds: 0) else { throw recovery.bridgeError }
        return retry
    }

    private func quarantineIfCorrupt(_ error: Error, generation: UUID?, alreadyTerminal: Bool = false) {
        guard !isNonCorruptOperationError(error), generation == currentChildGeneration() else { return }
        if case BridgeError.staleOperation = error { return }
        guard let generation, let recovery = operationOwnership.beginRecovery(generation: generation) else { return }
        defer { _ = operationOwnership.finishRecovery(recovery) }
        if !alreadyTerminal { operationOwnership.markTransitionUnresolved() }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        if exited, !controller.isRunning, controller.cleanupAfterExit(generation: generation) {
            _ = operationOwnership.reconcileChildExit(generation: generation, recovery: recovery)
        } else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
        }
    }

    private func isBridgeCorruption(_ error: Error) -> Bool {
        guard let bridgeError = error as? BridgeError else { return true }
        switch bridgeError {
        case .requestTooLarge, .unsupportedOperation, .invalidArguments, .invalidPythonEnvironment,
             .transportFailure, .operationFailure, .staleOperation:
            return false
        default:
            return true
        }
    }

    private func isNonCorruptOperationError(_ error: Error) -> Bool {
        guard let bridgeError = error as? BridgeError else { return false }
        switch bridgeError {
        case .requestTooLarge, .transportFailure, .operationFailure:
            return true
        default:
            return false
        }
    }

    private func clearActiveConfiguration(generation: UUID?) {
        operationOwnership.clearChild(generation: generation)
    }

    private func currentChildGeneration() -> UUID? {
        operationOwnership.currentChildGeneration()
    }

    func timeoutBudget(for operation: String, isFirstExchange: Bool) -> TimeInterval {
        let base = Self.extendedTimeoutOperations.contains(operation)
            ? modelOperationTimeout
            : operationTimeout
        return isFirstExchange ? max(base, startupTimeout) : base
    }

    private func isFirstExchange(for generation: UUID) -> Bool {
        timeoutStateLock.lock()
        defer { timeoutStateLock.unlock() }
        return completedStartupGeneration != generation
    }

    private func markStartupCompleted(for generation: UUID) {
        timeoutStateLock.lock()
        defer { timeoutStateLock.unlock() }
        completedStartupGeneration = generation
    }

    private func readResponse(generation: UUID, timeout: TimeInterval) throws -> Data {
        let deadline = DispatchTime.now() + timeout
        while true {
            if let line = try operationOwnership.takeResponseLine(generation: generation) { return line }
            let chunk = try controller.readChunk(generation: generation, deadline: deadline)
            guard !chunk.isEmpty else { throw BridgeError.processExited }
            try operationOwnership.appendResponseChunk(chunk, generation: generation)
        }
    }
}

func encodeBridgeRequest(requestID: String, operation: String, arguments: [String: Any]) throws -> Data {
    let request: [String: Any] = [
        "protocol_version": 1, "request_id": requestID, "operation": operation, "arguments": arguments,
    ]
    var bytes = try JSONSerialization.data(withJSONObject: request, options: [.sortedKeys])
    guard bytes.count + 1 <= maximumBridgeLineBytes else { throw BridgeError.requestTooLarge }
    bytes.append(0x0a)
    return bytes
}

enum BridgeError: LocalizedError {
    case notRunning, requestTooLarge, responseTooLarge, responseMismatch, processExited
    case invalidEnvelope, invalidPayload, transportFailure(String), transportUncertain(String), operationFailure(String)
    case unsupportedOperation, invalidArguments, invalidPythonEnvironment(String)
    case drainTimedOut, childExitTimedOut, staleOperation, lifecycleUnresolved
    var errorDescription: String? {
        switch self {
        case .notRunning: "The local search bridge is not running."
        case .requestTooLarge: "The request exceeded the bridge limit."
        case .responseTooLarge: "The bridge response exceeded the limit."
        case .responseMismatch: "The bridge response did not match this request."
        case .processExited: "The local search bridge stopped. Start it again to search."
        case .invalidEnvelope: "The bridge returned an invalid transport envelope."
        case .invalidPayload: "The Personal Local bridge returned an invalid result."
        case .unsupportedOperation: "The bridge operation is not supported by this client."
        case .invalidArguments: "The bridge request arguments do not match this operation."
        case .invalidPythonEnvironment(let detail): "The selected Python environment is invalid: \(detail)"
        case .transportFailure(let code): "The bridge transport failed: \(code)."
        case .transportUncertain(let detail): "The bridge transport became uncertain after request I/O began: \(detail)."
        case .operationFailure(let code): "The Personal Local operation failed: \(code)."
        case .drainTimedOut: "The current bridge operation did not drain within five seconds."
        case .childExitTimedOut: "The bridge process did not exit within five seconds."
        case .staleOperation: "The bridge operation completed after its presentation was invalidated."
        case .lifecycleUnresolved: "The bridge lifecycle is unresolved and remains closed to new operations."
        }
    }
}

enum BridgeShutdownDisposition: Equatable {
    case running
    case stopped
    case drainTimedOut
    case childExitTimedOut
    case unresolved
}

private extension BridgeShutdownDisposition {
    var bridgeError: BridgeError {
        switch self {
        case .drainTimedOut: .drainTimedOut
        case .childExitTimedOut: .childExitTimedOut
        case .unresolved: .lifecycleUnresolved
        case .running, .stopped: .notRunning
        }
    }
}
