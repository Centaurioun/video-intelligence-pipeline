import XCTest
@testable import VIPDesktop

final class StorageBackupViewTests: XCTestCase {
    func testStatusDecodesOptionalBackupFieldsAndReaderPermissions() throws {
        let json = """
        {"backups":[{"library_id":"a","versions":[3,2],"payload_bytes":1024,"automatic":true,"saved":3,"retry":null}],
         "readers":[{"library_id":"b","name":"Reader","visual":false,"search":true}],"free_bytes":4096}
        """
        let status = try JSONDecoder().decode(StorageBackupStatus.self, from: Data(json.utf8))
        XCTAssertEqual(status.backups.first?.versions, [3, 2])
        XCTAssertEqual(status.backups.first?.saved, 3)
        XCTAssertNil(status.backups.first?.retry)
        XCTAssertEqual(status.readers.first?.search, true)
        XCTAssertEqual(status.readers.first?.visual, false)
        XCTAssertEqual(status.free_bytes, 4096)
    }

    func testMissingRequiredStatusIsRejected() {
        XCTAssertThrowsError(try JSONDecoder().decode(StorageBackupStatus.self, from: Data("{}".utf8)))
    }
}

extension StorageBackupViewTests {
    func testBackupFeedbackReplacesOldResultAndRejectsOverlappingWork() {
        var activity = BackupActivity()
        XCTAssertTrue(activity.begin("Verifying A…"))
        activity.finish("A verified")
        XCTAssertTrue(activity.begin("Verifying B…"))
        XCTAssertEqual(activity.message, "Verifying B…")
        XCTAssertFalse(activity.begin("Refreshing…"))
        XCTAssertEqual(activity.message, "Verifying B…")
        activity.finish(nil)
        XCTAssertNil(activity.message)
        XCTAssertFalse(activity.busy)
    }

    @MainActor
    func testTabSwitchPreservesInFlightBusyStateAndCompletionFeedback() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-tab-switch")
        let gate = AsyncRequestGate()
        let recorder = RequestRecorder()
        let model = StorageBackupModel(
            requestHandler: { ws, args in
                await recorder.record(workspace: ws, args: args)
                if args["action"] == "save" {
                    await gate.wait()
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 4096)
            }
        )

        await model.syncWorkspace(workspace)
        XCTAssertEqual(model.status?.free_bytes, 4096)

