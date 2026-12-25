import Foundation

enum MediaPresentationLimits {
    static let maximumBytes: Int64 = 40_960
    static let maximumPixels: Int64 = 1_000_000
}

private struct DynamicCodingKey: CodingKey {
    let stringValue: String
    let intValue: Int? = nil
    init?(stringValue: String) { self.stringValue = stringValue }
    init?(intValue: Int) { return nil }
}

private func requireExactKeys(_ decoder: Decoder, _ keys: Set<String>) throws {
    let container = try decoder.container(keyedBy: DynamicCodingKey.self)
    guard Set(container.allKeys.map(\.stringValue)) == keys else {
        throw DecodingError.dataCorrupted(.init(codingPath: container.codingPath, debugDescription: "Unexpected or missing media contract fields"))
    }
}

private func validText(_ value: String, _ name: String, maximum: Int = 256) throws -> String {
    guard !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, value.count <= maximum, !value.contains("\0") else {
        throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid \(name)"))
    }
    return value
}

private func validDigest(_ value: String) throws -> String {
    guard value.count == 64, value.allSatisfy({ ("0"..."9").contains(String($0)) || ("a"..."f").contains(String($0)) }) else {
        throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid SHA-256"))
    }
    return value
}

// Foundation's direct Int64 decode may round a high-precision fractional token.
// Decode through Decimal and accept only an exactly integral in-range value.
// Decimal itself has finite precision/range; raw-token validation for values
// outside that supported domain belongs to the existing Bridge transport edge.
private func exactInt64<Key: CodingKey>(_ container: KeyedDecodingContainer<Key>, forKey key: Key) throws -> Int64 {
    let value = try container.decode(Decimal.self, forKey: key)
    var original = value
    var normalized = value
    var integral = Decimal()
    var minimum = Decimal(Int64.min)
    var maximum = Decimal(Int64.max)
    NSDecimalRound(&integral, &normalized, 0, .plain)
    guard NSDecimalCompare(&original, &integral) == .orderedSame,
          NSDecimalCompare(&integral, &minimum) != .orderedAscending,
          NSDecimalCompare(&integral, &maximum) != .orderedDescending else {
        throw DecodingError.dataCorruptedError(forKey: key, in: container, debugDescription: "Expected an exact signed Int64")
    }
    let result = NSDecimalNumber(decimal: integral).int64Value
    guard Decimal(result) == integral else {
        throw DecodingError.dataCorruptedError(forKey: key, in: container, debugDescription: "Expected an exact signed Int64")
    }
    return result
}

private func optionalExactInt64<Key: CodingKey>(_ container: KeyedDecodingContainer<Key>, forKey key: Key) throws -> Int64? {
    guard container.contains(key), try !container.decodeNil(forKey: key) else { return nil }
    return try exactInt64(container, forKey: key)
}

struct SourceKey: Codable, Equatable, Hashable {
    let catalogSHA256: String
    let occurrenceID: String
    let sourceRevisionID: String
    let sourceSHA256: String
    let streamIndex: Int64

    enum CodingKeys: String, CodingKey, CaseIterable {
        case catalogSHA256 = "catalog_sha256", occurrenceID = "occurrence_id", sourceRevisionID = "source_revision_id", sourceSHA256 = "source_sha256", streamIndex = "stream_index"
    }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try requireExactKeys(decoder, Set(CodingKeys.allCases.map(\.stringValue)))
        catalogSHA256 = try validDigest(c.decode(String.self, forKey: .catalogSHA256))
        occurrenceID = try validText(c.decode(String.self, forKey: .occurrenceID), "occurrence_id")
        sourceRevisionID = try validText(c.decode(String.self, forKey: .sourceRevisionID), "source_revision_id")
        sourceSHA256 = try validDigest(c.decode(String.self, forKey: .sourceSHA256))
        streamIndex = try exactInt64(c, forKey: .streamIndex)
        guard streamIndex >= 0 else { throw DecodingError.dataCorruptedError(forKey: .streamIndex, in: c, debugDescription: "Negative stream index") }
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(catalogSHA256, forKey: .catalogSHA256); try c.encode(occurrenceID, forKey: .occurrenceID)
        try c.encode(sourceRevisionID, forKey: .sourceRevisionID); try c.encode(sourceSHA256, forKey: .sourceSHA256); try c.encode(streamIndex, forKey: .streamIndex)
    }
}

