import Foundation
import Metal
import MetalPerformanceShaders
import SwiftUI
import Dispatch
import Darwin

@main
struct VIPSandboxQualificationApp: App {
    var body: some Scene {
        WindowGroup("VIP Sandbox Qualification") {
            QualificationStatusView()
        }
    }
}

private struct QualificationStatusView: View {
    @State private var status = "No probe has run. Stage 2 requires separate Owner authorization."

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("VIP Sandbox Qualification")
                .font(.title2)
            Text("This isolated artifact is for bounded synthetic qualification only.")
            Text(status)
                .textSelection(.enabled)
        }
        .padding(24)
        .frame(minWidth: 440, minHeight: 180)
        .onAppear(perform: runOnlyWhenExplicitlyRequested)
    }

    private func runOnlyWhenExplicitlyRequested() {
        guard let mode = CommandLine.arguments.firstIndex(of: "--stage2-inert-once") else {
            return
        }

        let deadline = monotonicSeconds() + 180
        let matrixResultBox = MPSResultBox()
        let matrixFinished = DispatchSemaphore(value: 0)
        DispatchQueue.global(qos: .userInitiated).async {
            matrixResultBox.set(SyntheticMPSProbe.run())
            matrixFinished.signal()
        }
        let matrixWait = max(0, deadline - monotonicSeconds())
        guard matrixFinished.wait(timeout: .now() + matrixWait) == .success else {
            fputs("APP_MPS_DEADLINE_EXPIRED\n", stdout)
            fflush(stdout)
            exit(124)
        }
        let matrixResult = matrixResultBox.get()
        guard matrixResult == "PASS" else {
            recordStatus("MPS fixture: \(matrixResult); helper was not started.")
            return
        }

        let helper = Bundle.main.bundleURL
            .appendingPathComponent("Contents/Helpers/VIPSandboxQualificationBridge")
        let process = Process()
        process.executableURL = helper
        process.arguments = Array(CommandLine.arguments.dropFirst(mode))
            + ["--deadline-monotonic", String(deadline)]
        let output = Pipe()
        process.standardOutput = output
        process.standardError = output
        let termination = DispatchSemaphore(value: 0)
        let terminationState = HelperTerminationState()
        process.terminationHandler = { process in
            terminationState.observe(process.terminationStatus, reason: process.terminationReason)
            termination.signal()
        }

        do {
            try process.run()
            let remaining = max(0, deadline - monotonicSeconds())
            guard termination.wait(timeout: .now() + remaining) == .success else {
                terminationState.requestTermination()
                process.terminate()
                if termination.wait(timeout: .now() + 2) != .success {
                    terminationState.requestEscalation()
                    kill(process.processIdentifier, SIGKILL)
                    _ = termination.wait(timeout: .now() + 2)
                }
                process.waitUntilExit()
                let state = terminationState.snapshot(reaped: !process.isRunning)
                recordStatus("HELPER_DEADLINE_EXPIRED termination_requested=\(state.requested) escalation_requested=\(state.escalated) termination_observed=\(state.observed) termination_reason=\(state.reason) helper_exit_status=\(state.exitStatus) helper_reaped=\(state.reaped) descendants=NOT_OBSERVED")
                return
            }
            process.waitUntilExit()
            let data = output.fileHandleForReading.readDataToEndOfFile()
            let state = terminationState.snapshot(reaped: !process.isRunning)
            let body = String(decoding: data, as: UTF8.self)
            recordStatus("MPS fixture: PASS; termination_observed=\(state.observed) termination_reason=\(state.reason) helper_exit_status=\(state.exitStatus) helper_reaped=\(state.reaped) " + body)
        } catch {
            recordStatus("HELPER_LAUNCH_FAILED descendants=NOT_OBSERVED error=\(error.localizedDescription)")
        }
    }

    private func recordStatus(_ value: String) {
        status = value
        fputs(value + "\n", stdout)
        fflush(stdout)
    }
}

private func monotonicSeconds() -> TimeInterval {
    var value = timespec()
    clock_gettime(CLOCK_MONOTONIC, &value)
    return TimeInterval(value.tv_sec) + TimeInterval(value.tv_nsec) / 1_000_000_000
}

private final class MPSResultBox: @unchecked Sendable {
    private let lock = NSLock()
    private var result = "NOT_OBSERVED"

    func set(_ value: String) {
        lock.lock()
        result = value
        lock.unlock()
    }

    func get() -> String {
        lock.lock()
        defer { lock.unlock() }
        return result
    }
}

private final class HelperTerminationState: @unchecked Sendable {
    private let lock = NSLock()
    private var requested = false
    private var escalated = false
    private var observed = false
    private var exitStatus: Int32 = -1
    private var reason = "NOT_OBSERVED"

    func requestTermination() {
        lock.lock(); defer { lock.unlock() }
        requested = true
    }

    func requestEscalation() {
        lock.lock(); defer { lock.unlock() }
        escalated = true
    }

    func observe(_ status: Int32, reason terminationReason: Process.TerminationReason) {
        lock.lock(); defer { lock.unlock() }
        observed = true
        exitStatus = status
        reason = String(describing: terminationReason)
    }

    func snapshot(reaped: Bool) -> (requested: Bool, escalated: Bool, observed: Bool, exitStatus: Int32, reaped: Bool, reason: String) {
        lock.lock(); defer { lock.unlock() }
        return (requested, escalated, observed, exitStatus, reaped, reason)
    }
}

private enum SyntheticMPSProbe {
    static func run() -> String {
        guard let device = MTLCreateSystemDefaultDevice(),
              let queue = device.makeCommandQueue(),
              let commandBuffer = queue.makeCommandBuffer() else {
            return "NOT_AVAILABLE"
        }

        let left: [Float] = [1, 2, 3, 4]
        let right: [Float] = [5, 6, 7, 8]
        let byteCount = MemoryLayout<Float>.size * left.count
        guard let leftBuffer = device.makeBuffer(bytes: left, length: byteCount, options: .storageModeShared),
              let rightBuffer = device.makeBuffer(bytes: right, length: byteCount, options: .storageModeShared),
              let resultBuffer = device.makeBuffer(length: byteCount, options: .storageModeShared) else {
            return "ALLOCATION_FAILED"
        }

        let descriptor = MPSMatrixDescriptor(rows: 2, columns: 2, rowBytes: 2 * MemoryLayout<Float>.size, dataType: .float32)
        let leftMatrix = MPSMatrix(buffer: leftBuffer, descriptor: descriptor)
        let rightMatrix = MPSMatrix(buffer: rightBuffer, descriptor: descriptor)
        let resultMatrix = MPSMatrix(buffer: resultBuffer, descriptor: descriptor)
        let multiply = MPSMatrixMultiplication(
            device: device,
            transposeLeft: false,
            transposeRight: false,
            resultRows: 2,
            resultColumns: 2,
            interiorColumns: 2,
            alpha: 1,
            beta: 0
        )
        multiply.encode(commandBuffer: commandBuffer, leftMatrix: leftMatrix, rightMatrix: rightMatrix, resultMatrix: resultMatrix)
        commandBuffer.commit()
        commandBuffer.waitUntilCompleted()

        guard commandBuffer.status == .completed else {
            return "COMMAND_\(commandBuffer.status.rawValue)"
        }
        let values = resultBuffer.contents().bindMemory(to: Float.self, capacity: 4)
        let expected: [Float] = [19, 22, 43, 50]
        for index in expected.indices where !values[index].isFinite || abs(values[index] - expected[index]) > 0.0001 {
            return "WRONG_RESULT"
        }
        return "PASS"
    }
}