        let task = model.startMutation(
            StorageBackupMutation(args: ["action": "save", "library_id": "lib-1"], libraryName: "Family"),
            workspace: workspace
        )
        await gate.waitUntilEntered()
        XCTAssertTrue(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Updating storage…")

        // Simulate Settings tab teardown and remount while mutation is still in flight.
        await model.syncWorkspace(workspace)
        XCTAssertTrue(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Updating storage…")
        let callsDuringBusy = await recorder.count
        XCTAssertEqual(callsDuringBusy, 2)

        await gate.release()
        await task.value
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Storage updated.")

        // Simulate Settings tab teardown and remount after completion.
        await model.syncWorkspace(workspace)
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Storage updated.")
        XCTAssertEqual(model.status?.free_bytes, 4096)
    }

    @MainActor
    func testLegacyReaderStatusAllowsInspectionButCannotSubmitAGrantOrRemoval() async throws {
        let workspace = URL(fileURLWithPath: "/generated/unversioned-reader")
        let recorder = RequestRecorder()
        let model = StorageBackupModel(requestHandler: { ws, args in
            await recorder.record(workspace: ws, args: args)
            return Data("""
            {"backups":[],"readers":[{"library_id":"id","name":"Reader","visual":false,"search":false}],"free_bytes":3}
            """.utf8)
        })
        await model.syncWorkspace(workspace)
        let reader = try XCTUnwrap(model.status?.readers.first)
        for action in ["permissions", "remove"] {
            let mutation = StorageBackupMutation(
                args: ["action": action, "library_id": "id", "search": "true", "visual": "true"],
                expectedReader: reader
            )
            let accepted = await model.performMutation(mutation, workspace: workspace)
            XCTAssertFalse(accepted)
        }
        let actions = await recorder.calls.map { $0.args["action"] }
        XCTAssertEqual(actions, ["status"])
    }

    @MainActor
    func testIdleRemountRefreshesRevokedGrantsAndRejectsOldVisualToggle() async throws {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-revoked")
        let recorder = RequestRecorder()
        let model = StorageBackupModel(requestHandler: { ws, args in
            await recorder.record(workspace: ws, args: args)
            let allowed = await recorder.count == 1
            return Data("""
            {"backups":[],"readers":[{"library_id":"reader","name":"Reader","visual":false,"search":\(allowed),"revision":"rev-\(allowed)"}],"free_bytes":123}
            """.utf8)
        })
        await model.syncWorkspace(workspace)
        let old = try XCTUnwrap(model.status?.readers.first)
        XCTAssertTrue(old.search)
        let visualToggle = StorageBackupMutation(args: [
            "action": "permissions", "library_id": old.library_id,
            "search": String(old.search), "visual": "true",
        ], expectedReader: old)

        await model.syncWorkspace(workspace)
        XCTAssertEqual(model.status?.readers.first?.search, false)
        let accepted = await model.performMutation(visualToggle, workspace: workspace)
        XCTAssertFalse(accepted)
        let actions = await recorder.calls.map { $0.args["action"] }
        XCTAssertEqual(actions, ["status", "status"])
        let current = try XCTUnwrap(model.status?.readers.first)
        let grantSearch = StorageBackupMutation(args: [
            "action": "permissions", "library_id": current.library_id,
            "search": "true", "visual": "false",
        ], expectedReader: current)
        let granted = await model.performMutation(grantSearch, workspace: workspace)
        XCTAssertTrue(granted)
        let submitted = await recorder.calls.first { $0.args["action"] == "permissions" }
        var expected = grantSearch.args
        expected["expected_revision"] = "rev-false"
        XCTAssertEqual(submitted?.args, expected)
    }

    @MainActor
    func testStatusRefreshSuspendsReaderActionsAndFailureLeavesNoStaleGrants() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-pending")
        let gate = AsyncRequestGate()
        let recorder = RequestRecorder()
        let model = StorageBackupModel(requestHandler: { ws, args in
            await recorder.record(workspace: ws, args: args)
            if await recorder.count == 1 {
                return Data("""
                {"backups":[],"readers":[{"library_id":"reader","name":"Reader","visual":false,"search":true}],"free_bytes":123}
                """.utf8)
            }
            await gate.wait()
            throw VIPStorage.Failure.unavailable
        })
        await model.syncWorkspace(workspace)
        XCTAssertEqual(model.status?.readers.first?.search, true)
        let refresh = Task { await model.refresh(for: workspace) }
        await gate.waitUntilEntered()
        XCTAssertTrue(model.activity.busy)
        XCTAssertNil(model.status)
        await gate.release()
        let refreshed = await refresh.value
        XCTAssertFalse(refreshed)
        XCTAssertNil(model.status)
        XCTAssertEqual(model.activity.message, VIPStorage.Failure.unavailable.errorDescription)
        await model.syncWorkspace(workspace)
        let count = await recorder.count
        XCTAssertEqual(count, 3)
    }

    @MainActor
    func testWorkspaceChangeClearsStaleStateAndReloadsNewWorkspace() async {
        let workspaceA = URL(fileURLWithPath: "/tmp/vip-backup-ws-a")
        let workspaceB = URL(fileURLWithPath: "/tmp/vip-backup-ws-b")
        let model = StorageBackupModel(
            requestHandler: { ws, args in
                if args["action"] == "save" {
                    return Data("{}".utf8)
                }
                let freeBytes = ws.standardizedFileURL == workspaceA.standardizedFileURL ? 1024 : 8192
                return Self.statusPayload(freeBytes: freeBytes)
            }
        )

        await model.syncWorkspace(workspaceA)
        XCTAssertEqual(model.status?.free_bytes, 1024)
        let saved = await model.performMutation(
            StorageBackupMutation(args: ["action": "save", "library_id": "lib-1"]),
            workspace: workspaceA
        )
        XCTAssertTrue(saved)
        XCTAssertEqual(model.activity.message, "Storage updated.")

        await model.syncWorkspace(workspaceB)
        XCTAssertEqual(model.activeWorkspace, workspaceB.standardizedFileURL)
        XCTAssertEqual(model.status?.free_bytes, 8192)
        XCTAssertNil(model.activity.message)
        XCTAssertFalse(model.activity.busy)
        let stale = await model.performMutation(
            StorageBackupMutation(args: ["action": "save", "library_id": "lib-1"]),
            workspace: workspaceA
        )
        XCTAssertFalse(stale)
        XCTAssertEqual(model.activeWorkspace, workspaceB.standardizedFileURL)
    }