struct HitKey: Codable, Equatable, Hashable {
    let queryID: String; let querySHA256: String; let snapshotSHA256: String; let compatibilitySHA256: String
    let generationID: String; let revisionID: String; let rowID: Int64; let expectedOrdinal: Int64
    let windowFingerprint: String; let occurrenceID: String; let sourceRevisionID: String; let sourceSHA256: String
    var streamIndex: Int64; let startPTS: Int64; let endPTSExclusive: Int64; let timebaseNum: Int64; let timebaseDen: Int64
    enum CodingKeys: String, CodingKey, CaseIterable {
        case queryID = "query_id", querySHA256 = "query_sha256", snapshotSHA256 = "snapshot_sha256", compatibilitySHA256 = "compatibility_sha256", generationID = "generation_id", revisionID = "revision_id", rowID = "row_id", expectedOrdinal = "expected_ordinal", windowFingerprint = "window_fingerprint", occurrenceID = "occurrence_id", sourceRevisionID = "source_revision_id", sourceSHA256 = "source_sha256", streamIndex = "stream_index", startPTS = "start_pts", endPTSExclusive = "end_pts_exclusive", timebaseNum = "timebase_num", timebaseDen = "timebase_den"
    }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self); try requireExactKeys(decoder, Set(CodingKeys.allCases.map(\.stringValue)))
        queryID = try validText(c.decode(String.self, forKey: .queryID), "query_id"); querySHA256 = try validDigest(c.decode(String.self, forKey: .querySHA256))
        snapshotSHA256 = try validDigest(c.decode(String.self, forKey: .snapshotSHA256)); compatibilitySHA256 = try validDigest(c.decode(String.self, forKey: .compatibilitySHA256))
        generationID = try validText(c.decode(String.self, forKey: .generationID), "generation_id"); revisionID = try validText(c.decode(String.self, forKey: .revisionID), "revision_id")
        rowID = try exactInt64(c, forKey: .rowID); expectedOrdinal = try exactInt64(c, forKey: .expectedOrdinal)
        windowFingerprint = try validDigest(c.decode(String.self, forKey: .windowFingerprint)); occurrenceID = try validText(c.decode(String.self, forKey: .occurrenceID), "occurrence_id")
        sourceRevisionID = try validText(c.decode(String.self, forKey: .sourceRevisionID), "source_revision_id"); sourceSHA256 = try validDigest(c.decode(String.self, forKey: .sourceSHA256))
        streamIndex = try exactInt64(c, forKey: .streamIndex); startPTS = try exactInt64(c, forKey: .startPTS); endPTSExclusive = try exactInt64(c, forKey: .endPTSExclusive)
        timebaseNum = try exactInt64(c, forKey: .timebaseNum); timebaseDen = try exactInt64(c, forKey: .timebaseDen)
        guard rowID >= 0, expectedOrdinal >= 0, streamIndex >= 0, endPTSExclusive > startPTS, timebaseNum > 0, timebaseDen > 0 else { throw DecodingError.dataCorrupted(.init(codingPath: c.codingPath, debugDescription: "Invalid window identity")) }
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(queryID, forKey: .queryID); try c.encode(querySHA256, forKey: .querySHA256); try c.encode(snapshotSHA256, forKey: .snapshotSHA256); try c.encode(compatibilitySHA256, forKey: .compatibilitySHA256); try c.encode(generationID, forKey: .generationID); try c.encode(revisionID, forKey: .revisionID); try c.encode(rowID, forKey: .rowID); try c.encode(expectedOrdinal, forKey: .expectedOrdinal); try c.encode(windowFingerprint, forKey: .windowFingerprint); try c.encode(occurrenceID, forKey: .occurrenceID); try c.encode(sourceRevisionID, forKey: .sourceRevisionID); try c.encode(sourceSHA256, forKey: .sourceSHA256); try c.encode(streamIndex, forKey: .streamIndex); try c.encode(startPTS, forKey: .startPTS); try c.encode(endPTSExclusive, forKey: .endPTSExclusive); try c.encode(timebaseNum, forKey: .timebaseNum); try c.encode(timebaseDen, forKey: .timebaseDen)
    }
}

enum MediaScopeKind: String, Codable { case source = "SOURCE", window = "WINDOW", retainedWindow = "RETAINED_WINDOW" }
enum MediaScope: Codable, Equatable, Hashable {
    case source(SourceKey), window(HitKey), retainedWindow(String)
    var kind: MediaScopeKind { switch self { case .source: .source; case .window: .window; case .retainedWindow: .retainedWindow } }
    enum Keys: String, CodingKey, CaseIterable { case kind, source, hit, selectionID = "selection_id" }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Keys.self); let kind = try c.decode(MediaScopeKind.self, forKey: .kind)
        switch kind {
        case .source: try requireExactKeys(decoder, ["kind", "source"]); self = .source(try c.decode(SourceKey.self, forKey: .source))
        case .window: try requireExactKeys(decoder, ["kind", "hit"]); self = .window(try c.decode(HitKey.self, forKey: .hit))
        case .retainedWindow: try requireExactKeys(decoder, ["kind", "selection_id"]); self = .retainedWindow(try validText(c.decode(String.self, forKey: .selectionID), "selection_id"))
        }
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Keys.self)
        switch self { case .source(let v): try c.encode(MediaScopeKind.source, forKey: .kind); try c.encode(v, forKey: .source); case .window(let v): try c.encode(MediaScopeKind.window, forKey: .kind); try c.encode(v, forKey: .hit); case .retainedWindow(let v): try c.encode(MediaScopeKind.retainedWindow, forKey: .kind); try c.encode(v, forKey: .selectionID) }
    }
}

