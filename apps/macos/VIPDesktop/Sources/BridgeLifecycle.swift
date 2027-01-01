import Foundation

final class BridgeLifecycleCoordinator: @unchecked Sendable {
    struct ExchangeToken {
        fileprivate let id: UUID
        fileprivate let presentationGeneration: UInt64
    }

    struct RecoveryToken: Equatable {
        let id: UUID
        let generation: UUID
        let admissionWasOpen: Bool
    }

    private let condition = NSCondition()
    private var activeExchange: ExchangeToken?
    private var activeTransition: UUID?
    private var activeStopTransition: UUID?
    private var stopRequested = false
    private var recoveryOwner: RecoveryToken?
    private var presentationGeneration: UInt64 = 0
    private var admissionOpen = false
    private var childRunning = false
    private var unresolved = false
    private var terminalChildExited = false
    private var activeConfiguration: BridgeLaunchConfiguration?
    private var shutdownState: BridgeShutdownDisposition = .stopped
    private var activeChildGeneration: UUID?
    private var childHasResponded = false
    private var pendingChildGeneration: UUID?
    private var pendingConfiguration: BridgeLaunchConfiguration?
    private var responseBufferGeneration: UUID?
    private var responseBuffer = Data()

    @discardableResult
    func installChild(transition: UUID, generation: UUID, configuration: BridgeLaunchConfiguration) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, pendingChildGeneration == generation,
              pendingConfiguration == configuration,
              !unresolved, !stopRequested, recoveryOwner == nil, activeChildGeneration == nil else { return false }
        if responseBufferGeneration != generation { responseBuffer.removeAll(keepingCapacity: true) }
        responseBufferGeneration = generation
        activeChildGeneration = generation
        childHasResponded = false
        activeConfiguration = configuration
        pendingChildGeneration = nil
        pendingConfiguration = nil
        unresolved = false
        return true
    }

    @discardableResult
    func reserveChildStart(transition: UUID, generation: UUID, configuration: BridgeLaunchConfiguration) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, pendingChildGeneration == nil,
              !unresolved, !stopRequested, recoveryOwner == nil else { return false }
        pendingChildGeneration = generation
        pendingConfiguration = configuration
        admissionOpen = false
        shutdownState = .unresolved
        condition.broadcast()
        return true
    }

    func activeChildConfiguration() -> BridgeLaunchConfiguration? {
        condition.lock(); defer { condition.unlock() }
        return activeConfiguration
    }

    @discardableResult
    func retireActiveForReplacement(transition: UUID, generation: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, activeChildGeneration == generation,
              pendingChildGeneration != nil else { return false }
        activeChildGeneration = nil
        childHasResponded = false
        activeConfiguration = nil
        childRunning = false
        responseBufferGeneration = nil
        responseBuffer.removeAll(keepingCapacity: false)
        return true
    }

    @discardableResult
    func cancelReservedChildStart(transition: UUID, generation: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, pendingChildGeneration == generation else { return false }
        pendingChildGeneration = nil
        pendingConfiguration = nil
        shutdownState = activeChildGeneration == nil ? .stopped : .running
        condition.broadcast()
        return true
    }

    @discardableResult
    func reconcilePendingChild(generation: UUID, recovery token: RecoveryToken) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard pendingChildGeneration == generation, activeChildGeneration == nil,
              recoveryOwner == token, token.generation == generation else { return false }
        recoveryOwner = nil
        pendingChildGeneration = nil
        pendingConfiguration = nil
        childRunning = false
        activeConfiguration = nil
        admissionOpen = false
        unresolved = false
        terminalChildExited = false
        if activeTransition == nil { stopRequested = false }
        shutdownState = .stopped
        condition.broadcast()
        return true
    }

    func currentChildGeneration() -> UUID? {
        condition.lock(); defer { condition.unlock() }
        return activeChildGeneration
    }

    func hasReceivedReply(from generation: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        return activeChildGeneration == generation && childHasResponded
    }

    func recordReply(from generation: UUID) {
        condition.lock(); defer { condition.unlock() }
        guard activeChildGeneration == generation else { return }
        childHasResponded = true
    }

    func canResumeChild(transition: UUID, configuration: BridgeLaunchConfiguration) -> Bool {
        condition.lock(); defer { condition.unlock() }
        return activeTransition == transition && activeConfiguration == configuration &&
            activeChildGeneration != nil && pendingChildGeneration == nil && activeExchange == nil &&
            childRunning && !unresolved && !stopRequested && recoveryOwner == nil
    }

    @discardableResult
    func recordUninstalledChild(transition: UUID, generation: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, pendingChildGeneration == generation, activeChildGeneration == nil else { return false }
        admissionOpen = false
        childRunning = true
        unresolved = true
        shutdownState = .unresolved
        condition.broadcast()
        return true
    }

    func currentUninstalledChildGeneration() -> UUID? {
        condition.lock(); defer { condition.unlock() }
        return pendingChildGeneration
    }

    @discardableResult
    func reconcileUninstalledChild(generation: UUID, transition: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, pendingChildGeneration == generation,
              activeChildGeneration == nil, recoveryOwner == nil else { return false }
        pendingChildGeneration = nil
        pendingConfiguration = nil
        childRunning = false
        activeConfiguration = nil
        admissionOpen = false
        unresolved = false
        terminalChildExited = false
        if activeTransition == nil { stopRequested = false }
        shutdownState = .stopped
        condition.broadcast()
        return true
    }

    func nextRequestID(generation: UUID) -> String {
        let generationPart = generation.uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        let randomPart = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased().prefix(26)
        return "vip-\(generationPart)-\(randomPart)"
    }

    func clearChild(generation: UUID?) {
        condition.lock(); defer { condition.unlock() }
        guard let generation, activeChildGeneration == generation else { return }
        activeChildGeneration = nil
        childHasResponded = false
        activeConfiguration = nil
        responseBufferGeneration = nil
        responseBuffer.removeAll(keepingCapacity: false)
    }

    func takeResponseLine(generation: UUID) throws -> Data? {
        condition.lock(); defer { condition.unlock() }
        guard responseBufferGeneration == generation else { throw BridgeError.staleOperation }
        try validateBufferedResponseLines()
        guard let newline = responseBuffer.firstIndex(of: 0x0a) else { return nil }
        let line = responseBuffer[..<newline]
        responseBuffer.removeSubrange(...newline)
        guard !line.isEmpty, responseBuffer.isEmpty else { throw BridgeError.invalidEnvelope }
        return Data(line)
    }

    func appendResponseChunk(_ chunk: Data, generation: UUID) throws {
        condition.lock(); defer { condition.unlock() }
        guard responseBufferGeneration == generation else { throw BridgeError.staleOperation }
        guard chunk.count <= maximumBridgeLineBytes,
              responseBuffer.count <= maximumBridgeLineBytes - chunk.count else {
            throw BridgeError.responseTooLarge
        }
        responseBuffer.append(chunk)
        try validateBufferedResponseLines()
    }

    private func validateBufferedResponseLines() throws {
        guard responseBuffer.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
        var cursor = responseBuffer.startIndex
        while cursor < responseBuffer.endIndex,
              let newline = responseBuffer[cursor...].firstIndex(of: 0x0a) {
            guard responseBuffer.distance(from: cursor, to: newline) + 1 <= maximumBridgeLineBytes else {
                throw BridgeError.responseTooLarge
            }
            cursor = responseBuffer.index(after: newline)
        }
        guard responseBuffer.distance(from: cursor, to: responseBuffer.endIndex) < maximumBridgeLineBytes else {
            throw BridgeError.responseTooLarge
        }
    }

    var canBeginExchange: Bool {
        condition.lock()
        defer { condition.unlock() }
        return admissionOpen && childRunning && activeTransition == nil && activeExchange == nil && !unresolved && !stopRequested && recoveryOwner == nil
    }

    var shutdownDisposition: BridgeShutdownDisposition {
        condition.lock()
        defer { condition.unlock() }
        return shutdownState
    }

    var blockedDisposition: BridgeShutdownDisposition? {
        condition.lock()
        defer { condition.unlock() }
        return unresolved ? shutdownState : nil
    }

    var hasActiveExchange: Bool {
        condition.lock(); defer { condition.unlock() }
        return activeExchange != nil
    }

    var transitionInProgress: Bool {
        condition.lock(); defer { condition.unlock() }
        return activeTransition != nil
    }

    func beginTransition(seconds: TimeInterval) -> UUID? {
        condition.lock()
        defer { condition.unlock() }
        guard !stopRequested, recoveryOwner == nil else { return nil }
        let admissionWasOpen = admissionOpen
        admissionOpen = false
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil || recoveryOwner != nil) && !unresolved {
            guard condition.wait(until: deadline) else {
                if admissionWasOpen, activeTransition == nil,
                   !unresolved, !stopRequested, recoveryOwner == nil, childRunning {
                    admissionOpen = true
                }
                return nil
            }
        }
        guard !unresolved, !stopRequested, recoveryOwner == nil else { return nil }
        let token = UUID()
        activeTransition = token
        presentationGeneration &+= 1
        return token
    }

    func beginStop(seconds: TimeInterval) -> UUID? {
        condition.lock()
        defer { condition.unlock() }
        stopRequested = true
        admissionOpen = false
        if activeTransition == nil { presentationGeneration &+= 1 }
        condition.broadcast()
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil || recoveryOwner != nil) && !unresolved {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard !unresolved, activeTransition == nil, recoveryOwner == nil else { return nil }
        let token = UUID()
        activeTransition = token
        activeStopTransition = token
        return token
    }

    func beginRecovery(generation: UUID) -> RecoveryToken? {
        condition.lock(); defer { condition.unlock() }
        guard recoveryOwner == nil,
              (activeChildGeneration == generation && pendingChildGeneration == nil &&
                (activeTransition == nil || activeStopTransition != activeTransition)) ||
                (pendingChildGeneration == generation && activeChildGeneration == nil && activeTransition == nil) else { return nil }
        let token = RecoveryToken(id: UUID(), generation: generation, admissionWasOpen: admissionOpen)
        recoveryOwner = token
        admissionOpen = false
        condition.broadcast()
        return token
    }

    @discardableResult
    func finishRecovery(_ token: RecoveryToken) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard recoveryOwner == token else { return false }
        guard activeChildGeneration == token.generation || activeChildGeneration == nil else {
            recoveryOwner = nil
            condition.broadcast()
            return false
        }
        recoveryOwner = nil
        if activeChildGeneration == token.generation {
            admissionOpen = token.admissionWasOpen && childRunning && !unresolved && !stopRequested
        }
        condition.broadcast()
        return true
    }

    @discardableResult
    func finishTransition(
        _ token: UUID,
        configuration: BridgeLaunchConfiguration?,
        childRunning: Bool,
        success: Bool
    ) -> Bool {
        condition.lock()
        defer { condition.unlock() }
        guard activeTransition == token else { return false }
        activeTransition = nil
        let wasStop = activeStopTransition == token
        if wasStop { activeStopTransition = nil }
        if success && !unresolved {
            activeConfiguration = configuration
            self.childRunning = childRunning
            if childRunning {
                admissionOpen = true
                shutdownState = .running
            } else if activeChildGeneration == nil && pendingChildGeneration == nil {
                admissionOpen = false
                shutdownState = .stopped
                stopRequested = false
            } else {
                admissionOpen = false
                unresolved = true
                shutdownState = .unresolved
            }
        } else {
            admissionOpen = false
            self.childRunning = childRunning
            if !childRunning { activeConfiguration = nil }
            if !unresolved { shutdownState = .unresolved }
        }
        if terminalChildExited && activeExchange == nil,
           activeChildGeneration == nil, pendingChildGeneration == nil {
            unresolved = false
            terminalChildExited = false
            admissionOpen = false
            self.childRunning = false
            activeConfiguration = nil
            shutdownState = .stopped
            stopRequested = false
        }
        condition.broadcast()
        return success && !unresolved
    }

    func beginTransitionExchange(_ transition: UUID, configuration: BridgeLaunchConfiguration) -> ExchangeToken? {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, !unresolved, !stopRequested, recoveryOwner == nil, childRunning,
              activeConfiguration == configuration, activeExchange == nil else { return nil }
        let token = ExchangeToken(id: UUID(), presentationGeneration: presentationGeneration)
        activeExchange = token
        return token
    }

    func bindTransition(_ transition: UUID, configuration: BridgeLaunchConfiguration, childRunning: Bool) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, !unresolved, !stopRequested, recoveryOwner == nil else { return false }
        activeConfiguration = configuration
        self.childRunning = childRunning
        return true
    }

    func beginExchange(seconds: TimeInterval = 5, expectedConfiguration: BridgeLaunchConfiguration? = nil) -> ExchangeToken? {
        condition.lock()
        defer { condition.unlock() }
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil || recoveryOwner != nil) && !unresolved && !stopRequested {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard admissionOpen, childRunning, activeTransition == nil, activeExchange == nil, !unresolved, !stopRequested, recoveryOwner == nil,
              activeConfiguration != nil,
              expectedConfiguration == nil || expectedConfiguration == activeConfiguration else { return nil }
        let token = ExchangeToken(id: UUID(), presentationGeneration: presentationGeneration)
        activeExchange = token
        return token
    }

    @discardableResult
    func finishExchange(_ token: ExchangeToken?, terminal: Bool = false) -> Bool {
        guard let token else { return false }
        condition.lock()
        defer { condition.unlock() }
        guard activeExchange?.id == token.id else { return false }
        if terminal {
            unresolved = true
            admissionOpen = false
            shutdownState = .unresolved
        }
        activeExchange = nil
        if terminalChildExited && activeTransition == nil {
            unresolved = false
            terminalChildExited = false
            admissionOpen = false
            childRunning = false
            activeConfiguration = nil
            shutdownState = .stopped
            stopRequested = false
        }
        condition.broadcast()
        // A pending stop wakes on terminalization and owns recovery for a
        // standalone exchange. Do not race it with caller-side quarantine.
        if terminal { return !stopRequested || activeTransition != nil }
        return !unresolved && token.presentationGeneration == presentationGeneration
    }

    func invalidatePresentation() {
        condition.lock()
        presentationGeneration &+= 1
        condition.unlock()
    }

    func markTransitionUnresolved(_ disposition: BridgeShutdownDisposition = .unresolved) {
        condition.lock()
        admissionOpen = false
        unresolved = true
        shutdownState = disposition
        condition.broadcast()
        condition.unlock()
    }

    @discardableResult
    func reconcileChildExit(generation: UUID, recovery token: RecoveryToken) -> Bool {
        condition.lock()
        guard activeChildGeneration == generation, recoveryOwner == token,
              token.generation == generation else { condition.unlock(); return false }
        reconcileChildExitLocked(generation: generation)
        condition.unlock()
        return true
    }

    @discardableResult
    func reconcileChildExit(generation: UUID, transition: UUID) -> Bool {
        condition.lock()
        guard activeTransition == transition, activeChildGeneration == generation,
              recoveryOwner == nil else { condition.unlock(); return false }
        reconcileChildExitLocked(generation: generation)
        condition.unlock()
        return true
    }

    private func reconcileChildExitLocked(generation: UUID) {
        presentationGeneration &+= 1
        admissionOpen = false
        childRunning = false
        activeConfiguration = nil
        activeChildGeneration = nil
        childHasResponded = false
        responseBufferGeneration = nil
        responseBuffer.removeAll(keepingCapacity: false)
        let outstandingOperation = activeExchange != nil || activeTransition != nil
        terminalChildExited = outstandingOperation
        unresolved = outstandingOperation
        shutdownState = unresolved ? .unresolved : .stopped
        if !outstandingOperation { stopRequested = false }
        recoveryOwner = nil
        condition.broadcast()
    }
}

typealias BridgeOperationOwnership = BridgeLifecycleCoordinator
