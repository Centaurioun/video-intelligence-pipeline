import Darwin

nonisolated(unsafe) private var receivedEnrollmentTerminationSignal: sig_atomic_t = 0

private let enrollmentSignalHandler: @convention(c) (Int32) -> Void = { signalNumber in
    receivedEnrollmentTerminationSignal = sig_atomic_t(signalNumber)
}

enum EnrollmentSignalGuard {
    static let guardedSignals: [Int32] = [SIGTERM, SIGINT]

    struct Hooks {
        let installHandler: (
            _ signalNumber: Int32,
            _ action: UnsafePointer<sigaction>,
            _ previous: UnsafeMutablePointer<sigaction>
        ) -> Int32
        let restoreHandler: (
            _ signalNumber: Int32,
            _ action: UnsafePointer<sigaction>
        ) -> Int32
        let hasReceivedSignal: () -> Bool
        let resetSignal: () -> Void

        static var live: Hooks {
            Hooks(
                installHandler: { signalNumber, action, previous in
                    Darwin.sigaction(signalNumber, action, previous)
                },
                restoreHandler: { signalNumber, action in
                    Darwin.sigaction(signalNumber, action, nil)
                },
                hasReceivedSignal: {
                    receivedEnrollmentTerminationSignal != 0
                },
                resetSignal: {
                    receivedEnrollmentTerminationSignal = 0
                }
            )
        }
    }

    static func withGuard<T>(
        hooks: Hooks = .live,
        body: (_ wasTerminated: () -> Bool) throws -> T
    ) throws -> T {
        hooks.resetSignal()
        var installed: [(signalNumber: Int32, previousAction: sigaction)] = []
        defer {
            for entry in installed.reversed() {
                var previous = entry.previousAction
                _ = hooks.restoreHandler(entry.signalNumber, &previous)
            }
            hooks.resetSignal()
        }

        var action = sigaction()
        _ = sigemptyset(&action.sa_mask)
        action.sa_flags = 0
        action.__sigaction_u.__sa_handler = enrollmentSignalHandler

        for signalNumber in guardedSignals {
            var previous = sigaction()
            guard hooks.installHandler(signalNumber, &action, &previous) == 0 else {
                throw AuthorityRefusal.nativeCryptoFailure
            }
            installed.append((signalNumber: signalNumber, previousAction: previous))
        }

        return try body(hooks.hasReceivedSignal)
    }
}
