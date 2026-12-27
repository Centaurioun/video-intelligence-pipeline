import Darwin
import Foundation
import Testing
@testable import SourceAuthorityCore

/// Synthetic injected-dependency tests for `AuthorityKeyStore.enroll(dependencies:)` and
/// `EnrollmentSignalGuard`. These tests verify ordering, rollback, refusal mapping, and
/// handler-restoration control flow without creating a Secure Enclave key or invoking real
/// OS signal delivery; real Darwin `sigaction` / `/dev/tty` `EINTR` behavior requires
/// separate macOS runtime verification.
private final class EnrollmentTestHarness {
    static let sampleKeyReference = "vip.source-authority.owner.00000000-0000-4000-8000-000000000001"
    static let samplePublicKey = Data([0x04]) + Data(repeating: 0x11, count: 64)
    static let sampleFingerprint = String(repeating: "a", count: 64)

    var events: [String] = []
    var installedSignals: [Int32] = []
    var installedFlags: [Int32] = []
    var installedHandlersNonNil = true
    var restoredEntries: [(Int32, Int32)] = []
    var deletedKeys: [String] = []
    var capturedPrompt = ""
    var capturedExpected = ""
    var terminated = false
    var confirmed = false
    var createdKey = false
    var extractedKey = false
    var capturedTermHandler: (@convention(c) (Int32) -> Void)?

    var failInstallOnSignal: Int32?
    var deleteSucceeds = true
    var useLiveFlagHooks = false
    var onConfirm: ((EnrollmentTestHarness) throws -> Void)?
    var onCreateKey: ((EnrollmentTestHarness) throws -> String)?
    var onExtractPublicKey: ((EnrollmentTestHarness) throws -> Data)?
    var onComputeFingerprint: ((EnrollmentTestHarness) throws -> String)?

    init(_ configure: (EnrollmentTestHarness) -> Void = { _ in }) {
        configure(self)
    }

    var restoredSignals: [Int32] { restoredEntries.map(\.0) }
    var restoredFlags: [Int32] { restoredEntries.map(\.1) }

    func enroll() throws -> EnrolledPublicKey {
        try AuthorityKeyStore.enroll(dependencies: makeDependencies())
    }

    func expectRefusal(
        _ expected: AuthorityRefusal,
        deleted: [String] = [],
        restored: [Int32] = [SIGINT, SIGTERM]
    ) {
        #expect(throws: expected) { try enroll() }
        #expect(deletedKeys == deleted)
        #expect(restoredSignals == restored)
    }

    private func makeSignalHooks() -> EnrollmentSignalGuard.Hooks {
        let liveHooks = EnrollmentSignalGuard.Hooks.live
        return EnrollmentSignalGuard.Hooks(
            installHandler: { [self] signalNumber, action, previous in
                recordInstall(signalNumber: signalNumber, action: action, previous: previous)
            },
            restoreHandler: { [self] signalNumber, action in
                events.append("restore:\(signalNumber)")
                restoredEntries.append((signalNumber, action.pointee.sa_flags))
                return 0
            },
            hasReceivedSignal: useLiveFlagHooks ? liveHooks.hasReceivedSignal : { [self] in terminated },
            resetSignal: useLiveFlagHooks ? liveHooks.resetSignal : { [self] in
                events.append("reset")
                terminated = false
            }
        )
    }

    private func recordInstall(
        signalNumber: Int32,
        action: UnsafePointer<sigaction>,
        previous: UnsafeMutablePointer<sigaction>
    ) -> Int32 {
        events.append("install:\(signalNumber)")
        if failInstallOnSignal == signalNumber {
            return -1
        }
        installedSignals.append(signalNumber)
        installedFlags.append(action.pointee.sa_flags)
        let handler = action.pointee.__sigaction_u.__sa_handler
        installedHandlersNonNil = installedHandlersNonNil && (handler != nil)
        if signalNumber == SIGTERM {
            capturedTermHandler = handler
        }
        previous.pointee.sa_flags = signalNumber * 10
        return 0
    }

    private func makeDependencies() -> AuthorityKeyStore.EnrollmentDependencies<String> {
        AuthorityKeyStore.EnrollmentDependencies<String>(
            isSecureEnclaveHostCandidate: { true },
            requireTerminal: { [self] in events.append("requireTerminal") },
            makeKeyReference: { Self.sampleKeyReference },
            confirmOnTerminal: { [self] prompt, expected in
                events.append("confirm")
                confirmed = true
                capturedPrompt = prompt
                capturedExpected = expected
                if let onConfirm {
                    try onConfirm(self)
                }
            },
            createPermanentKey: { [self] keyRef in
                events.append("create:\(keyRef)")
                createdKey = true
                return try onCreateKey?(self) ?? "synthetic-key-handle"
            },
            extractPublicKey: { [self] _ in
                events.append("extract")
                extractedKey = true
                return try onExtractPublicKey?(self) ?? Self.samplePublicKey
            },
            computeFingerprint: { [self] _ in
                events.append("fingerprint")
                return try onComputeFingerprint?(self) ?? Self.sampleFingerprint
            },
            deleteNewKey: { [self] keyRef in
                deletedKeys.append(keyRef)
                return deleteSucceeds
            },
            signalHooks: makeSignalHooks()
        )
    }
}

