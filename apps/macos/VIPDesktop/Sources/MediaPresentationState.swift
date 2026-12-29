import Foundation

struct PresentedMediaHit: Equatable, Identifiable {
    let key: HitKey
    let sample: MediaSample
    let title: String
    let detail: String
    let rank: Int
    let score: Double

    init(key: HitKey, sample: MediaSample, title: String, detail: String, rank: Int, score: Double) {
        self.key = key
        self.sample = sample
        self.title = title
        self.detail = detail
        self.rank = rank
        self.score = score
    }
    var id: HitKey { key }
}

enum MediaPresentationMode: String, CaseIterable { case gallery, list, filmstrip, contactSheet }
enum MediaResultGrouping: String, CaseIterable { case raw, grouped }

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

struct MediaPresentationProjection: Equatable {
    let displayMode: MediaPresentationMode
    let grouping: MediaResultGrouping
    let rawRankedHits: [PresentedMediaHit]
    let groups: [MediaHitGroup]
    let selectedKey: HitKey?

    init(state: MediaPresentationState) {
        displayMode = state.mode
        grouping = state.grouping
        rawRankedHits = state.visibleHits
        groups = state.grouping == .grouped ? state.groups : []
        selectedKey = state.selectedKey
    }
}

struct MediaAcceptedSnapshot: Equatable {
    let query: String
    let queryID: String
    let querySHA256: String
    let snapshotSHA256: String
    let compatibilitySHA256: String
    let generationID: String
    let contextID: String
    let generation: UInt64
    let hits: [PresentedMediaHit]

    var rankedHits: [PresentedMediaHit] { hits.sorted { $0.rank < $1.rank } }
}

struct MediaPresentationState: Equatable {
    private(set) var generation: UInt64 = 0
    private(set) var activeSearch: MediaSearchRequest?
    private(set) var snapshot: MediaAcceptedSnapshot?
    private(set) var selectedKey: HitKey?
    private(set) var hoveredKey: HitKey?
    var mode: MediaPresentationMode = .gallery
    var grouping: MediaResultGrouping = .raw
    private(set) var status = "Enter a query to discover moments."

    var hits: [PresentedMediaHit] { snapshot?.hits ?? [] }
    var selectedHit: PresentedMediaHit? { hits.first { $0.key == selectedKey } }
    var hoveredHit: PresentedMediaHit? { hits.first { $0.key == hoveredKey } }
    var visibleHits: [PresentedMediaHit] { snapshot?.rankedHits ?? [] }
    var visibleGroups: [MediaHitGroup] { grouping == .grouped ? groups : [] }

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
            guard let first = hits.first else {
                snapshot = nil
                selectedKey = nil
                hoveredKey = nil
                status = "No matching moments."
                return true
            }
            guard hits.allSatisfy({ Self.isValid($0, matching: first.key) }) else {
                status = "Search response identity mismatch."
                return false
            }
            snapshot = MediaAcceptedSnapshot(query: request.query, queryID: first.key.queryID, querySHA256: first.key.querySHA256, snapshotSHA256: first.key.snapshotSHA256, compatibilitySHA256: first.key.compatibilitySHA256, generationID: first.key.generationID, contextID: request.contextID, generation: request.generation, hits: hits)
            if !hits.contains(where: { $0.key == selectedKey }) { selectedKey = nil }
            if !hits.contains(where: { $0.key == hoveredKey }) { hoveredKey = nil }
            status = "\(hits.count) moments found."
        }
        return true
    }

    private static func isValid(_ hit: PresentedMediaHit, matching key: HitKey) -> Bool {
        guard hit.rank > 0, hit.score.isFinite else { return false }
        return hit.key.queryID == key.queryID
            && hit.key.querySHA256 == key.querySHA256
            && hit.key.snapshotSHA256 == key.snapshotSHA256
            && hit.key.compatibilitySHA256 == key.compatibilitySHA256
            && hit.key.generationID == key.generationID
    }

    mutating func select(_ key: HitKey?) { selectedKey = key.flatMap { candidate in hits.contains(where: { $0.key == candidate }) ? candidate : nil } }
    mutating func hover(_ key: HitKey?) { hoveredKey = key.flatMap { candidate in hits.contains(where: { $0.key == candidate }) ? candidate : nil } }
    mutating func changeContext(to contextID: String) {
        guard (snapshot?.contextID ?? activeSearch?.contextID) != contextID else { return }
        generation &+= 1
        activeSearch = nil
        status = "Search context changed."
    }
}
