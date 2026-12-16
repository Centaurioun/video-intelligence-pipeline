import Foundation

private enum TestFailure: Error { case assertion(String) }

private func expect(_ condition: @autoclosure () throws -> Bool, _ message: String) throws {
    if !(try condition()) { throw TestFailure.assertion(message) }
}

private func expectThrows<T>(_ body: () throws -> T, _ message: String) throws {
    do { _ = try body(); throw TestFailure.assertion(message) }
    catch is TestFailure { throw TestFailure.assertion(message) }
    catch { return }
}

private final class FakeClock: MonotonicClock {
    var now: UInt64
    var incrementOnRead: UInt64
    init(_ now: UInt64 = 0, incrementOnRead: UInt64 = 0) { self.now = now; self.incrementOnRead = incrementOnRead }
    func tick(_ amount: UInt64) { now += amount }
}

private final class FakeExecutor: CommandExecutor {
    var results: [LifecycleObservation]
    var invocations: [ProcessInvocation] = []
    let clock: FakeClock?
    let tickAfterRun: UInt64
    init(results: [LifecycleObservation], clock: FakeClock? = nil, tickAfterRun: UInt64 = 0) {
        self.results = results; self.clock = clock; self.tickAfterRun = tickAfterRun
    }
    func run(_ invocation: ProcessInvocation) -> LifecycleObservation {
        invocations.append(invocation)
        clock?.tick(tickAfterRun)
        if results.isEmpty {
            return LifecycleObservation(launchRequested: true, launchObserved: false, terminationRequested: false, terminationObserved: false, exitStatus: nil, directChildReaped: false)
        }
        return results.removeFirst()
    }
}

private final class FakePathInspector: PathInspector {
    var entries: [String: PathKind]
    init(_ entries: [String: PathKind]) { self.entries = entries }
    func kind(at path: String) -> PathKind { entries[path] ?? .missing }
}

private final class MemorySink: EvidenceSink {
    var records: [String] = []
    let clock: FakeClock
    let tickPerAppend: UInt64
    init(clock: FakeClock, tickPerAppend: UInt64 = 0) { self.clock = clock; self.tickPerAppend = tickPerAppend }
    func append(_ record: String, before deadline: UInt64) -> Bool {
        guard clock.now < deadline else { return false }
        records.append(record)
        clock.tick(tickPerAppend)
        return true
    }
}

private func ok() -> LifecycleObservation {
    LifecycleObservation(launchRequested: true, launchObserved: true, terminationRequested: false, terminationObserved: false, exitStatus: 0, directChildReaped: true)
}

@main
private struct Stage2ExecutionHarnessTests {
    static func main() throws {
        var count = 0
        func test(_ name: String, _ body: () throws -> Void) {
            do { try body(); print("PASS \(name)"); count += 1 }
            catch { fputs("FAIL \(name): \(error)\n", stderr); exit(1) }
        }

        test("duration parsing rejects placeholders and malformed inputs") {
            for invalid in ["${cap}s", "", "0s", "0.0s", "-1s", "1m", "1.1234567890s", "NaNs"] {
                try expectThrows({ try DurationBudget(argument: invalid) }, "accepted malformed duration: \(invalid)")
            }
        }

        test("duration parsing preserves exact positive numeric duration") {
            try expect(DurationBudget(argument: "20s").argument == "20s", "integer duration argv changed")
            try expect(DurationBudget(argument: "0.5s").nanoseconds == 500_000_000, "subsecond duration changed")
            try expect(DurationBudget(argument: "2.125s").argument == "2.125s", "fractional duration changed")
            try expectThrows({ try DurationBudget(nanoseconds: 0) }, "accepted zero budget")
        }

        test("timeout invocation uses an explicit exact argv") {
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: ["--flag", "value"], localBudget: DurationBudget(argument: "30s"))
            let invocation = try InvocationBuilder.build(timeoutExecutable: "/opt/homebrew/bin/timeout", command: command, budget: DurationBudget(argument: "20s"))
            try expect(invocation.executable == "/opt/homebrew/bin/timeout", "timeout executable mismatch")
            try expect(invocation.arguments == ["--foreground", "--signal=TERM", "--kill-after=5s", "20s", "/usr/bin/true", "--flag", "value"], "argv was not preserved exactly")
        }

