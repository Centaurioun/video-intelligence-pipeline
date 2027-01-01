import Foundation
import SwiftUI

struct PersonalPreviewQueue {
    typealias Hit = ManagedLibraryReply.Hit
    private var pending: [Hit] = []

    mutating func enqueue(_ hit: Hit, running: Task<Void, Never>?) -> Bool {
        // A cancelled request still holds its slot. Keep the new hit while the
        // previous generation drains, without launching two tasks for one ID.
        if let running, !running.isCancelled { return false }
        if let index = pending.firstIndex(where: { $0.id == hit.id }) {
            pending[index] = hit
        } else {
            pending.append(hit)
        }
        return true
    }

    mutating func next(whileRunning active: [String: Task<Void, Never>]) -> Hit? {
        guard let index = pending.firstIndex(where: { active[$0.id] == nil }) else { return nil }
        return pending.remove(at: index)
    }

    mutating func remove(_ id: String) {
        pending.removeAll { $0.id == id }
    }
}

struct PersonalPreviewConsumerToken: Hashable, Sendable {
    let rawValue: UUID

    init(rawValue: UUID = UUID()) {
        self.rawValue = rawValue
    }
}

enum PersonalPreviewRequestTrigger: Equatable, Sendable {
    case appearance
    case evictionRecovery
}

struct PersonalPreviewVisibilityEvent {
    let hit: ManagedLibraryReply.Hit
    let consumer: PersonalPreviewConsumerToken
    let trigger: PersonalPreviewRequestTrigger
}

struct PersonalPreviewHiddenEvent: Equatable, Sendable {
    let hitID: String
    let consumer: PersonalPreviewConsumerToken
}

struct PersonalPreviewObservation: Equatable, Sendable {
    let hitID: String
    let hasCachedImage: Bool
    let state: PersonalPreviewCardState
}

struct PersonalPreviewVisibilityTracker: Equatable, Sendable {
    static let maximumEvictionReloadsPerVisibilitySession = 1

    private var consumersByHitID: [String: Set<PersonalPreviewConsumerToken>] = [:]
    private var evictionReloadCounts: [String: Int] = [:]
    private var suppressedEvictionReloadIDs: Set<String> = []

    var visibleHitIDs: Set<String> {
        Set(consumersByHitID.keys)
    }

    func isVisible(_ hitID: String) -> Bool {
        !(consumersByHitID[hitID]?.isEmpty ?? true)
    }

    func activeConsumerCount(for hitID: String) -> Int {
        consumersByHitID[hitID]?.count ?? 0
    }

    @discardableResult
    mutating func markVisible(hitID: String, consumer: PersonalPreviewConsumerToken) -> Bool {
        consumersByHitID[hitID, default: []].insert(consumer).inserted
    }

    @discardableResult
    mutating func markHidden(hitID: String, consumer: PersonalPreviewConsumerToken) -> Bool {
        guard var consumers = consumersByHitID[hitID] else { return false }
        consumers.remove(consumer)
        if consumers.isEmpty {
            consumersByHitID.removeValue(forKey: hitID)
            evictionReloadCounts.removeValue(forKey: hitID)
            suppressedEvictionReloadIDs.remove(hitID)
            return true
        }
        consumersByHitID[hitID] = consumers
        return false
    }

    mutating func recordCacheEvictions(_ evictedIDs: [String], cachedImageCount: Int) {
        guard cachedImageCount > 0, visibleHitIDs.count > cachedImageCount else { return }
        for evictedID in evictedIDs where isVisible(evictedID) {
            suppressedEvictionReloadIDs.insert(evictedID)
        }
    }

    func canAutoReloadEvictedPreview(for observation: PersonalPreviewObservation) -> Bool {
        let hitID = observation.hitID
        guard !observation.hasCachedImage, observation.state == .notRequested, isVisible(hitID) else { return false }
        guard !suppressedEvictionReloadIDs.contains(hitID) else { return false }
        return (evictionReloadCounts[hitID] ?? 0) < Self.maximumEvictionReloadsPerVisibilitySession
    }

