import Foundation
import AVKit
import SwiftUI

struct PersonalLocalSearchHit: Decodable, Identifiable, Equatable {
    let rank: Int
    let score: Double
    let generation_id: String
    let revision_id: String
    let video_space_id: String
    let vector_row_id: Int
    let expected_ordinal: Int
    let window_fingerprint: String
    let source_sha256: String
    let stream_index: Int
    let start_pts: Int
    let end_pts_exclusive: Int
    let timebase_num: Int
    let timebase_den: Int
    let occurrences: [PersonalLocalOccurrenceBinding]
    let evidence_class: String
    let binding_eligible: Bool
    let playback_state: String

    var id: String { "\(window_fingerprint)-\(rank)" }

    var timingSummary: String {
        "PTS \(start_pts)..<\(end_pts_exclusive) · \(timebase_num)/\(timebase_den) s · stream \(stream_index)"
    }

    var uniqueOccurrenceBinding: PersonalLocalOccurrenceBinding? {
        guard occurrences.count == 1, let occurrence = occurrences.first,
              !occurrence.occurrence_id.isEmpty, !occurrence.source_revision_id.isEmpty else { return nil }
        return occurrence
    }
}

struct PersonalLocalOccurrenceBinding: Decodable, Equatable {
    let occurrence_id: String
    let source_revision_id: String
}

struct PersonalLocalSearchResponse: Decodable, Equatable {
    let status: String
    let error_code: String?
    let query: String?
    let hits: [PersonalLocalSearchHit]
}

struct PersonalLocalPlaybackResponse: Decodable, Equatable {
    let status: String
    let availability: String?
    let occurrence_id: String?
    let occurrence_identity_state: String?
    let custody_state: String?
    let source_revision_id: String?
    let source_locator: String?
    let playback_identity_continuity: String?
    let error_code: String?
}

@MainActor
protocol PersonalLocalDiscoveryClient {
    func searchPersonalLocal(query: String, topK: Int) async throws -> PersonalLocalSearchResponse
    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse
}

@MainActor
final class PersonalLocalDiscoveryModel: ObservableObject {
    @Published var query = ""
    @Published var topK = 10
    @Published private(set) var hits: [PersonalLocalSearchHit] = []
    @Published private(set) var status = "Personal Local session is not connected."
    @Published private(set) var playbackStatus = "Original playback not requested."
    @Published private(set) var player: AVPlayer?

    static func validatedPlaybackURL(
        from response: PersonalLocalPlaybackResponse, for occurrenceID: String,
        expectedSourceRevisionID: String
    ) -> URL? {
        guard response.status == "OK", response.availability == "AVAILABLE",
              response.occurrence_id == occurrenceID,
              response.occurrence_identity_state == "VERIFIED",
              response.custody_state == "PRESERVED",
              response.source_revision_id == expectedSourceRevisionID,
              let locator = response.source_locator, locator.hasPrefix("/") else { return nil }
        return URL(fileURLWithPath: locator)
    }
    @Published private(set) var isWorking = false

    func search(using client: PersonalLocalDiscoveryClient) async {
        let submittedQuery = query
        guard !submittedQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            status = "Enter a search query."
            hits = []
            return
        }
        guard (1...100).contains(topK) else {
            status = "Result limit must be between 1 and 100."
            hits = []
            return
        }
        isWorking = true
        defer { isWorking = false }
        do {
            let response = try await client.searchPersonalLocal(query: submittedQuery, topK: topK)
            hits = response.hits
            switch response.status {
            case "OK": status = "Found \(hits.count) source-attributed result(s)."
            case "NO_MATCH": status = "No matching moments were found."
            case "UNAVAILABLE": status = response.error_code ?? "Personal Local session is unavailable."
            case "ERROR": status = response.error_code ?? "Personal Local search failed."
            default: status = "Unexpected Personal Local response: \(response.status)."
            }
        } catch {
            hits = []
            status = "Personal Local search failed: \(error.localizedDescription)"
        }
    }

    func playOriginalSource(for hit: PersonalLocalSearchHit, using client: PersonalLocalDiscoveryClient) async {
        guard hit.binding_eligible else {
            playbackStatus = "Original playback is unavailable because source binding is not eligible."
            return
        }
        guard let occurrence = hit.uniqueOccurrenceBinding else {
            playbackStatus = "Original playback is unavailable because source identity is ambiguous."
            return
        }
        do {
            let response = try await client.playOriginalSource(
                occurrenceID: occurrence.occurrence_id, sourceRevisionID: occurrence.source_revision_id,
            )
            guard let url = Self.validatedPlaybackURL(
                from: response, for: occurrence.occurrence_id,
                expectedSourceRevisionID: occurrence.source_revision_id,
            ) else {
                player = nil
                playbackStatus = response.error_code ?? "Original source playback unavailable."
                return
            }
            player = AVPlayer(url: url)
            player?.play()
            playbackStatus = "Original source playback requested from the beginning; awaiting player readiness. PTS is shown as a source locator; playback identity continuity is \(response.playback_identity_continuity ?? "NOT_OBSERVED")."
        } catch {
            player = nil
            playbackStatus = "Original source playback unavailable: \(error.localizedDescription)"
        }
    }
}
