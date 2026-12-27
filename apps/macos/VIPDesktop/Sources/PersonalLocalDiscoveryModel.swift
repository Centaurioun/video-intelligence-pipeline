import Foundation
import CryptoKit
import AVKit
import SwiftUI

struct PersonalLocalSearchHit: Decodable, Identifiable, Equatable {
    let rank: Int
    let score: Double
    let generation_id: String
    let revision_id: String
    let row_id: Int
    let expected_ordinal: Int
    let window_fingerprint: String
    let occurrence_id: String
    let source_revision_id: String
    let source_sha256: String
    let stream_index: Int
    let start_pts: Int
    let end_pts_exclusive: Int
    let timebase_num: Int
    let timebase_den: Int
    let processor_receipt: [String: PersonalLocalJSONValue]
    let policy: [String: PersonalLocalJSONValue]
    let evidence_class: String
    let binding_eligible: Bool

    var id: String { "\(generation_id)-\(revision_id)-\(row_id)-\(occurrence_id)" }

    var timingSummary: String {
        "PTS \(start_pts)..<\(end_pts_exclusive) · \(timebase_num)/\(timebase_den) s · stream \(stream_index)"
    }

    var uniqueOccurrenceBinding: PersonalLocalOccurrenceBinding? {
        guard !occurrence_id.isEmpty, !source_revision_id.isEmpty else { return nil }
        return PersonalLocalOccurrenceBinding(occurrence_id: occurrence_id, source_revision_id: source_revision_id)
    }
}

indirect enum PersonalLocalJSONValue: Decodable, Equatable {
    case string(String)
    case integer(Int)
    case number(Double)
    case boolean(Bool)
    case object([String: PersonalLocalJSONValue])
    case array([PersonalLocalJSONValue])
    case null

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if container.decodeNil() { self = .null }
        else if let value = try? container.decode(Bool.self) { self = .boolean(value) }
        else if let value = try? container.decode(Int.self) { self = .integer(value) }
        else if let value = try? container.decode(Double.self) { self = .number(value) }
        else if let value = try? container.decode(String.self) { self = .string(value) }
        else if let value = try? container.decode([String: PersonalLocalJSONValue].self) { self = .object(value) }
        else { self = .array(try container.decode([PersonalLocalJSONValue].self)) }
    }
}

struct PersonalLocalOccurrenceBinding: Equatable {
    let occurrence_id: String
    let source_revision_id: String
}

struct PersonalLocalSearchResponse: Decodable, Equatable {
    let status: String
    let error_code: String?
    let query: String?
    let query_id: String?
    let snapshot_sha256: String?
    let query_sha256: String?
    let compatibility_sha256: String?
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
    let source_pts: Int?
    let stream_start_pts: Int?
    let relative_pts: Int?
    let timebase_num: Int?
    let timebase_den: Int?

    init(
        status: String,
        availability: String?,
        occurrence_id: String?,
        occurrence_identity_state: String?,
        custody_state: String?,
        source_revision_id: String?,
        source_locator: String?,
        playback_identity_continuity: String?,
        error_code: String?,
        source_pts: Int? = nil,
        stream_start_pts: Int? = nil,
        relative_pts: Int? = nil,
        timebase_num: Int? = nil,
        timebase_den: Int? = nil
    ) {
        self.status = status
        self.availability = availability
        self.occurrence_id = occurrence_id
        self.occurrence_identity_state = occurrence_identity_state
        self.custody_state = custody_state
        self.source_revision_id = source_revision_id
        self.source_locator = source_locator
        self.playback_identity_continuity = playback_identity_continuity
        self.error_code = error_code
        self.source_pts = source_pts
        self.stream_start_pts = stream_start_pts
        self.relative_pts = relative_pts
        self.timebase_num = timebase_num
        self.timebase_den = timebase_den
    }
}

@MainActor
protocol PersonalLocalDiscoveryClient {
    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse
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
    let playbackController = PlaybackController()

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
        guard !isWorking else { return }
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
            let response = try await client.searchPersonalLocalLibrary(query: submittedQuery, topK: topK)
            let submittedDigest = SHA256.hash(data: Data(submittedQuery.utf8))
                .map { String(format: "%02x", $0) }.joined()
            if response.status == "OK" || response.status == "NO_MATCH" {
                guard let queryID = response.query_id, !queryID.isEmpty,
                      let snapshot = response.snapshot_sha256, !snapshot.isEmpty,
                      let compatibility = response.compatibility_sha256, !compatibility.isEmpty,
                      response.query_sha256 == submittedDigest else {
                    hits = []
                    status = "Personal Local response did not match the submitted query or snapshot."
                    return
                }
            }
            switch response.status {
            case "OK":
                hits = response.hits
                status = "Found \(hits.count) source-attributed result(s)."
            case "NO_MATCH":
                hits = []
                status = "No matching moments were found."
            case "UNAVAILABLE":
                hits = []
                status = response.error_code ?? "Personal Local session is unavailable."
            case "ERROR":
                hits = []
                status = response.error_code ?? "Personal Local search failed."
            default:
                hits = []
                status = "Unexpected Personal Local response: \(response.status)."
            }
        } catch {
            hits = []
            status = "Personal Local search failed: \(error.localizedDescription)"
        }
    }

    func playOriginalSource(for hit: PersonalLocalSearchHit, using client: PersonalLocalDiscoveryClient) async {
        guard PlaybackController.isBindingEligible(hit.binding_eligible) else {
            playbackController.invalidate()
            player?.pause()
            player = nil
            playbackStatus = "Original playback is unavailable because this hit is not eligible for source binding."
            return
        }
        guard let occurrence = hit.uniqueOccurrenceBinding else {
            playbackController.invalidate()
            player?.pause()
            player = nil
            playbackStatus = "Original playback is unavailable because source identity is ambiguous."
            return
        }
        let owner = PlaybackPresentationOwner.candidate(
            "personal-local:\(occurrence.occurrence_id):\(occurrence.source_revision_id)"
        )
        let token = playbackController.beginPlayback(owner: owner)
        do {
            let response = try await client.playOriginalSource(
                occurrenceID: occurrence.occurrence_id, sourceRevisionID: occurrence.source_revision_id,
            )
            guard playbackController.isCurrent(token: token, owner: owner) else { return }
            guard let url = Self.validatedPlaybackURL(
                from: response, for: occurrence.occurrence_id,
                expectedSourceRevisionID: occurrence.source_revision_id,
            ) else {
                player?.pause()
                player = nil
                playbackStatus = response.error_code ?? "Original source playback unavailable."
                return
            }
            let nextPlayer = AVPlayer(url: url)
            player?.pause()
            player = nextPlayer
            nextPlayer.play()
            playbackStatus = "Original source playback requested from the beginning; awaiting player readiness. PTS is shown as a source locator; playback identity continuity is \(response.playback_identity_continuity ?? "NOT_OBSERVED")."
        } catch {
            guard playbackController.isCurrent(token: token, owner: owner) else { return }
            player?.pause()
            player = nil
            playbackStatus = "Original source playback unavailable: \(error.localizedDescription)"
        }
    }
}