enum MediaState: String, Codable { case ready = "READY", pending = "PENDING", missing = "MISSING", evicted = "EVICTED", stale = "STALE", corrupt = "CORRUPT", withheld = "WITHHELD", unavailable = "UNAVAILABLE" }
struct MediaSample: Codable, Equatable, Hashable {
    let sampleID: String; let pts: Int64; let timebaseNum: Int64; let timebaseDen: Int64; let timingBasis: String
    let requestedPosition: [String: JSONValue]?; let mediaState: MediaState; let derivativeID: String?; let profile: String
    let artifactSHA256: String?; let mime: String?; let byteLength: Int64?; let width: Int64?; let height: Int64?; let parentCommitmentSHA256: String
    enum CodingKeys: String, CodingKey, CaseIterable { case sampleID = "sample_id", pts, timebaseNum = "timebase_num", timebaseDen = "timebase_den", timingBasis = "timing_basis", requestedPosition = "requested_position", mediaState = "media_state", derivativeID = "derivative_id", profile, artifactSHA256 = "artifact_sha256", mime, byteLength = "byte_length", width, height, parentCommitmentSHA256 = "parent_commitment_sha256" }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self); try requireExactKeys(decoder, Set(CodingKeys.allCases.map(\.stringValue)))
        sampleID = try validText(c.decode(String.self, forKey: .sampleID), "sample_id"); pts = try exactInt64(c, forKey: .pts)
        timebaseNum = try exactInt64(c, forKey: .timebaseNum); timebaseDen = try exactInt64(c, forKey: .timebaseDen)
        timingBasis = try c.decode(String.self, forKey: .timingBasis); requestedPosition = try c.decodeIfPresent([String: JSONValue].self, forKey: .requestedPosition)
        mediaState = try c.decode(MediaState.self, forKey: .mediaState); derivativeID = try c.decodeIfPresent(String.self, forKey: .derivativeID); profile = try validText(c.decode(String.self, forKey: .profile), "profile")
        artifactSHA256 = try c.decodeIfPresent(String.self, forKey: .artifactSHA256); mime = try c.decodeIfPresent(String.self, forKey: .mime); byteLength = try optionalExactInt64(c, forKey: .byteLength); width = try optionalExactInt64(c, forKey: .width); height = try optionalExactInt64(c, forKey: .height); parentCommitmentSHA256 = try validDigest(c.decode(String.self, forKey: .parentCommitmentSHA256))
        guard timebaseNum > 0, timebaseDen > 0,
              (timingBasis == "SOURCE_NATIVE_PTS"
               || (timingBasis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" && requestedPosition != nil)) else { throw DecodingError.dataCorrupted(.init(codingPath: c.codingPath, debugDescription: "Invalid media timing")) }
        let ready = mediaState == .ready; let hasPayload = derivativeID != nil && artifactSHA256 != nil && mime != nil && byteLength != nil && width != nil && height != nil
        guard ready == hasPayload, (ready || (derivativeID == nil && artifactSHA256 == nil && mime == nil && byteLength == nil && width == nil && height == nil)), ["CARD", "SELECTED"].contains(profile), (mime == nil || ["image/png", "image/jpeg"].contains(mime!)) else { throw DecodingError.dataCorrupted(.init(codingPath: c.codingPath, debugDescription: "Invalid ready media metadata")) }
        if let requestedPosition, try JSONEncoder().encode(requestedPosition).count > 1024 { throw DecodingError.dataCorrupted(.init(codingPath: c.codingPath, debugDescription: "Requested position too large")) }
        if ready { guard let bytes = byteLength, let w = width, let h = height, bytes > 0 && bytes <= MediaPresentationLimits.maximumBytes && w > 0 && h > 0 && w <= MediaPresentationLimits.maximumPixels / h else { throw DecodingError.dataCorrupted(.init(codingPath: c.codingPath, debugDescription: "Media limits exceeded")) }; _ = try validDigest(artifactSHA256!) }
    }
    func encode(to encoder: Encoder) throws { var c = encoder.container(keyedBy: CodingKeys.self); try c.encode(sampleID, forKey: .sampleID); try c.encode(pts, forKey: .pts); try c.encode(timebaseNum, forKey: .timebaseNum); try c.encode(timebaseDen, forKey: .timebaseDen); try c.encode(timingBasis, forKey: .timingBasis); if let requestedPosition { try c.encode(requestedPosition, forKey: .requestedPosition) } else { try c.encodeNil(forKey: .requestedPosition) }; try c.encode(mediaState, forKey: .mediaState); if let derivativeID { try c.encode(derivativeID, forKey: .derivativeID) } else { try c.encodeNil(forKey: .derivativeID) }; try c.encode(profile, forKey: .profile); if let artifactSHA256 { try c.encode(artifactSHA256, forKey: .artifactSHA256) } else { try c.encodeNil(forKey: .artifactSHA256) }; if let mime { try c.encode(mime, forKey: .mime) } else { try c.encodeNil(forKey: .mime) }; if let byteLength { try c.encode(byteLength, forKey: .byteLength) } else { try c.encodeNil(forKey: .byteLength) }; if let width { try c.encode(width, forKey: .width) } else { try c.encodeNil(forKey: .width) }; if let height { try c.encode(height, forKey: .height) } else { try c.encodeNil(forKey: .height) }; try c.encode(parentCommitmentSHA256, forKey: .parentCommitmentSHA256) }
    func validate(for scope: MediaScope) throws {
        switch scope {
        case .retainedWindow:
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Retained window requires T9"))
        case .window(let hit):
            guard timingBasis == "SOURCE_NATIVE_PTS" else {
                throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid media timing"))
            }
            guard hit.timebaseNum == timebaseNum && hit.timebaseDen == timebaseDen else {
                throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Sample timebase mismatch"))
            }
            guard hit.startPTS <= pts && pts < hit.endPTSExclusive else {
                throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Sample outside window"))
            }
        case .source:
            guard timingBasis == "SOURCE_NATIVE_PTS" else {
                throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid media timing"))
            }
        }
    }
}

