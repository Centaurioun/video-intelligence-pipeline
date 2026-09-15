import Foundation

#if canImport(Darwin)
import Darwin
#endif

/// The only lifecycle evidence the Stage-B parent may claim for a child.
public enum ChildTerminationReason: String, Codable, Sendable {
    case completed
    case interrupt
    case terminate
    case gracefulTimeout
    case launchFailure
}

public struct ChildLifecycleRecord: Codable, Equatable, Sendable {
    public let childPID: Int32?
    public let exitStatus: Int32?
    public let terminationReason: ChildTerminationReason
    public let graceful: Bool
    public let forced: Bool
    public let cleanupDurationMilliseconds: Int64
    public let postCleanupAlive: Bool
    /// Post-cleanup liveness result over the worker's OBSERVED pre-cleanup PID
    /// set.  `nil` means the census was never observed -- it is never `[]`, which
    /// would assert a successful empty census.
    public let orphanedChildPIDs: [Int32]?
    /// The census method retained from the worker's ingest, or `nil` when the
    /// observation was unavailable.
    public let censusMethod: String?
    /// The dedicated probe child, retained for C4 lineage.  Distinct from
    /// `childPID`, which is the runner's direct child (the Python worker).
    public let probeChildPID: Int32?
    public let workerCensusDigest: String?

    /// The runner's direct child -- the Python worker -- never the probe child.
    public var directChildPID: Int32? { childPID }

    public init(childPID: Int32?, exitStatus: Int32?, terminationReason: ChildTerminationReason,
                graceful: Bool, forced: Bool, cleanupDurationMilliseconds: Int64,
                postCleanupAlive: Bool, orphanedChildPIDs: [Int32]? = nil,
                censusMethod: String? = nil, probeChildPID: Int32? = nil,
                workerCensusDigest: String? = nil) {
        self.childPID = childPID
        self.exitStatus = exitStatus
        self.terminationReason = terminationReason
        self.graceful = graceful
        self.forced = forced
        self.cleanupDurationMilliseconds = cleanupDurationMilliseconds
        self.postCleanupAlive = postCleanupAlive
        self.orphanedChildPIDs = orphanedChildPIDs
        self.censusMethod = censusMethod
        self.probeChildPID = probeChildPID
        self.workerCensusDigest = workerCensusDigest
    }
}

/// The worker's retained final pre-cleanup descendant observation, ingested by
/// the runner.  The Python worker is the SOLE pre-cleanup census producer; the
/// signed runner never independently reconstructs this observation.
public struct WorkerCensusIngest: Codable, Equatable, Sendable {
    public let observationState: String        // OBSERVED | NOT_OBSERVED
    public let censusMethod: String
    public let workerPID: Int32
    public let descendantPIDs: [Int32]?
    public let errorPrimitive: String?
    public let observationDigest: String?
}

/// The single census-method string; identical to the Python worker's
/// `CENSUS_METHOD` and to `V3_LIFECYCLE_FIELDS`'s required value.
public let stageBWorkerCensusMethod = "WORKER_FINAL_DESCENDANT_CENSUS_PLUS_POST_CLEANUP_LIVENESS"

/// Post-cleanup liveness ONLY.  Never synthesises an empty list from
/// unavailable evidence: an unavailable census stays `NOT_OBSERVED`.
public func postCleanupOrphans(ingest: WorkerCensusIngest,
                               liveness: (Int32) -> Bool) -> (pids: [Int32]?, method: String?) {
    guard ingest.observationState == "OBSERVED", let observed = ingest.descendantPIDs else {
        return (nil, nil)                      // stays NOT_OBSERVED; never []
    }
    return (observed.filter(liveness), stageBWorkerCensusMethod)
}


public enum ChildLifecycleError: Error, Equatable, CustomStringConvertible {
    case alreadyRunning
    case noOwnedChild
    case launch(String)
    case childSurvivedForcedTermination(pid: Int32)

    public var description: String {
        switch self {
        case .alreadyRunning: return "a child is already owned"
        case .noOwnedChild: return "no child is owned"
        case .launch(let message): return "child launch failed: \(message)"
        case .childSurvivedForcedTermination(let pid): return "child \(pid) survived forced termination"
        }
    }
}

/// Owns at most one child and provides bounded, parent-directed cleanup.
///
/// This intentionally reports explicit parent lifecycle control. It does not
/// claim kernel parent-death semantics (for example, Linux PDEATHSIG).
public final class ChildLifecycleController: @unchecked Sendable {
    public let gracefulTimeout: TimeInterval
    public let pollInterval: TimeInterval

    private var child: Process?
    private let lock = NSLock()
    private var signalSources: [DispatchSourceSignal] = []

    public init(gracefulTimeout: TimeInterval = 1.0, pollInterval: TimeInterval = 0.01) {
        precondition(gracefulTimeout >= 0)
        precondition(pollInterval > 0)
        self.gracefulTimeout = gracefulTimeout
        self.pollInterval = pollInterval
    }

    public var childPID: Int32? {
        lock.lock(); defer { lock.unlock() }
        guard let child, child.isRunning else { return child?.processIdentifier }
        return child.processIdentifier
    }