    @MainActor
    func testWorkspaceChangeDuringInFlightMutationDiscardsStaleStatusAndClearsBusy() async {
        let workspaceA = URL(fileURLWithPath: "/tmp/vip-backup-stale-a")
        let workspaceB = URL(fileURLWithPath: "/tmp/vip-backup-stale-b")
        let gate = AsyncRequestGate()
        var changeCount = 0
        let model = StorageBackupModel(
            requestHandler: { workspace, args in
                if args["action"] == "restore" {
                    await gate.wait()
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: workspace == workspaceB.standardizedFileURL ? 8192 : 2048)
            }
        )

        await model.syncWorkspace(workspaceA)
        XCTAssertEqual(model.status?.free_bytes, 2048)

        let task = model.startMutation(
            StorageBackupMutation(args: ["action": "restore", "library_id": "lib-1", "sequence": "1"]),
            workspace: workspaceA,
            onChange: { changeCount += 1 }
        )
        await gate.waitUntilEntered()
        XCTAssertTrue(model.activity.busy)

        await model.syncWorkspace(workspaceB)
        XCTAssertEqual(model.activeWorkspace, workspaceB.standardizedFileURL)
        XCTAssertNil(model.status)

        await gate.release()
        await task.value
        XCTAssertEqual(model.status?.free_bytes, 8192)
        XCTAssertFalse(model.activity.busy)
        XCTAssertNil(model.activity.message)
        XCTAssertEqual(changeCount, 0)
    }

    @MainActor
    func testSingleFlightRejectsOverlappingRefreshAndMutation() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-single-flight")
        let gate = AsyncRequestGate()
        let recorder = RequestRecorder()
        let model = StorageBackupModel(
            requestHandler: { ws, args in
                await recorder.record(workspace: ws, args: args)
                if args["action"] == "verify" {
                    await gate.wait()
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 4096)
            }
        )

        let task = model.startMutation(
            StorageBackupMutation(args: ["action": "verify", "library_id": "lib-1"], libraryName: "Trips"),
            workspace: workspace
        )
        await gate.waitUntilEntered()

        let overlappingRefresh = await model.refresh(for: workspace)
        let overlappingMutation = await model.performMutation(
            StorageBackupMutation(args: ["action": "save", "library_id": "lib-1"]),
            workspace: workspace
        )
        XCTAssertFalse(overlappingRefresh)
        XCTAssertFalse(overlappingMutation)
        XCTAssertTrue(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Verifying latest backup for Trips…")
        let recordedCount = await recorder.count
        XCTAssertEqual(recordedCount, 1)

        await gate.release()
        await task.value
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(model.activity.message, "Trips · Latest backup restored and verified in temporary storage.")
    }

    @MainActor
    func testImportAcquiresAndReleasesSecurityScopedLeaseOnSuccessAndError() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-import-ws")
        let sourceURL = URL(fileURLWithPath: "/tmp/vip-backup-import-source")
        let accessor = RecordingStorageAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let state = RequestBehaviorState()
        var changeCount = 0

