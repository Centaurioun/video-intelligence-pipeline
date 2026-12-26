import Darwin
import Foundation
import Testing
@testable import SourceAuthorityCore

@Suite(.serialized)
struct AuthorityKeyStoreEnrollmentTests {
    private static let sampleKeyReference = "vip.source-authority.owner.00000000-0000-4000-8000-000000000001"
    private static let samplePublicKey = Data([0x04]) + Data(repeating: 0x11, count: 64)
    private static let sampleFingerprint = String(repeating: "a", count: 64)

    @Test func enrollConfirmsBeforeCreatingKeyAndRestoresHandlersOnSuccess() throws {
        var events: [String] = []
        var installedSignals: [Int32] = []
        var installedFlags: [Int32] = []
        var restoredEntries: [(Int32, Int32)] = []
        var capturedPrompt = ""
        var capturedExpected = ""
        var deletedKeys: [String] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { signalNumber, action, previous in
                events.append("install:\(signalNumber)")
                installedSignals.append(signalNumber)
                installedFlags.append(action.pointee.sa_flags)
                #expect(action.pointee.__sigaction_u.__sa_handler != nil)
                previous.pointee.sa_flags = signalNumber * 10
                return 0
            },
            restoreHandler: { signalNumber, action in
                events.append("restore:\(signalNumber)")
                restoredEntries.append((signalNumber, action.pointee.sa_flags))
                return 0
            },
            hasReceivedSignal: { false },
            resetSignal: { events.append("reset") }
        )

