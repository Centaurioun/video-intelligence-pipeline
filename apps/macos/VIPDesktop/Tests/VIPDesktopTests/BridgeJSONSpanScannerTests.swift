import XCTest
@testable import VIPDesktop

final class BridgeJSONSpanScannerTests: XCTestCase {
    func testInvalidAndTruncatedValuesAreRejected() {
        let invalid = ["", "[]", "{", "{\"result\":", "{\"result\":}", "{\"result\":\"abc\\",
                       #"{"result":[0,]}"#, #"{"result":true}0"#,
                       #"{"result":{"id":1,"\u0069d":2}}"#]
        for json in invalid {
            var scanner = BridgeJSONSpanScanner(Data(json.utf8))
            XCTAssertThrowsError(try scanner.resultSpan(), json)
        }
    }

    func testResultSpanPreservesNestedStringEscapesAndUTF8() throws {
        let value = #"[{"name":"é\""} ,false,null,3]"#
        let data = Data("{\"other\":1,\"result\": \(value) }".utf8)
        var scanner = BridgeJSONSpanScanner(data)
        let range = try XCTUnwrap(scanner.resultSpan())
        XCTAssertEqual(data[range], Data(value.utf8))
    }
}