        let model = StorageBackupModel(
            requestHandler: { _, args in
                if args["action"] == "import" {
                    let activeDuringRequest = accessManager.activeCount(for: sourceURL)
                    await state.recordActiveCount(activeDuringRequest)
                    if await state.shouldFail {
                        throw VIPStorage.Failure.unavailable
                    }
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 4096)
            },
            acquireSecurityScope: { url, requireAccess in
                accessManager.acquire(url: url, requireAccess: requireAccess)
            },
            isSandboxed: { true }
        )

        let request = StorageBackupImportRequest(
            source: sourceURL,
            publicKey: "  abcdef  ",
            name: "Imported",
            search: true,
            visual: false
        )
        let ok = await model.importLibrary(request, workspace: workspace) { changeCount += 1 }
        XCTAssertTrue(ok)
        XCTAssertEqual(changeCount, 1)
        let activeDuringSuccess = await state.activeCounts
        XCTAssertEqual(activeDuringSuccess, [1])
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        XCTAssertEqual(accessor.startCalls, [sourceURL.standardizedFileURL.path])
        XCTAssertEqual(accessor.stopCalls, [sourceURL.standardizedFileURL.path])

        await state.setShouldFail(true)
        let failed = await model.importLibrary(request, workspace: workspace) { changeCount += 1 }
        XCTAssertFalse(failed)
        XCTAssertEqual(changeCount, 1)
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(model.activity.message, VIPStorage.Failure.unavailable.errorDescription)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        XCTAssertEqual(accessor.startCalls.count, 2)
        XCTAssertEqual(accessor.stopCalls.count, 2)
    }

    @MainActor
    func testExportAcquiresAndReleasesSecurityScopedLeaseOnSuccessAndError() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-export-ws")
        let destinationURL = URL(fileURLWithPath: "/tmp/vip-backup-export-dest")
        let accessor = RecordingStorageAccessor()
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let state = RequestBehaviorState()

        let model = StorageBackupModel(
            requestHandler: { _, args in
                if args["action"] == "export" {
                    await state.recordActiveCount(accessManager.activeCount(for: destinationURL))
                    if await state.shouldFail {
                        throw VIPStorage.Failure.unavailable
                    }
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 4096)
            },
            acquireSecurityScope: { url, requireAccess in
                accessManager.acquire(url: url, requireAccess: requireAccess)
            },
            isSandboxed: { true }
        )

        let ok = await model.exportBackup(
            libraryID: "lib-1",
            version: 2,
            destination: destinationURL,
            workspace: workspace
        )
        XCTAssertTrue(ok)
        let activeCounts = await state.activeCounts
        XCTAssertEqual(activeCounts, [1])
        XCTAssertEqual(accessManager.activeCount(for: destinationURL), 0)
        XCTAssertEqual(accessor.stopCalls, [destinationURL.standardizedFileURL.path])

        await state.setShouldFail(true)
        let failed = await model.exportBackup(
            libraryID: "lib-1",
            version: 2,
            destination: destinationURL,
            workspace: workspace
        )
        XCTAssertFalse(failed)
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(accessManager.activeCount(for: destinationURL), 0)
        XCTAssertEqual(accessor.startCalls.count, 2)
        XCTAssertEqual(accessor.stopCalls.count, 2)
    }

    @MainActor
    func testSecurityScopeDenialFailsWhenSandboxedAndFallsBackWhenUnsandboxed() async {
        let workspace = URL(fileURLWithPath: "/tmp/vip-backup-sandbox-ws")
        let sourceURL = URL(fileURLWithPath: "/tmp/vip-backup-sandbox-source")
        let accessor = RecordingStorageAccessor()
        accessor.deniedPaths = [sourceURL.standardizedFileURL.path]
        let accessManager = SecurityScopedAccessManager(accessor: accessor)
        let recorder = RequestRecorder()

        let sandboxedModel = StorageBackupModel(
            requestHandler: { ws, args in
                await recorder.record(workspace: ws, args: args)
                return Self.statusPayload(freeBytes: 4096)
            },
            acquireSecurityScope: { url, requireAccess in
                accessManager.acquire(url: url, requireAccess: requireAccess)
            },
            isSandboxed: { true }
        )
        let request = StorageBackupImportRequest(
            source: sourceURL,
            publicKey: "deadbeef",
            name: "Shared",
            search: true,
            visual: false
        )
        let denied = await sandboxedModel.importLibrary(request, workspace: workspace)
        XCTAssertFalse(denied)
        XCTAssertFalse(sandboxedModel.activity.busy)
        XCTAssertEqual(
            sandboxedModel.activity.message,
            StorageBackupError.accessDenied(sourceURL).errorDescription
        )
        let deniedExport = await sandboxedModel.exportBackup(
            libraryID: "lib-1", version: 1, destination: sourceURL, workspace: workspace
        )
        XCTAssertFalse(deniedExport)
        let sandboxedCalls = await recorder.count
        XCTAssertEqual(sandboxedCalls, 0)

        let unsandboxedModel = StorageBackupModel(
            requestHandler: { ws, args in
                await recorder.record(workspace: ws, args: args)
                if args["action"] == "import" {
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 4096)
            },
            acquireSecurityScope: { url, requireAccess in
                accessManager.acquire(url: url, requireAccess: requireAccess)
            },
            isSandboxed: { false }
        )
        let allowed = await unsandboxedModel.importLibrary(request, workspace: workspace)
        XCTAssertTrue(allowed)
        XCTAssertEqual(accessManager.activeCount(for: sourceURL), 0)
        let totalCalls = await recorder.count
        XCTAssertEqual(totalCalls, 2)
    }

    private static func statusPayload(freeBytes: Int) -> Data {
        let json = """
        {"backups":[],"readers":[],"free_bytes":\(freeBytes)}
        """
        return Data(json.utf8)
    }
}

