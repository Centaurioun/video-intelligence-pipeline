#if DEBUG
import Darwin
import Dispatch
import Foundation
@testable import SourceAuthorityCore

nonisolated(unsafe) private var priorSentinelSignal: sig_atomic_t = 0

private enum ProbeFailure: Error {
    case liveHandlerNotInstalled
    case signalNotObserved
}

private struct SignalBaseline {
    let previousThreadMask: sigset_t
    let enrollmentMask: sigset_t
    let priorTerm: sigaction
    let priorInt: sigaction
}

private enum SignalInspection {
    static let priorSentinelHandler: @convention(c) (Int32) -> Void = { signalNumber in
        priorSentinelSignal = sig_atomic_t(signalNumber)
    }

    static func handlerIdentity(_ action: sigaction) -> UInt {
        if (action.sa_flags & SA_SIGINFO) != 0 {
            guard let sigactionHandler = action.__sigaction_u.__sa_sigaction else { return 0 }
            return unsafeBitCast(sigactionHandler, to: UInt.self)
        }
        guard let handler = action.__sigaction_u.__sa_handler else { return 0 }
        return unsafeBitCast(handler, to: UInt.self)
    }

    static func configureBaseline() -> SignalBaseline? {
        guard let masks = unblockTerminationSignals(),
              let priorTerm = installSentinel(signalNumber: SIGTERM, flags: SA_RESTART, maskedSignal: SIGUSR1),
              let priorInt = installSentinel(signalNumber: SIGINT, flags: 0, maskedSignal: SIGUSR2) else {
            return nil
        }
        return SignalBaseline(
            previousThreadMask: masks.previous,
            enrollmentMask: masks.active,
            priorTerm: priorTerm,
            priorInt: priorInt
        )
    }

    static func unblockTerminationSignals() -> (previous: sigset_t, active: sigset_t)? {
        var unblockSet = sigset_t()
        guard sigemptyset(&unblockSet) == 0,
              sigaddset(&unblockSet, SIGTERM) == 0,
              sigaddset(&unblockSet, SIGINT) == 0 else {
            return nil
        }
        var previous = sigset_t()
        guard pthread_sigmask(SIG_UNBLOCK, &unblockSet, &previous) == 0 else { return nil }
        var active = sigset_t()
        guard pthread_sigmask(SIG_SETMASK, nil, &active) == 0 else { return nil }
        return areUnblocked(&active) ? (previous: previous, active: active) : nil
    }

    static func areUnblocked(_ mask: inout sigset_t) -> Bool {
        sigismember(&mask, SIGTERM) == 0 && sigismember(&mask, SIGINT) == 0
    }

    static func signalMasksEqual(_ lhs: sigset_t, _ rhs: sigset_t) -> Bool {
        var left = lhs
        var right = rhs
        for signalNumber in Int32(1)..<NSIG {
            let inLeft = sigismember(&left, signalNumber)
            let inRight = sigismember(&right, signalNumber)
            guard inLeft >= 0, inRight >= 0, inLeft == inRight else {
                return false
            }
        }
        return true
    }

    static func installSentinel(
        signalNumber: Int32,
        flags: Int32,
        maskedSignal: Int32
    ) -> sigaction? {
        var action = sigaction()
        guard sigemptyset(&action.sa_mask) == 0,
              sigaddset(&action.sa_mask, maskedSignal) == 0 else {
            return nil
        }
        action.sa_flags = flags
        action.__sigaction_u.__sa_handler = priorSentinelHandler
        guard sigaction(signalNumber, &action, nil) == 0 else { return nil }
        var installed = sigaction()
        guard sigaction(signalNumber, nil, &installed) == 0 else { return nil }
        var installedMask = installed.sa_mask
        guard sigismember(&installedMask, maskedSignal) == 1 else { return nil }
        return installed
    }

