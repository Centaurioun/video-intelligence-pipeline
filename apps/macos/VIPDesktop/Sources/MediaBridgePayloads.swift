import Foundation

struct MediaManifestPayload: Decodable {
    let status: String
    let scope: MediaScope
    let samples: [MediaSample]
    let manifest_commitment_sha256: String
    let physical_sample_count: Int?
    let rendition_count: Int?
    let limit: Int?
    let offset: Int?
    let next_offset: Int?
}

struct MediaCatalogItemPayload: Decodable {
    let source_key: SourceKey?
}

struct MediaCatalogPayload: Decodable {
    let status: String
    let items: [MediaCatalogItemPayload]
    let filtered_count: Int
    let offset: Int
    let next_offset: Int?
}

struct MediaImagePayload: Decodable {
    let status: String
    let scope: MediaScope
    let sample: MediaSample
    let manifest_commitment_sha256: String
    let image_bytes_base64: String
    let image_byte_length: Int
}

extension MediaImagePayload {
    func admittedBytes(scope expectedScope: MediaScope, sample expectedSample: MediaSample,
                       commitment: String) -> Data? {
        guard status == "OK", scope == expectedScope, sample == expectedSample,
              manifest_commitment_sha256 == commitment,
              let expectedLength = expectedSample.byteLength,
              let data = Data(base64Encoded: image_bytes_base64),
              Int64(data.count) == expectedLength, image_byte_length == data.count else { return nil }
        return data
    }
}

extension MediaManifestPayload {
    func admittedWindows(in expectedScope: MediaScope) throws -> [MediaSample]? {
        guard status == "OK", scope == expectedScope, limit == 8, offset == 0 else { return nil }
        let windows = samples.filter { ["CARD", "SELECTED"].contains($0.profile) }
        for window in windows { try window.validate(for: expectedScope) }
        return windows
    }
}
