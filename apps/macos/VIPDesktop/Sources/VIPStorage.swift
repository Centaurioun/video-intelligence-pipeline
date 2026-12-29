import Foundation

enum VIPStorage {
    enum Failure: LocalizedError {
        case unavailable
        var errorDescription: String? { "Storage request failed. Check the release, folder permissions, publisher key and available space." }
    }

    static func request(_ workspace: URL, _ args: [String:String]) async throws -> Data {
        try await Task.detached {
            let process = Process(), input = Pipe(), output = Pipe()
            let python = try String(contentsOf: workspace.appendingPathComponent("config/python-executable"), encoding: .utf8)
            process.executableURL = URL(fileURLWithPath: python.trimmingCharacters(in: .whitespacesAndNewlines))
            process.arguments = ["-I", "-B", workspace.appendingPathComponent("storage/start.py").path]
            process.standardInput = input
            process.standardOutput = output
            process.standardError = FileHandle.nullDevice
            let request = try JSONEncoder().encode(args)
            try process.run()
            defer { try? input.fileHandleForWriting.close() }
            try input.fileHandleForWriting.write(contentsOf: request)
            try input.fileHandleForWriting.close()
            let data = output.fileHandleForReading.readDataToEndOfFile()
            process.waitUntilExit()
            guard process.terminationStatus == 0 else { throw Failure.unavailable }
            return data
        }.value
    }
}