@Suite(.serialized)
struct AuthorityKeyStoreEnrollmentTests {
    private static func signalDuringCreate(_ harness: EnrollmentTestHarness) -> String {
        harness.terminated = true
        return "created-key"
    }

    @Test func enrollConfirmsBeforeCreatingKeyAndRestoresHandlersOnSuccess() throws {
        let harness = EnrollmentTestHarness()
        let enrolled = try harness.enroll()

        #expect(enrolled == EnrolledPublicKey(
            keyReference: EnrollmentTestHarness.sampleKeyReference,
            publicKey: EnrollmentTestHarness.samplePublicKey,
            fingerprint: EnrollmentTestHarness.sampleFingerprint
        ))
        #expect(harness.capturedExpected == "ENROLL \(EnrollmentTestHarness.sampleKeyReference)")
        #expect(harness.capturedPrompt.contains("ENROLL \(EnrollmentTestHarness.sampleKeyReference)"))
        #expect(harness.installedSignals == [SIGTERM, SIGINT])
        #expect(harness.installedHandlersNonNil)
        #expect(harness.installedFlags.allSatisfy { ($0 & SA_RESTART) == 0 })
        #expect(harness.restoredSignals == [SIGINT, SIGTERM])
        #expect(harness.restoredFlags == [SIGINT * 10, SIGTERM * 10])
        #expect(harness.deletedKeys.isEmpty)
        let confirmIndex = try #require(harness.events.firstIndex(of: "confirm"))
        let createIndex = try #require(harness.events.firstIndex(of: "create:\(EnrollmentTestHarness.sampleKeyReference)"))
        #expect(confirmIndex < createIndex)
    }

    @Test func preCreationCancellationAndSignalCreateNoKey() {
        let cancelHarness = EnrollmentTestHarness {
            $0.onConfirm = { _ in throw AuthorityRefusal.cancelled }
        }
        cancelHarness.expectRefusal(.cancelled)
        #expect(!cancelHarness.createdKey)

        let signalHarness = EnrollmentTestHarness {
            $0.onConfirm = { $0.terminated = true }
        }
        signalHarness.expectRefusal(.cancelled)
        #expect(!signalHarness.createdKey)
    }

    @Test func signalDuringKeyCreationHandlesFailureAndSuccessRollback() {
        EnrollmentTestHarness {
            $0.onCreateKey = {
                $0.terminated = true
                throw AuthorityRefusal.secureEnclaveUnavailable
            }
        }.expectRefusal(.cancelled)

        let createdThenSignalled = EnrollmentTestHarness {
            $0.onCreateKey = Self.signalDuringCreate
        }
        createdThenSignalled.expectRefusal(.cancelled, deleted: [EnrollmentTestHarness.sampleKeyReference])
        #expect(!createdThenSignalled.extractedKey)
    }

    @Test func signalAndErrorsAfterCreationRollBackKey() {
        let deleted = [EnrollmentTestHarness.sampleKeyReference]

        EnrollmentTestHarness {
            $0.onComputeFingerprint = {
                $0.terminated = true
                return EnrollmentTestHarness.sampleFingerprint
            }
        }.expectRefusal(.cancelled, deleted: deleted)

        EnrollmentTestHarness {
            $0.onExtractPublicKey = { _ in throw AuthorityRefusal.invalidPublicKey }
        }.expectRefusal(.invalidPublicKey, deleted: deleted)

        EnrollmentTestHarness {
            $0.deleteSucceeds = false
            $0.onCreateKey = Self.signalDuringCreate
        }.expectRefusal(.keychainFailure, deleted: deleted)
    }

    @Test func sigactionInstallFailureFailsClosedAndRestoresPartialHandlers() {
        let cases: [(signal: Int32, restored: [Int32], flags: [Int32])] = [
            (SIGTERM, [], []),
            (SIGINT, [SIGTERM], [SIGTERM * 10]),
        ]
        for entry in cases {
            let harness = EnrollmentTestHarness { $0.failInstallOnSignal = entry.signal }
            harness.expectRefusal(.nativeCryptoFailure, restored: entry.restored)
            #expect(!harness.confirmed && !harness.createdKey)
            #expect(harness.restoredFlags == entry.flags)
        }
    }

    @Test func directCHandlerCallbackSetsAtomicFlagAndTriggersRollback() {
        // Exercises the real `@convention(c)` handler's `sig_atomic_t` flag write via direct
        // synthetic callback invocation; does not prove real OS signal delivery or `/dev/tty` EINTR.
        let harness = EnrollmentTestHarness {
            $0.useLiveFlagHooks = true
            $0.onCreateKey = {
                $0.capturedTermHandler?(SIGTERM)
                return "created-key"
            }
        }
        harness.expectRefusal(.cancelled, deleted: [EnrollmentTestHarness.sampleKeyReference])
        #expect(!EnrollmentSignalGuard.Hooks.live.hasReceivedSignal())
    }
}