        let enrolled = try AuthorityKeyStore.enroll(
            dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                isSecureEnclaveHostCandidate: { true },
                requireTerminal: { events.append("requireTerminal") },
                makeKeyReference: { Self.sampleKeyReference },
                confirmOnTerminal: { prompt, expected in
                    events.append("confirm")
                    capturedPrompt = prompt
                    capturedExpected = expected
                },
                createPermanentKey: { keyRef in
                    events.append("create:\(keyRef)")
                    return "synthetic-key-handle"
                },
                extractPublicKey: { _ in
                    events.append("extract")
                    return Self.samplePublicKey
                },
                computeFingerprint: { _ in
                    events.append("fingerprint")
                    return Self.sampleFingerprint
                },
                deleteNewKey: { keyRef in
                    deletedKeys.append(keyRef)
                    return true
                },
                signalHooks: signalHooks
            )
        )

        #expect(enrolled == EnrolledPublicKey(
            keyReference: Self.sampleKeyReference,
            publicKey: Self.samplePublicKey,
            fingerprint: Self.sampleFingerprint
        ))
        #expect(capturedExpected == "ENROLL \(Self.sampleKeyReference)")
        #expect(capturedPrompt.contains("ENROLL \(Self.sampleKeyReference)"))
        #expect(installedSignals == [SIGTERM, SIGINT])
        #expect(installedFlags.allSatisfy { ($0 & SA_RESTART) == 0 })
        #expect(restoredEntries.map(\.0) == [SIGINT, SIGTERM])
        #expect(restoredEntries.map(\.1) == [SIGINT * 10, SIGTERM * 10])
        #expect(deletedKeys.isEmpty)
        let confirmIndex = try #require(events.firstIndex(of: "confirm"))
        let createIndex = try #require(events.firstIndex(of: "create:\(Self.sampleKeyReference)"))
        #expect(confirmIndex < createIndex)
    }

    @Test func cancellationDuringConfirmationCreatesNoKeyAndRestoresHandlers() {
        var createdKey = false
        var deletedKey = false
        var restoredSignals: [Int32] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in 0 },
            restoreHandler: { signalNumber, _ in
                restoredSignals.append(signalNumber)
                return 0
            },
            hasReceivedSignal: { false },
            resetSignal: {}
        )

        #expect(throws: AuthorityRefusal.cancelled) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in throw AuthorityRefusal.cancelled },
                    createPermanentKey: { _ in
                        createdKey = true
                        return "unexpected"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { _ in
                        deletedKey = true
                        return true
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(!createdKey)
        #expect(!deletedKey)
        #expect(restoredSignals == [SIGINT, SIGTERM])
    }

    @Test func signalArrivingAfterConfirmationPreventsKeyCreation() {
        var terminated = false
        var createdKey = false
        var deletedKey = false
        var restoredSignals: [Int32] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in 0 },
            restoreHandler: { signalNumber, _ in
                restoredSignals.append(signalNumber)
                return 0
            },
            hasReceivedSignal: { terminated },
            resetSignal: { terminated = false }
        )

        #expect(throws: AuthorityRefusal.cancelled) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in terminated = true },
                    createPermanentKey: { _ in
                        createdKey = true
                        return "unexpected"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { _ in
                        deletedKey = true
                        return true
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(!createdKey)
        #expect(!deletedKey)
        #expect(restoredSignals == [SIGINT, SIGTERM])
    }

    @Test func sigactionInstallFailureFailsClosedAndRestoresPartialInstallation() {
        var confirmed = false
        var createdKey = false
        var restoredEntries: [(Int32, Int32)] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { signalNumber, _, previous in
                if signalNumber == SIGTERM {
                    previous.pointee.sa_flags = 42
                    return 0
                }
                return -1
            },
            restoreHandler: { signalNumber, action in
                restoredEntries.append((signalNumber, action.pointee.sa_flags))
                return 0
            },
            hasReceivedSignal: { false },
            resetSignal: {}
        )

        #expect(throws: AuthorityRefusal.nativeCryptoFailure) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in confirmed = true },
                    createPermanentKey: { _ in
                        createdKey = true
                        return "unexpected"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { _ in true },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(!confirmed)
        #expect(!createdKey)
        #expect(restoredEntries.map(\.0) == [SIGTERM])
        #expect(restoredEntries.map(\.1) == [42])
    }

    @Test func firstSigactionInstallFailureFailsClosedWithoutSpuriousRestore() {
        var confirmed = false
        var createdKey = false
        var restoredSignals: [Int32] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in -1 },
            restoreHandler: { signalNumber, _ in
                restoredSignals.append(signalNumber)
                return 0
            },
            hasReceivedSignal: { false },
            resetSignal: {}
        )

        #expect(throws: AuthorityRefusal.nativeCryptoFailure) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in confirmed = true },
                    createPermanentKey: { _ in
                        createdKey = true
                        return "unexpected"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { _ in true },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(!confirmed)
        #expect(!createdKey)
        #expect(restoredSignals.isEmpty)
    }

    @Test func signalAfterKeyCreationRollsBackAndThrowsCancelled() {
        var terminated = false
        var extracted = false
        var deletedKeys: [String] = []
        var restoredSignals: [Int32] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in 0 },
            restoreHandler: { signalNumber, _ in
                restoredSignals.append(signalNumber)
                return 0
            },
            hasReceivedSignal: { terminated },
            resetSignal: { terminated = false }
        )

        #expect(throws: AuthorityRefusal.cancelled) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in },
                    createPermanentKey: { _ in
                        terminated = true
                        return "created-key"
                    },
                    extractPublicKey: { _ in
                        extracted = true
                        return Self.samplePublicKey
                    },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { keyRef in
                        deletedKeys.append(keyRef)
                        return true
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(!extracted)
        #expect(deletedKeys == [Self.sampleKeyReference])
        #expect(restoredSignals == [SIGINT, SIGTERM])
    }

    @Test func signalAfterFingerprintRollsBackAndThrowsCancelled() {
        var terminated = false
        var deletedKeys: [String] = []
        var restoredSignals: [Int32] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in 0 },
            restoreHandler: { signalNumber, _ in
                restoredSignals.append(signalNumber)
                return 0
            },
            hasReceivedSignal: { terminated },
            resetSignal: { terminated = false }
        )

        #expect(throws: AuthorityRefusal.cancelled) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in },
                    createPermanentKey: { _ in "created-key" },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in
                        terminated = true
                        return Self.sampleFingerprint
                    },
                    deleteNewKey: { keyRef in
                        deletedKeys.append(keyRef)
                        return true
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(deletedKeys == [Self.sampleKeyReference])
        #expect(restoredSignals == [SIGINT, SIGTERM])
    }

    @Test func deleteNewKeyFailureDuringRollbackThrowsKeychainFailure() {
        var terminated = false
        var deletedKeys: [String] = []

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { _, _, _ in 0 },
            restoreHandler: { _, _ in 0 },
            hasReceivedSignal: { terminated },
            resetSignal: { terminated = false }
        )

        #expect(throws: AuthorityRefusal.keychainFailure) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in },
                    createPermanentKey: { _ in
                        terminated = true
                        return "created-key"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { keyRef in
                        deletedKeys.append(keyRef)
                        return false
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(deletedKeys == [Self.sampleKeyReference])
    }

    @Test func liveSignalHandlerSetsAtomicFlagAndTriggersRollback() {
        var installedHandler: (@convention(c) (Int32) -> Void)?
        var deletedKeys: [String] = []
        let liveHooks = EnrollmentSignalGuard.Hooks.live

        let signalHooks = EnrollmentSignalGuard.Hooks(
            installHandler: { signalNumber, action, _ in
                if signalNumber == SIGTERM {
                    installedHandler = action.pointee.__sigaction_u.__sa_handler
                }
                return 0
            },
            restoreHandler: { _, _ in 0 },
            hasReceivedSignal: liveHooks.hasReceivedSignal,
            resetSignal: liveHooks.resetSignal
        )

        #expect(throws: AuthorityRefusal.cancelled) {
            try AuthorityKeyStore.enroll(
                dependencies: AuthorityKeyStore.EnrollmentDependencies<String>(
                    isSecureEnclaveHostCandidate: { true },
                    requireTerminal: {},
                    makeKeyReference: { Self.sampleKeyReference },
                    confirmOnTerminal: { _, _ in },
                    createPermanentKey: { _ in
                        installedHandler?(SIGTERM)
                        return "created-key"
                    },
                    extractPublicKey: { _ in Self.samplePublicKey },
                    computeFingerprint: { _ in Self.sampleFingerprint },
                    deleteNewKey: { keyRef in
                        deletedKeys.append(keyRef)
                        return true
                    },
                    signalHooks: signalHooks
                )
            )
        }

        #expect(deletedKeys == [Self.sampleKeyReference])
        #expect(!liveHooks.hasReceivedSignal())
    }
}