private final class RecordingStorageAccessor: SecurityScopedResourceAccessor, @unchecked Sendable {
    private let lock = NSLock()
    var deniedPaths: Set<String> = []
    private(set) var startCalls: [String] = []
    private(set) var stopCalls: [String] = []

    func startAccessing(_ url: URL) -> Bool {
        lock.lock()
        defer { lock.unlock() }
        let path = url.standardizedFileURL.path
        startCalls.append(path)
        return !deniedPaths.contains(path)
    }

    func stopAccessing(_ url: URL) {
        lock.lock()
        defer { lock.unlock() }
        stopCalls.append(url.standardizedFileURL.path)
    }
}

private actor AsyncRequestGate {
    private var entered = false
    private var enteredWaiters: [CheckedContinuation<Void, Never>] = []
    private var released = false
    private var releaseWaiters: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        entered = true
        for waiter in enteredWaiters {
            waiter.resume()
        }
        enteredWaiters.removeAll()
        if released { return }
        await withCheckedContinuation { continuation in
            releaseWaiters.append(continuation)
        }
    }

    func waitUntilEntered() async {
        if entered { return }
        await withCheckedContinuation { continuation in
            enteredWaiters.append(continuation)
        }
    }

    func release() {
        released = true
        for waiter in releaseWaiters {
            waiter.resume()
        }
        releaseWaiters.removeAll()
    }
}

private actor RequestRecorder {
    private(set) var calls: [(workspace: URL, args: [String: String])] = []

    var count: Int { calls.count }

    func record(workspace: URL, args: [String: String]) {
        calls.append((workspace, args))
    }
}

private actor RequestBehaviorState {
    private(set) var shouldFail = false
    private(set) var activeCounts: [Int] = []

    func setShouldFail(_ value: Bool) {
        shouldFail = value
    }

    func recordActiveCount(_ count: Int) {
        activeCounts.append(count)
    }
}

extension StorageBackupViewTests {
    @MainActor
    func testCancelledRefreshClearsBusyWithoutAnErrorMessage() async {
        let model = StorageBackupModel(requestHandler: { _, _ in throw CancellationError() })
        await model.syncWorkspace(URL(fileURLWithPath: "/generated/cancelled"))
        XCTAssertFalse(model.activity.busy)
        XCTAssertNil(model.activity.message)
    }

