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
    private let accessManager: SecurityScopedAccessManager?
    private let authorizedURLsProvider: () -> [URL]
    private var playbackAccessLease: SecurityScopedAccessLease?

    init(
        accessManager: SecurityScopedAccessManager? = nil,
        authorizedURLsProvider: @escaping () -> [URL] = { [] }
    ) {
        self.accessManager = accessManager
        self.authorizedURLsProvider = authorizedURLsProvider
    }

    func stopPlayback() {
        playbackController.invalidate()
        stopCurrentPlayback()
    }

    private func stopCurrentPlayback() {
        player?.pause()
        player = nil
        playbackAccessLease?.release()
        playbackAccessLease = nil
    }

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
        stopPlayback()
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
        guard !isWorking else { return }
        guard PlaybackController.isBindingEligible(hit.binding_eligible) else {
            stopPlayback()
            playbackStatus = "Original playback is unavailable because this hit is not eligible for source binding."
            return
        }
        guard let occurrence = hit.uniqueOccurrenceBinding else {
            stopPlayback()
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
                stopCurrentPlayback()
                playbackStatus = response.error_code ?? "Original source playback unavailable."
                return
            }
            let nextLease = accessManager?.acquireBestMatchingURL(
                for: url,
                among: authorizedURLsProvider(),
                requireAccess: false
            )
            let nextPlayer = AVPlayer(url: url)
            stopCurrentPlayback()
            playbackAccessLease = nextLease
            player = nextPlayer
            nextPlayer.play()
            playbackStatus = "Original source playback requested from the beginning; awaiting player readiness. PTS is shown as a source locator; playback identity continuity is \(response.playback_identity_continuity ?? "NOT_OBSERVED")."
        } catch {
            guard playbackController.isCurrent(token: token, owner: owner) else { return }
            stopCurrentPlayback()
            playbackStatus = "Original source playback unavailable: \(error.localizedDescription)"
        }
    }
}

struct SearchResponseIdentity {
    let id: String
    let snapshot: String
    let compatibility: String
    let digest: String

    init?(_ response: PersonalLocalSearchResponse, query: String) {
        guard let id = response.query_id, !id.isEmpty,
              let snapshot = response.snapshot_sha256, !snapshot.isEmpty,
              let compatibility = response.compatibility_sha256, !compatibility.isEmpty,
              let digest = response.query_sha256, digest == querySHA256(query),
              response.query == nil || response.query == query else { return nil }
        self.id = id
        self.snapshot = snapshot
        self.compatibility = compatibility
        self.digest = digest
    }
}