    static func isLiveHandlerInstalled(signalNumber: Int32, prior: sigaction) -> Bool {
        var active = sigaction()
        guard sigaction(signalNumber, nil, &active) == 0 else { return false }
        let activeAddress = handlerIdentity(active)
        return (active.sa_flags & SA_RESTART) == 0
            && (active.sa_flags & SA_SIGINFO) == 0
            && activeAddress != 0
            && activeAddress != 1
            && activeAddress != handlerIdentity(prior)
            && !signalMasksEqual(active.sa_mask, prior.sa_mask)
    }

    static func matchesInstalledAction(signalNumber: Int32, expected: sigaction) -> Bool {
        var current = sigaction()
        guard sigaction(signalNumber, nil, &current) == 0 else { return false }
        return current.sa_flags == expected.sa_flags
            && handlerIdentity(current) == handlerIdentity(expected)
            && signalMasksEqual(current.sa_mask, expected.sa_mask)
    }

    static func currentMaskMatches(_ expected: sigset_t, requireUnblocked: Bool = false) -> Bool {
        var current = sigset_t()
        guard pthread_sigmask(SIG_SETMASK, nil, &current) == 0 else { return false }
        guard signalMasksEqual(current, expected) else { return false }
        return !requireUnblocked || areUnblocked(&current)
    }

    static func restoreAndVerifyThreadMask(_ expected: sigset_t) -> Bool {
        var toRestore = expected
        guard pthread_sigmask(SIG_SETMASK, &toRestore, nil) == 0 else { return false }
        return currentMaskMatches(expected)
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
            createPermanentKey: { [self] _ in try createKeyAndAwaitSignal(priorTerm: priorTerm) },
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

    private func createKeyAndAwaitSignal(priorTerm: sigaction) throws -> String {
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

    func receiptDictionary(refusal: String, baseline: SignalBaseline) -> [String: String] {
        let handlersRestored = SignalInspection.matchesInstalledAction(signalNumber: SIGTERM, expected: baseline.priorTerm)
            && SignalInspection.matchesInstalledAction(signalNumber: SIGINT, expected: baseline.priorInt)
        let enrollmentMaskPreserved = SignalInspection.currentMaskMatches(
            baseline.enrollmentMask,
            requireUnblocked: true
        )
        let previousThreadMaskRestored = SignalInspection.restoreAndVerifyThreadMask(baseline.previousThreadMask)
        return [
            "refusal": refusal,
            "confirmed": String(confirmed),
            "createdKey": String(createdKey),
            "signalObserved": String(signalObserved),
            "extractedPublicKey": String(extractedPublicKey),
            "computedFingerprint": String(computedFingerprint),
            "deletedKeys": deletedKeys.joined(separator: ","),
            "priorHandlersRestored": String(handlersRestored),
            "signalMaskRestored": String(enrollmentMaskPreserved),
            "previousThreadMaskRestored": String(previousThreadMaskRestored),
            "liveFlagResetAfterExit": String(!EnrollmentSignalGuard.Hooks.live.hasReceivedSignal()),
            "priorSentinelInvoked": String(priorSentinelSignal != 0),
        ]
    }
}

private func waitForLiveSignal(timeoutNanoseconds: UInt64) -> Bool {
    let deadline = DispatchTime.now().uptimeNanoseconds + timeoutNanoseconds
    while DispatchTime.now().uptimeNanoseconds < deadline {
        if EnrollmentSignalGuard.Hooks.live.hasReceivedSignal() { return true }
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
    guard let baseline = SignalInspection.configureBaseline() else {
        failProbe("failed to configure isolated child signal mask or sentinel handlers")
    }

    let state = ProbeState()
    let refusal: String
    do {
        _ = try AuthorityKeyStore.enroll(dependencies: state.makeDependencies(priorTerm: baseline.priorTerm))
        refusal = "UNEXPECTED_SUCCESS"
    } catch let error as AuthorityRefusal {
        refusal = error.rawValue
    } catch {
        refusal = "UNEXPECTED_ERROR:\(error)"
    }

    guard let encoded = try? JSONEncoder().encode(state.receiptDictionary(refusal: refusal, baseline: baseline)) else {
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
