import Foundation
import Metal
import MetalPerformanceShaders
import SwiftUI
import Dispatch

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

        let matrixResult = SyntheticMPSProbe.run()
        guard matrixResult == "PASS" else {
            status = "MPS fixture: \(matrixResult); helper was not started."
            return
        }

        let helper = Bundle.main.bundleURL
            .appendingPathComponent("Contents/Helpers/VIPSandboxQualificationBridge")
        let process = Process()
        process.executableURL = helper
        process.arguments = Array(CommandLine.arguments.dropFirst(mode))
        let output = Pipe()
        process.standardOutput = output
        process.standardError = output
        let termination = DispatchSemaphore(value: 0)
        process.terminationHandler = { _ in termination.signal() }

        do {
            try process.run()
            guard termination.wait(timeout: .now() + 180) == .success else {
                process.terminate()
                if termination.wait(timeout: .now() + 2) != .success {
                    kill(process.processIdentifier, SIGKILL)
                    _ = termination.wait(timeout: .now() + 2)
                }
                status = "HELPER_WALL_LIMIT_180_SECONDS"
                return
            }
            let data = output.fileHandleForReading.readDataToEndOfFile()
            status = "MPS fixture: PASS; helper exit \(process.terminationStatus): "
                + String(decoding: data, as: UTF8.self)
        } catch {
            status = "Helper launch failed: \(error.localizedDescription)"
        }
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
