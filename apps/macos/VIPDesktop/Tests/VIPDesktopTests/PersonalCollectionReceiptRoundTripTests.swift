import Foundation
import XCTest
@testable import VIPDesktop

private struct HarnessMetadata: Decodable {
    let library_a: String
    let library_b: String
    let generation_a: String
    let generation_b: String
    let generation_id_a: String
    let compatibility_sha256_a: String
}

private struct HarnessFailure: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

private final class RC03ReceiptHarnessClient {
    private static let maxLineBytes = 262_144

    private let process: Process
    private let stdinPipe: Pipe
    private let stdoutPipe: Pipe
    private let stderrPipe: Pipe
    private var readBuffer: Data
    let metadata: HarnessMetadata

    init(repoRoot: URL) throws {
        let process = Process()
        let stdinPipe = Pipe()
        let stdoutPipe = Pipe()
        let stderrPipe = Pipe()
        var buffer = Data()

        let harness = repoRoot
            .appendingPathComponent("tests/vip_fvs/integration/rc03_receipt_bridge_harness.py")
        process.executableURL = URL(fileURLWithPath: Self.resolvePython(repoRoot: repoRoot))
        process.arguments = [harness.path]
        var env = ProcessInfo.processInfo.environment
        let paths = ["src", "experiments", "scripts"].map { repoRoot.appendingPathComponent($0).path }
        env["PYTHONPATH"] = paths.joined(separator: ":")
        process.environment = env
        process.standardInput = stdinPipe
        process.standardOutput = stdoutPipe
        process.standardError = stderrPipe
        try process.run()

        let decodedMetadata: HarnessMetadata
        do {
            let initialLine = try Self.readLineData(
                from: stdoutPipe.fileHandleForReading,
                buffer: &buffer,
                maxBytes: Self.maxLineBytes
            )
            decodedMetadata = try JSONDecoder().decode(HarnessMetadata.self, from: initialLine)
        } catch {
            Self.terminate(process: process, stdinPipe: stdinPipe)
            let stderrSummary = Self.readStderrSummary(from: stderrPipe)
            throw HarnessFailure(message: "RC03 receipt harness init failed: \(error)\(stderrSummary)")
        }

        self.process = process
        self.stdinPipe = stdinPipe
        self.stdoutPipe = stdoutPipe
        self.stderrPipe = stderrPipe
        self.readBuffer = buffer
        self.metadata = decodedMetadata
    }

    deinit {
        close()
    }

    func close() {
        Self.terminate(process: process, stdinPipe: stdinPipe)
    }

    func sendEncodedRequest(_ payload: Data) throws -> Data {
        try stdinPipe.fileHandleForWriting.write(contentsOf: payload)
        return try Self.readLineData(
            from: stdoutPipe.fileHandleForReading,
            buffer: &readBuffer,
            maxBytes: Self.maxLineBytes
        )
    }

    private static func terminate(process: Process, stdinPipe: Pipe) {
        try? stdinPipe.fileHandleForWriting.close()
        if process.isRunning {
            process.terminate()
            process.waitUntilExit()
        }
    }

    private static func readStderrSummary(from stderrPipe: Pipe) -> String {
        let data = stderrPipe.fileHandleForReading.availableData
        guard !data.isEmpty, let text = String(data: data.prefix(2048), encoding: .utf8) else { return "" }
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? "" : " | stderr: \(trimmed)"
    }

    private static func readLineData(from handle: FileHandle, buffer: inout Data, maxBytes: Int) throws -> Data {
        while true {
            if let line = try popLine(from: &buffer, maxBytes: maxBytes) {
                return line
            }
            try appendChunk(from: handle, into: &buffer, maxBytes: maxBytes)
        }
    }

    private static func popLine(from buffer: inout Data, maxBytes: Int) throws -> Data? {
        guard let newline = buffer.firstIndex(of: 0x0a) else { return nil }
        let line = Data(buffer[..<newline])
        buffer.removeSubrange(...newline)
        guard line.count <= maxBytes else { throw BridgeError.responseTooLarge }
        return line
    }

    private static func appendChunk(from handle: FileHandle, into buffer: inout Data, maxBytes: Int) throws {
        guard buffer.count <= maxBytes else { throw BridgeError.responseTooLarge }
        let chunk = handle.availableData
        guard !chunk.isEmpty else { throw BridgeError.processExited }
        buffer.append(chunk)
    }