    /// Route SIGINT/SIGTERM to the same bounded cleanup path used by the
    /// runner. Signal sources are retained by this controller until removed.
    /// The handler does not claim parent-death or kernel orphan prevention.
    public func installSignalHandlers(queue: DispatchQueue = .main) {
        removeSignalHandlers()
        #if canImport(Darwin)
        for (signal, reason) in [(SIGINT, ChildTerminationReason.interrupt),
                                 (SIGTERM, ChildTerminationReason.terminate)] {
            Darwin.signal(signal, SIG_IGN)
            let source = DispatchSource.makeSignalSource(signal: signal, queue: queue)
            source.setEventHandler { [weak self] in
                guard let self else { return }
                _ = try? self.terminate(reason: reason)
            }
            source.resume()
            signalSources.append(source)
        }
        #endif
    }

    public func removeSignalHandlers() {
        for source in signalSources {
            source.setEventHandler {}
            source.cancel()
        }
        signalSources.removeAll()
    }

    public func launch(executableURL: URL, arguments: [String] = [], environment: [String: String]? = nil,
                       currentDirectoryURL: URL? = nil, standardOutput: Any? = nil,
                       standardError: Any? = nil) throws -> Int32 {
        lock.lock(); defer { lock.unlock() }
        if let child, child.isRunning { throw ChildLifecycleError.alreadyRunning }

        let process = Process()
        process.executableURL = executableURL
        process.arguments = arguments
        // Callers pass a fully sanitized environment. We never merge arbitrary
        // inherited values here, which keeps credentials/proxies out of child scope.
        process.environment = environment
        process.currentDirectoryURL = currentDirectoryURL
        process.standardOutput = standardOutput
        process.standardError = standardError
        do {
            try process.run()
        } catch {
            throw ChildLifecycleError.launch(String(describing: error))
        }
        child = process
        return process.processIdentifier
    }

    /// Wait for the owned child to complete normally and retain explicit
    /// parent-directed lifecycle evidence. No active cleanup was performed.
    public func waitForCompletion() throws -> ChildLifecycleRecord {
        let process: Process
        lock.lock()
        guard let owned = child else { lock.unlock(); throw ChildLifecycleError.noOwnedChild }
        process = owned
        lock.unlock()
        process.waitUntilExit()
        let record = ChildLifecycleRecord(childPID: process.processIdentifier,
                                          exitStatus: process.terminationStatus,
                                          terminationReason: .completed,
                                          graceful: true,
                                          forced: false,
                                          cleanupDurationMilliseconds: 0,
                                          postCleanupAlive: process.isRunning)
        clearIfOwned(process)
        return record
    }

    /// Stop the owned child, using a graceful signal first and SIGKILL only
    /// after the configured bounded grace period.
    @discardableResult
    public func terminate(reason: ChildTerminationReason = .terminate) throws -> ChildLifecycleRecord {
        let process: Process
        lock.lock()
        guard let owned = child else { lock.unlock(); throw ChildLifecycleError.noOwnedChild }
        process = owned
        lock.unlock()

        let started = Date()
        if !process.isRunning {
            process.waitUntilExit()
            let record = makeRecord(process, reason: .completed, graceful: true, forced: false, started: started)
            clearIfOwned(process)
            return record
        }

        switch reason {
        case .interrupt: process.interrupt()
        case .terminate, .gracefulTimeout, .completed, .launchFailure: process.terminate()
        }
        if waitUntilStopped(process, timeout: gracefulTimeout) {
            let record = makeRecord(process, reason: reason == .completed ? .terminate : reason,
                                    graceful: true, forced: false, started: started)
            clearIfOwned(process)
            return record
        }

        // Process.terminate() is SIGTERM on Darwin. Force only this owned PID.
        #if canImport(Darwin)
        _ = kill(process.processIdentifier, SIGKILL)
        #else
        process.terminate()
        #endif
        _ = waitUntilStopped(process, timeout: gracefulTimeout)
        process.waitUntilExit()
        let alive = process.isRunning
        let record = makeRecord(process, reason: .gracefulTimeout, graceful: false, forced: true, started: started)
        clearIfOwned(process)
        if alive { throw ChildLifecycleError.childSurvivedForcedTermination(pid: process.processIdentifier) }
        return record
    }

    private func waitUntilStopped(_ process: Process, timeout: TimeInterval) -> Bool {
        let deadline = Date().addingTimeInterval(timeout)
        while process.isRunning && Date() < deadline {
            Thread.sleep(forTimeInterval: pollInterval)
        }
        return !process.isRunning
    }

    private func makeRecord(_ process: Process, reason: ChildTerminationReason, graceful: Bool,
                            forced: Bool, started: Date) -> ChildLifecycleRecord {
        ChildLifecycleRecord(childPID: process.processIdentifier, exitStatus: process.terminationStatus,
                             terminationReason: reason, graceful: graceful, forced: forced,
                             cleanupDurationMilliseconds: Int64(Date().timeIntervalSince(started) * 1000),
                             postCleanupAlive: process.isRunning)
    }

    private func clearIfOwned(_ process: Process) {
        lock.lock(); defer { lock.unlock() }
        if child === process { child = nil }
    }
}