enum JSONValue: Codable, Equatable, Hashable { case string(String), integer(Int64), number(Decimal), bool(Bool), object([String: JSONValue]), array([JSONValue]), null
    init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if c.decodeNil() { self = .null }
        else if let b = try? c.decode(Bool.self) { self = .bool(b) }
        else if let n = try? c.decode(Decimal.self) {
            var original = n
            var normalized = n
            var integral = Decimal()
            var minimum = Decimal(Int64.min)
            var maximum = Decimal(Int64.max)
            NSDecimalRound(&integral, &normalized, 0, .plain)
            if NSDecimalCompare(&original, &integral) == .orderedSame {
                guard NSDecimalCompare(&integral, &minimum) != .orderedAscending,
                      NSDecimalCompare(&integral, &maximum) != .orderedDescending else {
                    throw DecodingError.dataCorruptedError(in: c, debugDescription: "Requested position integer outside signed Int64")
                }
                let integer = NSDecimalNumber(decimal: integral).int64Value
                guard Decimal(integer) == integral else {
                    throw DecodingError.dataCorruptedError(in: c, debugDescription: "Requested position integer cannot be represented exactly")
                }
                self = .integer(integer)
            } else {
                // Match Python's bounded fractional-number domain: retain a
                // Decimal only when the existing Float64 JSON projection
                // reconstructs the same decimal value.
                let projected = NSDecimalNumber(decimal: n).doubleValue
                guard projected.isFinite else {
                    throw DecodingError.dataCorruptedError(in: c, debugDescription: "Requested position fraction is outside the supported numeric range")
                }
                let projectedData = try JSONEncoder().encode(projected)
                let reconstructed = try JSONDecoder().decode(Decimal.self, from: projectedData)
                var originalFraction = n
                var reconstructedFraction = reconstructed
                guard NSDecimalCompare(&originalFraction, &reconstructedFraction) == .orderedSame else {
                    throw DecodingError.dataCorruptedError(in: c, debugDescription: "Requested position fraction loses value through JSON serialization")
                }
                self = .number(n)
            }
        }
        else if let s = try? c.decode(String.self) { self = .string(s) }
        else if let a = try? c.decode([JSONValue].self) { self = .array(a) }
        else { self = .object(try c.decode([String: JSONValue].self)) }
    }
    func encode(to encoder: Encoder) throws { var c = encoder.singleValueContainer(); switch self { case .string(let v): try c.encode(v); case .integer(let v): try c.encode(v); case .number(let v): try c.encode(v); case .bool(let v): try c.encode(v); case .object(let v): try c.encode(v); case .array(let v): try c.encode(v); case .null: try c.encodeNil() } }
}
