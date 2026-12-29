import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

final class ActiveSecurityScopedLeases: @unchecked Sendable {
    private let lock = NSLock()
    private var bridgeLease: SecurityScopedAccessLease?
    private var playbackLease: SecurityScopedAccessLease?

    func replaceBridgeLease(_ next: SecurityScopedAccessLease?) {
        lock.lock()
        let previous = bridgeLease
        bridgeLease = next
        lock.unlock()
        previous?.release()
    }

    func replacePlaybackLease(_ next: SecurityScopedAccessLease?) {
        lock.lock()
        let previous = playbackLease
        if previous === next {
            lock.unlock()
            return
        }
        playbackLease = next
        lock.unlock()
        previous?.release()
    }

    func releaseAll() {
        lock.lock()
        let prevBridge = bridgeLease
        let prevPlayback = playbackLease
        bridgeLease = nil
        playbackLease = nil
        lock.unlock()
        prevPlayback?.release()
        prevBridge?.release()
    }
}

struct RawMediaEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let result: JSONValue?
}

struct MediaAckPayload: Decodable {
    let status: String
    let query_id: String?
    let accepted_hit_count: Int?
}

enum PersonalPreviewImageResult {
    case available(NSImage)
    case unavailable
    case failed(String)
}

final class BridgeRequestArgumentsBox: @unchecked Sendable {
    let arguments: [String: Any]
    init(_ arguments: [String: Any]) { self.arguments = arguments }
}

enum DiscoveryResultOrigin: Equatable {
    case submittedQuery(DiscoverySubmission)
    case similarity(mode: String)
}

enum CachedPreviewByteAdmission {
    static let maximumBytes = 40 * 1024

    static func admittedData(_ encoded: String?) -> Data? {
        guard let encoded,
              let bytes = Data(base64Encoded: encoded),
              bytes.count <= maximumBytes else { return nil }
        return bytes
    }

    static func decodedImage(_ encoded: String?) -> NSImage? {
        guard let bytes = admittedData(encoded) else { return nil }
        return NSImage(data: bytes)
    }
}

struct MediaStatusBridgeEnvelope: Decodable {
    let status: String
    let error_code: String?
    let result: MediaStatusBridgeResult?
}

struct MediaStatusBridgeResult: Decodable {
    let status: String
    let error_code: String?
    let declared_count: Int?
    let presence_counts: [String: Int]?
    let index_counts: [String: Int]?
    let preview_counts: [String: Int]?
    let scope: MediaStatusScope?
    let coverage_state: String?
    let operation_eligibility: [String: String]?
}

struct MediaStatusScope: Decodable {
    let basis: String
    let declared_entry_count: Int
    let archive_coverage_state: String
}

enum WorkspaceSection: String, CaseIterable, Identifiable {
    case search = "AI Search", library = "Video Library", collections = "Collections"
    case indexManager = "Index Manager", settings = "Settings"
    var id: String { rawValue }
    var symbol: String {
        switch self {
        case .search: "sparkle.magnifyingglass"
        case .library: "film.stack"
        case .collections: "rectangle.stack"
        case .indexManager: "externaldrive"
        case .settings: "gearshape"
        }
    }
}

enum DiscoverSearchMode: String, CaseIterable, Identifiable {
    case workspace = "Workspace"
    case personalLocal = "Personal Local"

    var id: String { rawValue }
}

struct PersonalLocalSearchAcceptance: Equatable {
    let query: String
    let queryID: String
    let snapshotSHA256: String
    let compatibilitySHA256: String
    let querySHA256: String
    let topK: Int
    let hitCount: Int
    let requestID: String?
    let startupContextID: UUID
    let configuration: PersonalLocalLibrarySearchStartupConfiguration
}
