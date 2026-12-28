import Foundation

struct DiscoveryHitID: Hashable, Sendable, RawRepresentable {
    let rawValue: String

    init(rawValue: String) {
        self.rawValue = rawValue
    }

    init(_ hit: ManagedLibraryReply.Hit) {
        self.rawValue = hit.id
    }
}

enum ComparisonSlot: String, Equatable, CaseIterable, Identifiable, Sendable {
    case primary
    case secondary

    var id: Self { self }

    var displayLabel: String {
        switch self {
        case .primary: "Slot A"
        case .secondary: "Slot B"
        }
    }

    var shortLabel: String {
        switch self {
        case .primary: "A"
        case .secondary: "B"
        }
    }

    var toggled: ComparisonSlot {
        self == .primary ? .secondary : .primary
    }
}

struct ComparisonPair: Equatable, Sendable {
    var primaryHitID: DiscoveryHitID?
    var secondaryHitID: DiscoveryHitID?
    var activeSlot: ComparisonSlot = .primary

    var activeHitID: DiscoveryHitID? {
        hitID(for: activeSlot)
    }

    var isComplete: Bool {
        primaryHitID != nil && secondaryHitID != nil
    }

    var hasAnyHit: Bool {
        primaryHitID != nil || secondaryHitID != nil
    }

    func hitID(for slot: ComparisonSlot) -> DiscoveryHitID? {
        switch slot {
        case .primary: primaryHitID
        case .secondary: secondaryHitID
        }
    }

    func slot(for hitID: DiscoveryHitID) -> ComparisonSlot? {
        if primaryHitID == hitID { return .primary }
        if secondaryHitID == hitID { return .secondary }
        return nil
    }

    mutating func assign(_ hitID: DiscoveryHitID, to slot: ComparisonSlot) {
        switch slot {
        case .primary: primaryHitID = hitID
        case .secondary: secondaryHitID = hitID
        }
        activeSlot = slot
    }

    mutating func toggleActiveSlot() {
        activeSlot = activeSlot.toggled
    }

    mutating func swapSlots() {
        let previousPrimary = primaryHitID
        primaryHitID = secondaryHitID
        secondaryHitID = previousPrimary
    }

    mutating func clearSlot(_ slot: ComparisonSlot) {
        switch slot {
        case .primary: primaryHitID = nil
        case .secondary: secondaryHitID = nil
        }
    }

    mutating func clear() {
        primaryHitID = nil
        secondaryHitID = nil
        activeSlot = .primary
    }
}

extension PersonalDiscoveryState {
    mutating func assignComparison(_ hit: ManagedLibraryReply.Hit, to slot: ComparisonSlot) {
        guard hits.contains(where: { $0.id == hit.id }) else { return }
        comparison.assign(DiscoveryHitID(hit), to: slot)
        selectHit(hit.id)
    }

    mutating func assignComparisonAuto(_ hit: ManagedLibraryReply.Hit) {
        guard hits.contains(where: { $0.id == hit.id }) else { return }
        let hitID = DiscoveryHitID(hit)
        let target: ComparisonSlot
        if comparison.primaryHitID == nil || comparison.primaryHitID == hitID {
            target = .primary
        } else if comparison.secondaryHitID == nil {
            target = .secondary
        } else {
            target = comparison.activeSlot
        }
        assignComparison(hit, to: target)
    }

    mutating func setActiveComparisonSlot(_ slot: ComparisonSlot) {
        comparison.activeSlot = slot
        if let activeID = comparison.activeHitID {
            selectHit(activeID.rawValue)
        }
    }

    mutating func toggleActiveComparisonSlot() {
        setActiveComparisonSlot(comparison.activeSlot.toggled)
    }

    mutating func swapComparisonSlots() {
        comparison.swapSlots()
        if let activeID = comparison.activeHitID {
            selectHit(activeID.rawValue)
        }
    }

    mutating func clearComparisonSlot(_ slot: ComparisonSlot) {
        comparison.clearSlot(slot)
    }

    mutating func clearComparison() {
        comparison.clear()
    }

    func comparisonHit(for slot: ComparisonSlot) -> ManagedLibraryReply.Hit? {
        guard let id = comparison.hitID(for: slot) else { return nil }
        return hits.first(where: { $0.id == id.rawValue })
    }
}
