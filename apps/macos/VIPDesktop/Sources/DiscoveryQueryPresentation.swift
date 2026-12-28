import Foundation

struct DiscoverySubmission: Equatable {
    let id: UUID
    let query: String
    let mode: RetrievalMode
    let contextID: UUID
}

struct DiscoveryQueryPresentation: Equatable {
    private(set) var pending: DiscoverySubmission?
    private(set) var accepted: DiscoverySubmission?

    @discardableResult
    mutating func begin(query: String, mode: RetrievalMode, contextID: UUID) -> DiscoverySubmission? {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            return nil
        }

        let submission = DiscoverySubmission(
            id: UUID(),
            query: query,
            mode: mode,
            contextID: contextID
        )
        pending = submission
        return submission
    }

    @discardableResult
    mutating func accept(token: UUID, mode: RetrievalMode, contextID: UUID) -> Bool {
        guard let submission = pending,
              submission.id == token,
              submission.mode == mode,
              submission.contextID == contextID else {
            return false
        }

        pending = nil
        accepted = submission
        return true
    }

    @discardableResult
    mutating func fail(token: UUID, mode: RetrievalMode, contextID: UUID) -> Bool {
        guard let submission = pending,
              submission.id == token,
              submission.mode == mode,
              submission.contextID == contextID else {
            return false
        }

        pending = nil
        accepted = nil
        return true
    }

    mutating func invalidate() {
        pending = nil
        accepted = nil
    }
}
