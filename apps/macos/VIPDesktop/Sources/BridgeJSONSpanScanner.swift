import Foundation

private enum BridgeJSONValidationError: Error {
    case duplicateKey
    case malformed
}

struct BridgeJSONSpanScanner {
    private static let maximumNestingDepth = 64
    private let bytes: [UInt8]
    private var index = 0

    init(_ data: Data) { bytes = Array(data) }

    mutating func resultSpan(required: Bool = true) throws -> Range<Int>? {
        skipWhitespace()
        let span = try object(capturingResult: true, depth: 0).result
        skipWhitespace()
        guard index == bytes.count else { throw BridgeJSONValidationError.malformed }
        if required && span == nil { throw BridgeJSONValidationError.malformed }
        return span
    }

    private var peek: UInt8? { index < bytes.count ? bytes[index] : nil }

    private static let whitespace: [UInt8] = [0x20, 0x09, 0x0a, 0x0d]
    private static let scalarDelimiters = whitespace + [0x2c, 0x5d, 0x7d]

    private mutating func skipWhitespace() {
        while let byte = peek, Self.whitespace.contains(byte) { index += 1 }
    }

    private mutating func object(capturingResult: Bool = false, depth: Int) throws -> (end: Int, result: Range<Int>?) {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        try expect(0x7b)
        skipWhitespace()
        var keys = Set<String>()
        var resultSpan: Range<Int>?
        if consume(0x7d) { return (index, nil) }
        while true {
            let key = try uniqueKey(in: &keys)
            let start = index
            let end = try value(depth: depth + 1)
            if capturingResult && key == "result" { resultSpan = start..<end }
            skipWhitespace()
            if consume(0x7d) { return (index, resultSpan) }
            try expect(0x2c)
        }
    }

    private mutating func uniqueKey(in keys: inout Set<String>) throws -> String {
        skipWhitespace()
        let keyBytes = try stringToken()
        let key = try JSONDecoder().decode(String.self, from: Data(keyBytes))
        guard keys.insert(key).inserted else { throw BridgeJSONValidationError.duplicateKey }
        skipWhitespace()
        try expect(0x3a)
        skipWhitespace()
        return key
    }

    private mutating func array(depth: Int) throws -> Int {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        try expect(0x5b)
        skipWhitespace()
        if consume(0x5d) { return index }
        while true {
            _ = try value(depth: depth + 1)
            skipWhitespace()
            if consume(0x5d) { return index }
            try expect(0x2c)
        }
    }

    private mutating func value(depth: Int) throws -> Int {
        skipWhitespace()
        switch peek {
        case 0x7b: return try object(depth: depth).end
        case 0x5b: return try array(depth: depth)
        case 0x22: _ = try stringToken(); return index
        default:
            let start = index
            while let byte = peek, !Self.scalarDelimiters.contains(byte) { index += 1 }
            guard (try? JSONDecoder().decode(PersonalLocalJSONValue.self, from: Data(bytes[start..<index]))) != nil else {
                throw BridgeJSONValidationError.malformed
            }
            return index
        }
    }

    private mutating func stringToken() throws -> [UInt8] {
        let start = index
        try expect(0x22)
        while let byte = peek {
            index += 1
            switch byte {
            case 0x5c:
                index += 1 // An incomplete escape falls through to the malformed-string error.
            case 0x22:
                return Array(bytes[start..<index])
            case 0..<0x20: throw BridgeJSONValidationError.malformed
            default: continue
            }
        }
        throw BridgeJSONValidationError.malformed
    }

    private mutating func expect(_ byte: UInt8) throws {
        guard consume(byte) else { throw BridgeJSONValidationError.malformed }
    }

    private mutating func consume(_ byte: UInt8) -> Bool {
        guard peek == byte else { return false }
        index += 1
        return true
    }
}
