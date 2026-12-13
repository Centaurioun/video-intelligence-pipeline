import Foundation

final class BridgeLifecycleCoordinator: @unchecked Sendable {
    struct ExchangeToken {
        fileprivate let id: UUID
        fileprivate let presentationGeneration: UInt64
    }

    private let condition = NSCondition()
    private var activeExchange: ExchangeToken?
    private var activeTransition: UUID?
    private var activeStopTransition: UUID?
    private var stopRequested = false
    private var recoveryOwner: UUID?
    private var presentationGeneration: UInt64 = 0
    private var admissionOpen = false
    private var childRunning = false
    private var unresolved = false
    private var terminalChildExited = false
    private var activeConfiguration: BridgeLaunchConfiguration?
    private var shutdownState: BridgeShutdownDisposition = .stopped
    private var activeChildGeneration: UUID?
    private var responseBufferGeneration: UUID?
    private var responseBuffer = Data()

    func installChild(generation: UUID, configuration: BridgeLaunchConfiguration) {
        condition.lock(); defer { condition.unlock() }
        if responseBufferGeneration != generation { responseBuffer.removeAll(keepingCapacity: true) }
        responseBufferGeneration = generation
        activeChildGeneration = generation
        activeConfiguration = configuration
    }

    func currentChildGeneration() -> UUID? {
        condition.lock(); defer { condition.unlock() }
        return activeChildGeneration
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
        return admissionOpen && childRunning && activeTransition == nil && activeExchange == nil && !unresolved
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
        guard !stopRequested else { return nil }
        if activeTransition == nil { presentationGeneration &+= 1 }
        admissionOpen = false
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil) && !unresolved {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard !unresolved, !stopRequested else { return nil }
        let token = UUID()
        activeTransition = token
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
        while (activeTransition != nil || activeExchange != nil) && !unresolved {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard !unresolved, activeTransition == nil else { return nil }
        let token = UUID()
        activeTransition = token
        activeStopTransition = token
        return token
    }

    func beginRecovery() -> UUID? {
        condition.lock(); defer { condition.unlock() }
        guard recoveryOwner == nil else { return nil }
        let token = UUID()
        recoveryOwner = token
        return token
    }

    @discardableResult
    func finishRecovery(_ token: UUID) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard recoveryOwner == token else { return false }
        recoveryOwner = nil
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
            admissionOpen = childRunning
            shutdownState = childRunning ? .running : .stopped
            if wasStop && !childRunning { stopRequested = false }
        } else {
            admissionOpen = false
            self.childRunning = childRunning
            if !childRunning { activeConfiguration = nil }
            if !unresolved { shutdownState = .unresolved }
        }
        if terminalChildExited && activeExchange == nil {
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
        guard activeTransition == transition, !unresolved, !stopRequested, childRunning,
              activeConfiguration == configuration, activeExchange == nil else { return nil }
        let token = ExchangeToken(id: UUID(), presentationGeneration: presentationGeneration)
        activeExchange = token
        return token
    }

    func bindTransition(_ transition: UUID, configuration: BridgeLaunchConfiguration, childRunning: Bool) -> Bool {
        condition.lock(); defer { condition.unlock() }
        guard activeTransition == transition, !unresolved, !stopRequested else { return false }
        activeConfiguration = configuration
        self.childRunning = childRunning
        return true
    }

    func beginExchange(seconds: TimeInterval = 5, expectedConfiguration: BridgeLaunchConfiguration? = nil) -> ExchangeToken? {
        condition.lock()
        defer { condition.unlock() }
        let deadline = Date(timeIntervalSinceNow: seconds)
        while (activeTransition != nil || activeExchange != nil) && !unresolved && !stopRequested {
            guard condition.wait(until: deadline) else { return nil }
        }
        guard admissionOpen, childRunning, activeTransition == nil, activeExchange == nil, !unresolved, !stopRequested,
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
        return terminal || (!unresolved && token.presentationGeneration == presentationGeneration)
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

    func reconcileChildExit() {
        condition.lock()
        presentationGeneration &+= 1
        admissionOpen = false
        childRunning = false
        activeConfiguration = nil
        let outstandingOperation = activeExchange != nil || activeTransition != nil
        terminalChildExited = outstandingOperation
        unresolved = outstandingOperation
        shutdownState = unresolved ? .unresolved : .stopped
        if !outstandingOperation { stopRequested = false }
        condition.broadcast()
        condition.unlock()
    }
}

typealias BridgeOperationOwnership = BridgeLifecycleCoordinator