        test("command rejects relative executable and NUL arguments") {
            try expectThrows({ try HarnessCommand(executable: "true", arguments: [], localBudget: DurationBudget(argument: "1s")) }, "accepted relative executable")
            try expectThrows({ try HarnessCommand(executable: "/usr/bin/true", arguments: ["bad\0arg"], localBudget: DurationBudget(argument: "1s")) }, "accepted NUL argument")
        }

        test("operational budget is capped by local, phase, and global reserve") {
            let contract = DeadlineContract(globalDeadline: 1_200, phaseDeadline: 800, stopReapReserve: 300, evidenceDeadline: 1_300, detachDeadline: 1_500)
            let budget = contract.operationBudget(now: 100, localBudget: try DurationBudget(nanoseconds: 600))
            try expect(budget?.nanoseconds == 600, "budget did not reserve 300ns for stopping and reaping")
            let phaseLimited = contract.operationBudget(now: 700, localBudget: try DurationBudget(nanoseconds: 900))
            try expect(phaseLimited?.nanoseconds == 100, "phase deadline was not applied")
        }

        test("exhausted operational budget dispatches nothing") {
            let clock = FakeClock(700)
            let contract = DeadlineContract(globalDeadline: 1_000, phaseDeadline: 700, stopReapReserve: 100, evidenceDeadline: 1_100, detachDeadline: 1_200)
            let executor = FakeExecutor(results: [ok()])
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "1s"))
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor, timeoutExecutable: "/opt/homebrew/bin/timeout").run([command])
            try expect(result.aborted && executor.invocations.isEmpty, "dispatched after deadline exhaustion")
        }

        test("first operation failure aborts before second dispatch") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 10_000, phaseDeadline: 9_000, stopReapReserve: 1_000, evidenceDeadline: 11_000, detachDeadline: 12_000)
            let failure = LifecycleObservation(launchRequested: true, launchObserved: true, terminationRequested: false, terminationObserved: false, exitStatus: 7, directChildReaped: true)
            let executor = FakeExecutor(results: [failure, ok()])
            let commands = try [
                HarnessCommand(executable: "/usr/bin/true", arguments: ["first"], localBudget: DurationBudget(argument: "2s")),
                HarnessCommand(executable: "/usr/bin/true", arguments: ["second"], localBudget: DurationBudget(argument: "2s"))
            ]
            let result = ExecutionSequence(clock: clock, deadlines: contract, executor: executor, timeoutExecutable: "/opt/homebrew/bin/timeout").run(commands)
            try expect(result.aborted && executor.invocations.count == 1, "continued after first failed command")
            try expect(result.outcomes.first?.exitStatus == 7, "failure status was not preserved")
        }

        test("budget is recomputed after every operation using the same clock") {
            let clock = FakeClock(100)
            let contract = DeadlineContract(globalDeadline: 5_000, phaseDeadline: 4_000, stopReapReserve: 1_000, evidenceDeadline: 6_000, detachDeadline: 7_000)
            let executor = FakeExecutor(results: [ok(), ok()], clock: clock, tickAfterRun: 1_500)
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "3s"))
            _ = ExecutionSequence(clock: clock, deadlines: contract, executor: executor, timeoutExecutable: "/opt/homebrew/bin/timeout").run([command, command])
            try expect(executor.invocations.map(\.timeout.nanoseconds) == [3_900, 2_400], "remaining budget was not recomputed after operation duration")
        }

        test("attempt identity is consumed once and cannot be reused") {
            let registry = AttemptRegistry()
            try registry.consume("rul153-test-a")
            try expectThrows({ try registry.consume("rul153-test-a") }, "reused consumed attempt identity")
            try expectThrows({ try registry.consume("bad/../attempt") }, "accepted malformed attempt identity")
        }

        test("attempt-root path guard accepts a new contained file") {
            let inspector = FakePathInspector(["/attempt": .directory])
            let scope = try AttemptPathScope(root: "/attempt", inspector: inspector)
            try expect(try scope.newFilePath(relativePath: "attempt.log") == "/attempt/attempt.log", "contained evidence path mismatch")
        }

        test("attempt-root path guard rejects external, traversal, and absolute paths") {
            let scope = try AttemptPathScope(root: "/attempt", inspector: FakePathInspector(["/attempt": .directory]))
            for path in ["/tmp/rul150-start-record", "../outside", "nested/../../outside", ""] {
                try expectThrows({ try scope.newFilePath(relativePath: path) }, "accepted unsafe output path: \(path)")
            }
        }

        test("attempt-root path guard rejects symlink redirection and existing target") {
            let links = FakePathInspector(["/attempt": .directory, "/attempt/link": .symbolicLink])
            let linkScope = try AttemptPathScope(root: "/attempt", inspector: links)
            try expectThrows({ try linkScope.newFilePath(relativePath: "link/out.log") }, "followed symlink parent")
            let existing = try AttemptPathScope(root: "/attempt", inspector: FakePathInspector(["/attempt": .directory, "/attempt/out.log": .regularFile]))
            try expectThrows({ try existing.newFilePath(relativePath: "out.log") }, "overwrote existing target")
            try expectThrows({ try AttemptPathScope(root: "/attempt-link", inspector: FakePathInspector(["/attempt-link": .symbolicLink])) }, "accepted symlink root")
        }

        test("evidence capture stops at its deadline and preserves partial records") {
            let clock = FakeClock(0)
            let sink = MemorySink(clock: clock, tickPerAppend: 1)
            let result = EvidenceCapture(clock: clock, deadline: 2, sink: sink).capture(["one", "two", "three"])
            try expect(result.captured == ["one", "two"], "partial evidence was not preserved")
            try expect(result.stoppedAtDeadline, "capture continued beyond deadline")
            try expect(sink.records == result.captured, "sink/result evidence diverged")
        }

        test("evidence capture reports a record written across the deadline") {
            let clock = FakeClock(0)
            let sink = MemorySink(clock: clock, tickPerAppend: 2)
            let result = EvidenceCapture(clock: clock, deadline: 1, sink: sink).capture(["possibly-late"])
            try expect(result.captured == ["possibly-late"], "successful append was omitted after crossing deadline")
            try expect(result.stoppedAtDeadline, "capture did not stop after crossing deadline")
        }

        test("descendant state remains not observed after direct child reap") {
            let outcome = ok()
            try expect(outcome.directChildReaped && outcome.exitStatus == 0, "direct-child result missing")
            try expect(outcome.descendant == .notObserved, "inferred descendant cleanup from direct-child exit")
        }

        test("synthetic sequence uses fake executor and dispatches no operational executable") {
            let clock = FakeClock(0)
            let contract = DeadlineContract(globalDeadline: 9_000_000_000, phaseDeadline: 8_000_000_000, stopReapReserve: 1_000_000_000, evidenceDeadline: 10_000_000_000, detachDeadline: 11_000_000_000)
            let executor = FakeExecutor(results: [ok()])
            let command = try HarnessCommand(executable: "/usr/bin/true", arguments: [], localBudget: DurationBudget(argument: "1s"))
            _ = ExecutionSequence(clock: clock, deadlines: contract, executor: executor, timeoutExecutable: "/opt/homebrew/bin/timeout").run([command])
            try expect(executor.invocations.count == 1, "fake executor was not used")
            try expect(!executor.invocations.contains(where: { $0.arguments.contains(where: { $0.contains("hdiutil") || $0.contains("diskutil") }) }), "operational command entered synthetic suite")
        }

        print("SYNTHETIC_TESTS_PASSED=\(count)")
    }
}
