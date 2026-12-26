#if DEBUG
import Darwin
import Dispatch
import Foundation
@testable import SourceAuthorityCore

nonisolated(unsafe) private var priorSentinelSignal: sig_atomic_t = 0

private let priorSentinelHandler: @convention(c) (Int32) -> Void = { signalNumber in
    priorSentinelSignal = sig_atomic_t(signalNumber)
}

private struct LiveSignalProbeReceipt: Codable {
    let refusal: String
    let confirmed: Bool
    let createdKey: Bool
    let signalObserved: Bool
    let extractedPublicKey: Bool
    let computedFingerprint: Bool
    let deletedKeys: [String]
    let priorHandlersRestored: Bool
    let signalMaskRestored: Bool
    let liveFlagResetAfterExit: Bool
    let priorSentinelInvoked: Bool
}

private enum ProbeFailure: Error {
    case liveHandlerNotInstalled
    case signalNotObserved
}

private enum SignalInspection {
    static func handlerAddress(_ action: sigaction) -> UInt {
        guard let handler = action.__sigaction_u.__sa_handler else { return 0 }
        return unsafeBitCast(handler, to: UInt.self)
    }

    static func unblockTerminationSignals() -> sigset_t? {
        var unblockSet = sigset_t()
        guard sigemptyset(&unblockSet) == 0,
              sigaddset(&unblockSet, SIGTERM) == 0,
              sigaddset(&unblockSet, SIGINT) == 0,
              pthread_sigmask(SIG_UNBLOCK, &unblockSet, nil) == 0 else {
            return nil
        }
        var baseline = sigset_t()
        guard pthread_sigmask(SIG_SETMASK, nil, &baseline) == 0,
              sigismember(&baseline, SIGTERM) == 0,
              sigismember(&baseline, SIGINT) == 0 else {
            return nil
        }
        return baseline
    }

    static func installSentinel(signalNumber: Int32, flags: Int32) -> sigaction? {
        var action = sigaction()
        _ = sigemptyset(&action.sa_mask)
        action.sa_flags = flags
        action.__sigaction_u.__sa_handler = priorSentinelHandler
        guard sigaction(signalNumber, &action, nil) == 0 else { return nil }
        var installed = sigaction()
        guard sigaction(signalNumber, nil, &installed) == 0 else { return nil }
        return installed
    }

    static func isLiveHandlerInstalled(signalNumber: Int32, prior: sigaction) -> Bool {
        var active = sigaction()
        guard sigaction(signalNumber, nil, &active) == 0 else { return false }
        guard (active.sa_flags & SA_RESTART) == 0 else { return false }
        let activeAddress = handlerAddress(active)
        return activeAddress != 0 && activeAddress != 1 && activeAddress != handlerAddress(prior)
    }

    static func matchesInstalledAction(signalNumber: Int32, expected: sigaction) -> Bool {
        var current = sigaction()
        guard sigaction(signalNumber, nil, &current) == 0 else { return false }
        return current.sa_flags == expected.sa_flags
            && handlerAddress(current) == handlerAddress(expected)
    }

    static func currentMaskMatches(_ expected: sigset_t) -> Bool {
        var current = sigset_t()
        guard pthread_sigmask(SIG_SETMASK, nil, &current) == 0 else { return false }
        return current == expected
            && sigismember(&current, SIGTERM) == 0
            && sigismember(&current, SIGINT) == 0
    }
}

private final class ProbeState {
    static let sampleKeyReference = "vip.source-authority.owner.00000000-0000-4000-8000-000000000002"

    var confirmed = false
    var createdKey = false
    var signalObserved = false
    var extractedPublicKey = false
    var computedFingerprint = false
    var deletedKeys: [String] = []