    private static func resolvePython(repoRoot: URL) -> String {
        if let explicit = ProcessInfo.processInfo.environment["VIP_TEST_PYTHON"], !explicit.isEmpty {
            return explicit
        }
        let repoVenv = repoRoot.appendingPathComponent(".venv/bin/python").path
        if FileManager.default.isExecutableFile(atPath: repoVenv) { return repoVenv }
        return "/usr/bin/python3"
    }
}

final class PersonalCollectionReceiptRoundTripTests: XCTestCase {
    private func repoRoot() -> URL {
        (0..<6).reduce(URL(fileURLWithPath: #filePath)) { url, _ in url.deletingLastPathComponent() }
    }

    private func parseJSON(_ data: Data) throws -> [String: Any] {
        try XCTUnwrap(try JSONSerialization.jsonObject(with: data) as? [String: Any])
    }

    private func createCollection(client: RC03ReceiptHarnessClient, title: String) throws -> String {
        let req = try BridgeRequestContract.encode(
            requestID: "req-col-\(UUID().uuidString)",
            operation: BridgeOperation.collection_create.rawValue,
            arguments: ["title": title]
        )
        let resp = try parseJSON(client.sendEncodedRequest(req))
        XCTAssertEqual(resp["status"] as? String, "OK")
        let result = try XCTUnwrap(resp["result"] as? [String: Any])
        let collection = try XCTUnwrap(result["collection"] as? [String: Any])
        return try XCTUnwrap(collection["collection_id"] as? String)
    }

    private func searchLibrary(
        client: RC03ReceiptHarnessClient,
        libraryID: String,
        query: String
    ) throws -> (reply: ManagedLibraryReply, raw: [String: Any]) {
        let reqID = "req-search-\(UUID().uuidString)"
        let req = try BridgeRequestContract.encode(
            requestID: reqID,
            operation: BridgeOperation.library_search.rawValue,
            arguments: ["library_id": libraryID, "query": query, "top_k": 5]
        )
        let data = try client.sendEncodedRequest(req)
        return (try decodeManagedLibraryReply(data, requestID: reqID), try parseJSON(data))
    }

    private func encodeAddWindow(
        collectionID: String,
        libraryID: String,
        generationID: String,
        hit: ManagedLibraryReply.Hit
    ) throws -> Data {
        let args = personalCollectionAddWindowArguments(
            collectionID: collectionID, libraryID: libraryID, generationID: generationID, hit: hit
        )
        return try BridgeRequestContract.encode(
            requestID: "req-add-\(UUID().uuidString)",
            operation: BridgeOperation.collection_add_window.rawValue,
            arguments: args
        )
    }

    private func cloneHit(_ hit: ManagedLibraryReply.Hit, receipt: String?) -> ManagedLibraryReply.Hit {
        ManagedLibraryReply.Hit(
            occurrence_id: hit.occurrence_id, window_fingerprint: hit.window_fingerprint,
            score: hit.score, stream_index: hit.stream_index,
            start_pts: hit.start_pts, end_pts_exclusive: hit.end_pts_exclusive,
            timebase_num: hit.timebase_num, timebase_den: hit.timebase_den,
            source_revision_id: hit.source_revision_id, relative_path: hit.relative_path,
            search_receipt: receipt
        )
    }

    private func decodeHitOmittingReceipt(from hit: ManagedLibraryReply.Hit) throws -> ManagedLibraryReply.Hit {
        let dict: [String: Any] = [
            "occurrence_id": hit.occurrence_id, "window_fingerprint": hit.window_fingerprint,
            "score": hit.score, "start_pts": hit.start_pts, "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num, "timebase_den": hit.timebase_den,
        ]
        return try JSONDecoder().decode(ManagedLibraryReply.Hit.self, from: JSONSerialization.data(withJSONObject: dict))
    }

    private func assertErrorCode(
        _ responseData: Data,
        expectedCode: String,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws {
        let json = try parseJSON(responseData)
        let result = json["result"] as? [String: Any]
        let code = (json["error_code"] as? String) ?? (result?["error_code"] as? String)
        XCTAssertEqual(json["status"] as? String, "ERROR", file: file, line: line)
        XCTAssertEqual(code, expectedCode, file: file, line: line)
    }

    private func assertUnverified(_ responseData: Data, file: StaticString = #filePath, line: UInt = #line) throws {
        try assertErrorCode(responseData, expectedCode: "COLLECTION_WINDOW_REFERENCE_UNVERIFIED", file: file, line: line)
    }

    private func assertPersistedReference(
        client: RC03ReceiptHarnessClient,
        collectionID: String,
        query: String
    ) throws {
        let listReq = try BridgeRequestContract.encode(
            requestID: "req-list-\(UUID().uuidString)",
            operation: BridgeOperation.collection_list_references.rawValue,
            arguments: ["collection_id": collectionID, "limit": 10, "offset": 0]
        )
        let listResp = try parseJSON(client.sendEncodedRequest(listReq))
        XCTAssertEqual(listResp["status"] as? String, "OK")
        let listResult = try XCTUnwrap(listResp["result"] as? [String: Any])
        let refs = try XCTUnwrap(listResult["references"] as? [[String: Any]])
        XCTAssertEqual(refs.count, 1)
        XCTAssertEqual(refs[0]["original_query"] as? String, query)
    }

    func testCrossLanguageSearchReceiptRoundTripAndSelectionIsolation() throws {
        let client = try RC03ReceiptHarnessClient(repoRoot: repoRoot())
        defer { client.close() }
        let meta = client.metadata
        let collectionID = try createCollection(client: client, title: "Swift Round Trip")
        let query = "golden hour coastline"
        let (reply, rawSearch) = try searchLibrary(client: client, libraryID: meta.library_a, query: query)
        let searchResult = try XCTUnwrap(rawSearch["result"] as? [String: Any])
        let hits = try XCTUnwrap(reply.hits)
        XCTAssertEqual(hits.count, 2)
        let receipt0 = try XCTUnwrap(hits[0].search_receipt)
        let receipt1 = try XCTUnwrap(hits[1].search_receipt)
        XCTAssertTrue(receipt0.hasPrefix("sr-"))
        XCTAssertNotEqual(receipt0, receipt1)

        var state = PersonalDiscoveryState()
        state.selectLibrary(meta.library_a)
        state.setQuery(query)
        let token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: try XCTUnwrap(reply.generation), hits: hits))
        state.selectHit(hits[1].id)
        XCTAssertEqual(state.selectedHitValue?.search_receipt, receipt1)
        state.selectHit(hits[0].id)
        XCTAssertEqual(state.selectedHitValue?.search_receipt, receipt0)

        let encodedSave = try encodeAddWindow(
            collectionID: collectionID, libraryID: meta.library_a,
            generationID: try XCTUnwrap(state.generation), hit: try XCTUnwrap(state.selectedHitValue)
        )
        let serializedArgs = try XCTUnwrap(try parseJSON(encodedSave)["arguments"] as? [String: Any])
        let serializedHit = try XCTUnwrap(serializedArgs["hit"] as? [String: Any])
        XCTAssertEqual(serializedHit["search_receipt"] as? String, receipt0)

        let saveResp = try parseJSON(client.sendEncodedRequest(encodedSave))
        XCTAssertEqual(saveResp["status"] as? String, "OK")
        let reference = try XCTUnwrap((saveResp["result"] as? [String: Any])?["reference"] as? [String: Any])
        let hitKey = try XCTUnwrap(reference["hit_key"] as? [String: Any])
        XCTAssertEqual(reference["original_query"] as? String, query)
        XCTAssertEqual(hitKey["query_id"] as? String, searchResult["query_id"] as? String)
        XCTAssertEqual(hitKey["query_sha256"] as? String, searchResult["query_sha256"] as? String)
        XCTAssertEqual(hitKey["snapshot_sha256"] as? String, meta.generation_a)
        XCTAssertEqual(hitKey["generation_id"] as? String, meta.generation_id_a)
        XCTAssertEqual(hitKey["compatibility_sha256"] as? String, meta.compatibility_sha256_a)
        try assertPersistedReference(client: client, collectionID: collectionID, query: query)
    }

    func testCrossLanguageNegativeControlsOmittedForgedStaleSwappedCrossLibrary() throws {
        let client = try RC03ReceiptHarnessClient(repoRoot: repoRoot())
        defer { client.close() }
        let meta = client.metadata
        let colID = try createCollection(client: client, title: "Swift Negative Controls")
        let hitsQ1 = try XCTUnwrap(try searchLibrary(client: client, libraryID: meta.library_a, query: "first").reply.hits)
        let hitsQ2 = try XCTUnwrap(try searchLibrary(client: client, libraryID: meta.library_a, query: "second").reply.hits)
        let hitsLibB = try XCTUnwrap(try searchLibrary(client: client, libraryID: meta.library_b, query: "other").reply.hits)

        let omittedHit = try decodeHitOmittingReceipt(from: hitsQ2[0])
        XCTAssertNil(omittedHit.search_receipt)
        let omittedBytes = try encodeAddWindow(
            collectionID: colID, libraryID: meta.library_a, generationID: meta.generation_a, hit: omittedHit
        )
        let omittedPayload = try XCTUnwrap((try parseJSON(omittedBytes)["arguments"] as? [String: Any])?["hit"] as? [String: Any])
        XCTAssertNil(omittedPayload["search_receipt"])
        try assertUnverified(client.sendEncodedRequest(omittedBytes))

        let invalidHits: [ManagedLibraryReply.Hit] = [
            cloneHit(hitsQ2[0], receipt: "sr-" + String(repeating: "0", count: 48)),
            hitsQ1[0],
            cloneHit(hitsQ2[0], receipt: hitsQ2[1].search_receipt),
            cloneHit(hitsQ2[0], receipt: hitsLibB[0].search_receipt),
        ]
        for badHit in invalidHits {
            let bytes = try encodeAddWindow(
                collectionID: colID, libraryID: meta.library_a, generationID: meta.generation_a, hit: badHit
            )
            try assertUnverified(client.sendEncodedRequest(bytes))
        }
    }

    func testStaleAsyncSearchResultCannotOverwriteOrBorrowReceipt() throws {
        let client = try RC03ReceiptHarnessClient(repoRoot: repoRoot())
        defer { client.close() }
        let meta = client.metadata

        var state = PersonalDiscoveryState()
        state.selectLibrary(meta.library_a)
        state.setQuery("first async query")
        let token1 = state.beginSearch()
        let hits1 = try XCTUnwrap(try searchLibrary(client: client, libraryID: meta.library_a, query: "first async query").reply.hits)

        state.setQuery("second async query")
        let token2 = state.beginSearch()
        let hits2 = try XCTUnwrap(try searchLibrary(client: client, libraryID: meta.library_a, query: "second async query").reply.hits)

        XCTAssertFalse(state.accept(token1, generation: meta.generation_a, hits: hits1))
        XCTAssertNil(state.selectedHitValue)
        XCTAssertTrue(state.accept(token2, generation: meta.generation_a, hits: hits2))
        XCTAssertEqual(state.selectedHitValue?.search_receipt, hits2[0].search_receipt)
        XCTAssertFalse(state.accept(token1, generation: meta.generation_a, hits: hits1))
        XCTAssertEqual(state.selectedHitValue?.search_receipt, hits2[0].search_receipt)
    }

    func testCrossLanguageLegitimateRepeatedUseAcrossCollectionsAndDuplicateRejection() throws {
        let client = try RC03ReceiptHarnessClient(repoRoot: repoRoot())
        defer { client.close() }
        let meta = client.metadata
        let collectionA = try createCollection(client: client, title: "Swift Repeat A")
        let collectionB = try createCollection(client: client, title: "Swift Repeat B")
        let query = "repeated receipt semantics"
        let (reply, _) = try searchLibrary(client: client, libraryID: meta.library_a, query: query)
        let hits = try XCTUnwrap(reply.hits)

        var state = PersonalDiscoveryState()
        state.selectLibrary(meta.library_a)
        state.setQuery(query)
        let token = state.beginSearch()
        XCTAssertTrue(state.accept(token, generation: try XCTUnwrap(reply.generation), hits: hits))
        let selected = try XCTUnwrap(state.selectedHitValue)
        let generation = try XCTUnwrap(state.generation)

        let saveA1 = try encodeAddWindow(collectionID: collectionA, libraryID: meta.library_a, generationID: generation, hit: selected)
        XCTAssertEqual(try parseJSON(client.sendEncodedRequest(saveA1))["status"] as? String, "OK")

        let saveA2 = try encodeAddWindow(collectionID: collectionA, libraryID: meta.library_a, generationID: generation, hit: selected)
        try assertErrorCode(client.sendEncodedRequest(saveA2), expectedCode: "COLLECTION_WINDOW_REFERENCE_DUPLICATE")

        let saveB = try encodeAddWindow(collectionID: collectionB, libraryID: meta.library_a, generationID: generation, hit: selected)
        XCTAssertEqual(try parseJSON(client.sendEncodedRequest(saveB))["status"] as? String, "OK")
        try assertPersistedReference(client: client, collectionID: collectionA, query: query)
        try assertPersistedReference(client: client, collectionID: collectionB, query: query)
    }
}