    mutating func recordEvictionReloadAttempt(for hitID: String) {
        evictionReloadCounts[hitID, default: 0] += 1
    }

    mutating func retainOnly(hitIDs: Set<String>) {
        consumersByHitID = consumersByHitID.filter { hitIDs.contains($0.key) && !$0.value.isEmpty }
        evictionReloadCounts.removeAll()
        suppressedEvictionReloadIDs.removeAll()
    }

    mutating func reset() {
        consumersByHitID.removeAll()
        evictionReloadCounts.removeAll()
        suppressedEvictionReloadIDs.removeAll()
    }

    static func shouldTriggerEvictionRecovery(
        activeHitID: String?,
        previous: PersonalPreviewObservation,
        current: PersonalPreviewObservation
    ) -> Bool {
        guard activeHitID == current.hitID, previous.hitID == current.hitID else { return false }
        guard !current.hasCachedImage, current.state == .notRequested else { return false }
        return previous.hasCachedImage || previous.state != .notRequested
    }
}

struct PersonalPreviewLifecycleModifier: ViewModifier {
    let hit: ManagedLibraryReply.Hit
    let hasCachedImage: Bool
    let previewState: PersonalPreviewCardState
    let onVisible: (PersonalPreviewVisibilityEvent) -> Void
    let onHidden: (PersonalPreviewHiddenEvent) -> Void

    @State private var consumerToken = PersonalPreviewConsumerToken()
    @State private var activeHitID: String?

    private var observation: PersonalPreviewObservation {
        PersonalPreviewObservation(
            hitID: hit.id,
            hasCachedImage: hasCachedImage,
            state: previewState
        )
    }

    func body(content: Content) -> some View {
        content
            .onAppear(perform: handleAppear)
            .onChange(of: hit.id) { _, newID in
                handleHitChange(to: newID)
            }
            .onChange(of: observation) { oldValue, newValue in
                handleObservationChange(from: oldValue, to: newValue)
            }
            .onDisappear(perform: handleDisappear)
    }

    private func handleAppear() {
        if let previousID = activeHitID, previousID != hit.id {
            onHidden(PersonalPreviewHiddenEvent(hitID: previousID, consumer: consumerToken))
        }
        activeHitID = hit.id
        onVisible(
            PersonalPreviewVisibilityEvent(
                hit: hit,
                consumer: consumerToken,
                trigger: .appearance
            )
        )
    }

    private func handleHitChange(to newID: String) {
        guard let previousID = activeHitID else { return }
        if previousID != newID {
            onHidden(PersonalPreviewHiddenEvent(hitID: previousID, consumer: consumerToken))
        }
        activeHitID = newID
        onVisible(
            PersonalPreviewVisibilityEvent(
                hit: hit,
                consumer: consumerToken,
                trigger: .appearance
            )
        )
    }

    private func handleObservationChange(
        from oldValue: PersonalPreviewObservation,
        to newValue: PersonalPreviewObservation
    ) {
        guard PersonalPreviewVisibilityTracker.shouldTriggerEvictionRecovery(
            activeHitID: activeHitID,
            previous: oldValue,
            current: newValue
        ) else { return }
        onVisible(
            PersonalPreviewVisibilityEvent(
                hit: hit,
                consumer: consumerToken,
                trigger: .evictionRecovery
            )
        )
    }

    private func handleDisappear() {
        guard let previousID = activeHitID else { return }
        activeHitID = nil
        onHidden(PersonalPreviewHiddenEvent(hitID: previousID, consumer: consumerToken))
    }
}

extension View {
    func personalPreviewLifecycle(
        hit: ManagedLibraryReply.Hit,
        hasCachedImage: Bool,
        previewState: PersonalPreviewCardState,
        onVisible: @escaping (PersonalPreviewVisibilityEvent) -> Void,
        onHidden: @escaping (PersonalPreviewHiddenEvent) -> Void
    ) -> some View {
        modifier(
            PersonalPreviewLifecycleModifier(
                hit: hit,
                hasCachedImage: hasCachedImage,
                previewState: previewState,
                onVisible: onVisible,
                onHidden: onHidden
            )
        )
    }
}