    func makeDependencies(priorTerm: sigaction) -> AuthorityKeyStore.EnrollmentDependencies<String> {
        AuthorityKeyStore.EnrollmentDependencies<String>(
            isSecureEnclaveHostCandidate: { true },
            requireTerminal: {},
            makeKeyReference: { Self.sampleKeyReference },
            confirmOnTerminal: { [self] _, _ in confirmed = true },
            createPermanentKey: { [self] _ in
                try handleSyntheticKeyCreation(priorTerm: priorTerm)
            },
            extractPublicKey: { [self] _ in
                extractedPublicKey = true
                return Data([0x04]) + Data(repeating: 0x11, count: 64)
            },
            computeFingerprint: { [self] _ in
                computedFingerprint = true
                return String(repeating: "a", count: 64)
            },
            deleteNewKey: { [self] keyRef in
                deletedKeys.append(keyRef)
                return true
            },
            signalHooks: .live
        )
    }

    private func handleSyntheticKeyCreation(priorTerm: sigaction) throws -> String {
        createdKey = true
        guard SignalInspection.isLiveHandlerInstalled(signalNumber: SIGTERM, prior: priorTerm) else {
            throw ProbeFailure.liveHandlerNotInstalled
        }
        FileHandle.standardOutput.write(Data("READY_AFTER_KEY_CREATE\n".utf8))
        guard waitForLiveSignal(timeoutNanoseconds: 2_000_000_000) else {
            throw ProbeFailure.signalNotObserved
        }
        signalObserved = true
        return "synthetic-created-key"
    }

    func makeReceipt(
        refusal: String,
        priorTerm: sigaction,
        priorInt: sigaction,
        baselineMask: sigset_t
    ) -> LiveSignalProbeReceipt {
        LiveSignalProbeReceipt(
            refusal: refusal,
            confirmed: confirmed,
            createdKey: createdKey,
            signalObserved: signalObserved,
            extractedPublicKey: extractedPublicKey,
            computedFingerprint: computedFingerprint,
            deletedKeys: deletedKeys,
            priorHandlersRestored: SignalInspection.matchesInstalledAction(signalNumber: SIGTERM, expected: priorTerm)
                && SignalInspection.matchesInstalledAction(signalNumber: SIGINT, expected: priorInt),
            signalMaskRestored: SignalInspection.currentMaskMatches(baselineMask),
            liveFlagResetAfterExit: !EnrollmentSignalGuard.Hooks.live.hasReceivedSignal(),
            priorSentinelInvoked: priorSentinelSignal != 0
        )
    }
}

private func waitForLiveSignal(timeoutNanoseconds: UInt64) -> Bool {
    let deadline = DispatchTime.now().uptimeNanoseconds + timeoutNanoseconds
    while DispatchTime.now().uptimeNanoseconds < deadline {
        if EnrollmentSignalGuard.Hooks.live.hasReceivedSignal() {
            return true
        }
        _ = usleep(5_000)
    }
    return EnrollmentSignalGuard.Hooks.live.hasReceivedSignal()
}

private func failProbe(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(2)
}

private func runProbe() {
    _ = alarm(5)
    guard let baselineMask = SignalInspection.unblockTerminationSignals(),
          let priorTerm = SignalInspection.installSentinel(signalNumber: SIGTERM, flags: SA_RESTART),
          let priorInt = SignalInspection.installSentinel(signalNumber: SIGINT, flags: 0) else {
        failProbe("failed to configure isolated child signal mask or sentinel handlers")
    }

    let state = ProbeState()
    let refusal: String
    do {
        _ = try AuthorityKeyStore.enroll(dependencies: state.makeDependencies(priorTerm: priorTerm))
        refusal = "UNEXPECTED_SUCCESS"
    } catch let error as AuthorityRefusal {
        refusal = error.rawValue
    } catch {
        refusal = "UNEXPECTED_ERROR:\(error)"
    }

    let receipt = state.makeReceipt(
        refusal: refusal,
        priorTerm: priorTerm,
        priorInt: priorInt,
        baselineMask: baselineMask
    )
    guard let encoded = try? JSONEncoder().encode(receipt) else {
        failProbe("failed to encode probe receipt")
    }
    FileHandle.standardOutput.write(encoded + Data("\n".utf8))
}

runProbe()
#else
import Darwin
import Foundation

FileHandle.standardError.write(
    Data("EnrollmentSignalProbe requires a debug build with testable imports.\n".utf8)
)
exit(2)
#endif
