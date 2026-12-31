struct PersonalPreviewVisibilityCounts: Equatable, Sendable {
    private(set) var counts: [String: Int] = [:]

    var activeIDs: Set<String> {
        Set(counts.keys)
    }

    func count(for id: String) -> Int {
        counts[id, default: 0]
    }

    func isVisible(_ id: String) -> Bool {
        counts[id, default: 0] > 0
    }

    @discardableResult
    mutating func increment(_ id: String) -> Int {
        let next = counts[id, default: 0] + 1
        counts[id] = next
        return next
    }

    @discardableResult
    mutating func decrement(_ id: String) -> Bool {
        let current = counts[id, default: 0]
        if current <= 1 {
            counts.removeValue(forKey: id)
            return true
        }
        counts[id] = current - 1
        return false
    }

    mutating func reset() {
        counts.removeAll()
    }
}
