import Foundation

struct PresentedMediaHit: Equatable, Identifiable {
    let key: HitKey
    let sample: MediaSample
    let title: String
    let detail: String
    var id: HitKey { key }
}

enum MediaPresentationMode: String, CaseIterable { case gallery, list, filmstrip, contactSheet }

struct MediaSearchRequest: Equatable {
    let id: UUID
    let query: String
    let contextID: String
    let generation: UInt64
}

enum MediaSearchResult {
    case success([PresentedMediaHit])
    case failure(String)
    case invalid(String)
}

struct MediaHitGroup: Equatable, Identifiable {
    struct Identity: Hashable {
        let occurrenceID: String
        let revisionID: String
        let streamIndex: Int64
    }
    let identity: Identity
    let hits: [PresentedMediaHit]
    var id: Identity { identity }
}

struct MediaAcceptedSnapshot: Equatable {
    let query: String
    let queryID: String?
    let snapshotSHA256: String?
    let contextID: String
    let generation: UInt64
    let hits: [PresentedMediaHit]
}

struct MediaPresentationState: Equatable {
    private(set) var generation: UInt64 = 0
    private(set) var activeSearch: MediaSearchRequest?
    private(set) var snapshot: MediaAcceptedSnapshot?
    private(set) var selectedKey: HitKey?
    private(set) var hoveredKey: HitKey?
    var mode: MediaPresentationMode = .gallery
    private(set) var status = "Enter a query to discover moments."

    var hits: [PresentedMediaHit] { snapshot?.hits ?? [] }
    var selectedHit: PresentedMediaHit? { hits.first { $0.key == selectedKey } }
    var hoveredHit: PresentedMediaHit? { hits.first { $0.key == hoveredKey } }
    var visibleHits: [PresentedMediaHit] { hits }

    var groups: [MediaHitGroup] {
        var order: [MediaHitGroup.Identity] = []
        var buckets: [MediaHitGroup.Identity: [PresentedMediaHit]] = [:]
        for hit in hits {
            let identity = MediaHitGroup.Identity(occurrenceID: hit.key.occurrenceID, revisionID: hit.key.sourceRevisionID, streamIndex: hit.key.streamIndex)
            if buckets[identity] == nil { order.append(identity); buckets[identity] = [] }
            buckets[identity, default: []].append(hit)
        }
        return order.compactMap { key in buckets[key].map { MediaHitGroup(identity: key, hits: $0) } }
    }

    mutating func beginSearch(query: String, contextID: String) -> MediaSearchRequest {
        generation &+= 1
        let request = MediaSearchRequest(id: UUID(), query: query, contextID: contextID, generation: generation)
        activeSearch = request
        status = "Searching…"
        return request
    }

    @discardableResult
    mutating func apply(_ result: MediaSearchResult, for request: MediaSearchRequest) -> Bool {
        guard activeSearch == request, request.generation == generation else { return false }
        activeSearch = nil
        switch result {
        case .failure(let message): status = message
        case .invalid(let message): status = message
        case .success(let hits):
            snapshot = MediaAcceptedSnapshot(query: request.query, queryID: hits.first?.key.queryID, snapshotSHA256: hits.first?.key.snapshotSHA256, contextID: request.contextID, generation: request.generation, hits: hits)
            if !hits.contains(where: { $0.key == selectedKey }) { selectedKey = nil }
            if !hits.contains(where: { $0.key == hoveredKey }) { hoveredKey = nil }
            status = hits.isEmpty ? "No matching moments." : "\(hits.count) moments found."
        }
        return true
    }

    mutating func select(_ key: HitKey?) { selectedKey = key.flatMap { candidate in hits.contains(where: { $0.key == candidate }) ? candidate : nil } }
    mutating func hover(_ key: HitKey?) { hoveredKey = key.flatMap { candidate in hits.contains(where: { $0.key == candidate }) ? candidate : nil } }
    mutating func changeContext(to contextID: String) {
        guard snapshot?.contextID != contextID else { return }
        generation &+= 1
        activeSearch = nil
        status = "Search context changed."
    }
}