    @MainActor
    func testUnrecognizedMutationErrorNeverPublishesRawDetails() async {
        let model = StorageBackupModel(requestHandler: { _, _ in
            throw NSError(domain: "generated", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: "private detail"])
        })
        let result = await model.performMutation(
            StorageBackupMutation(args: ["action": "save"]),
            workspace: URL(fileURLWithPath: "/generated/backup")
        )
        XCTAssertFalse(result)
        XCTAssertFalse(model.activity.busy)
        XCTAssertEqual(model.activity.message, VIPStorage.Failure.unavailable.errorDescription)
    }
}

extension StorageBackupViewTests {
    @MainActor
    func testCancelledOldWorkspaceReloadsNewWorkspaceWithFreshTask() async {
        let old = URL(fileURLWithPath: "/generated/old")
        let new = URL(fileURLWithPath: "/generated/new")
        let gate = AsyncRequestGate()
        let model = StorageBackupModel(requestHandler: { workspace, _ in
            if workspace == old { await gate.wait() }
            try Task.checkCancellation()
            return Self.statusPayload(freeBytes: 8192)
        })
        let first = Task { await model.syncWorkspace(old) }
        await gate.waitUntilEntered()
        first.cancel()
        await model.syncWorkspace(new)
        await gate.release()
        await first.value
        XCTAssertEqual(model.status?.free_bytes, 8192)
        XCTAssertEqual(model.activeWorkspace, new)
        XCTAssertNil(model.activity.message)
        XCTAssertFalse(model.activity.busy)
    }

    @MainActor
    func testCancelledImportReleasesBookmarkAndNeverPublishesStaleSuccess() async {
        let source = URL(fileURLWithPath: "/generated/import")
        let gate = AsyncRequestGate()
        let accessor = RecordingStorageAccessor()
        let manager = SecurityScopedAccessManager(accessor: accessor)
        var changes = 0
        let model = StorageBackupModel(
            requestHandler: { _, args in
                if args["action"] == "import" {
                    await gate.wait()
                    return Data("{}".utf8)
                }
                return Self.statusPayload(freeBytes: 8192)
            },
            acquireSecurityScope: { manager.acquire(url: $0, requireAccess: $1) },
            isSandboxed: { true }
        )
        let task = model.startMutation(
            StorageBackupMutation(args: ["action": "import"], scopedURL: source),
            workspace: URL(fileURLWithPath: "/generated/import-space"),
            onChange: { changes += 1 }
        )
        await gate.waitUntilEntered()
        XCTAssertEqual(manager.activeCount(for: source), 1)
        task.cancel()
        await gate.release()
        await task.value
        XCTAssertEqual(manager.activeCount(for: source), 0)
        XCTAssertEqual(accessor.stopCalls.count, 1)
        XCTAssertEqual(changes, 0)
        XCTAssertNil(model.activity.message)
        XCTAssertFalse(model.activity.busy)
    }
}

extension StorageBackupViewTests {
    @MainActor
    func testCancellationAfterPermissionWriteDoesNotLeaveActionableStaleReader() async throws {
        let workspace = URL(fileURLWithPath: "/generated/perms")
        let gate = AsyncRequestGate()
        let model = StorageBackupModel(requestHandler: { _, args in
            if args["action"] == "permissions" {
                await gate.wait()
                try Task.checkCancellation()
            }
            return Data("""
            {"backups":[],"readers":[{"library_id":"id","name":"Reader","visual":false,"search":true,"revision":"rev-a"}],"free_bytes":3}
            """.utf8)
        })
        await model.syncWorkspace(workspace)
        let reader = try XCTUnwrap(model.status?.readers.first)
        let revoke = StorageBackupMutation(
            args: ["action": "permissions", "library_id": "id", "search": "false", "visual": "false"],
            expectedReader: reader
        )
        let task = model.startMutation(revoke, workspace: workspace)
        await gate.waitUntilEntered()
        task.cancel()
        await gate.release()
        await task.value
        XCTAssertNil(model.status)
        XCTAssertFalse(model.activity.busy)
        let accepted = await model.performMutation(revoke, workspace: workspace)
        XCTAssertFalse(accepted)
    }
}
