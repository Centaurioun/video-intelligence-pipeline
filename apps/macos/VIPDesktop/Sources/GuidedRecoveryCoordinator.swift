import AppKit
import Foundation
import SwiftUI

enum GuidedRecoveryKind: Equatable, Sendable {
    case bookmarkDenied
    case volumeOffline
}

enum GuidedRecoveryState: Equatable, Sendable {
    case healthy
    case bookmarkDenied
    case volumeOffline
    case relinking
    case verifying
    case failed(String)

    var isBusy: Bool {
        self == .relinking || self == .verifying
    }
}

struct GuidedRecoveryItem: Identifiable, Equatable, Sendable {
    let slot: SecurityScopedBookmarkSlot
    let libraryID: String?
    let displayName: String
    let kind: GuidedRecoveryKind
    let reason: String

    var id: String { slot.storageKey }
}

struct BookmarkFailureReport: Equatable, Sendable {
    let slot: SecurityScopedBookmarkSlot
    let reason: String
    var displayName: String? = nil
}

struct OfflineVolumeReport: Equatable, Sendable {
    let libraryID: String
    let displayName: String
    let reason: String
}

struct PersonalLibraryBookmarkMigration: Equatable, Sendable {
    let fromPath: String
    let libraryID: String
    let url: URL
}

@MainActor
protocol GuidedRecoveryAnnouncing {
    func announce(_ message: String)
}

@MainActor
struct SystemGuidedRecoveryAnnouncer: GuidedRecoveryAnnouncing {
    func announce(_ message: String) {
        let trimmed = message.trimmingCharacters(in: .whitespacesAndNewlines)
        let target: AnyObject? = (NSApp?.mainWindow as AnyObject?) ?? (NSApp as AnyObject?)
        guard !trimmed.isEmpty, let target else { return }
        NSAccessibility.post(
            element: target,
            notification: .announcementRequested,
            userInfo: [
                .announcement: trimmed,
                .priority: NSAccessibilityPriorityLevel.high.rawValue,
            ]
        )
    }
}

struct GuidedRecoveryDependencies {
    typealias ManageLibraryHandler = @MainActor (BridgeOperation, [String: Any]) async throws -> ManagedLibraryReply
    typealias SlotAuthorizedHandler = @MainActor (SecurityScopedBookmarkSlot, URL) -> Void

    let bookmarkStore: SecurityScopedBookmarkStore
    let openPanelPresenter: any OpenPanelPresenting
    let announcer: any GuidedRecoveryAnnouncing
    let manageLibrary: ManageLibraryHandler?

    init(
        bookmarkStore: SecurityScopedBookmarkStore,
        openPanelPresenter: any OpenPanelPresenting,
        announcer: any GuidedRecoveryAnnouncing,
        manageLibrary: ManageLibraryHandler? = nil
    ) {
        self.bookmarkStore = bookmarkStore
        self.openPanelPresenter = openPanelPresenter
        self.announcer = announcer
        self.manageLibrary = manageLibrary
    }
}

@MainActor
final class GuidedRecoveryCoordinator: ObservableObject {
    @Published private(set) var state: GuidedRecoveryState = .healthy
    @Published private(set) var activeItem: GuidedRecoveryItem?
    @Published private(set) var pendingItems: [GuidedRecoveryItem] = []
    @Published var isWizardPresented = false

    private let bookmarkStore: SecurityScopedBookmarkStore
    private let openPanelPresenter: any OpenPanelPresenting
    private let announcer: any GuidedRecoveryAnnouncing
    var manageLibraryHandler: GuidedRecoveryDependencies.ManageLibraryHandler?
    var onSlotAuthorized: GuidedRecoveryDependencies.SlotAuthorizedHandler?
    var onPromptChanged: ((SecurityScopedBookmarkSlot?, String?) -> Void)?

    init(dependencies: GuidedRecoveryDependencies) {
        self.bookmarkStore = dependencies.bookmarkStore
        self.openPanelPresenter = dependencies.openPanelPresenter
        self.announcer = dependencies.announcer
        self.manageLibraryHandler = dependencies.manageLibrary
    }

    var totalPendingCount: Int {
        (activeItem == nil ? 0 : 1) + pendingItems.count
    }

    var remainingAfterActiveCount: Int {
        pendingItems.count
    }

    var activeBookmarkPrompt: (slot: SecurityScopedBookmarkSlot, message: String)? {
        guard let activeItem else { return nil }
        return (activeItem.slot, activeItem.reason)
    }

    func enqueueBookmarkFailure(_ report: BookmarkFailureReport) {
        let libraryID: String?
        if case .personalLibrary(let id) = report.slot {
            libraryID = id
        } else {
            libraryID = nil
        }
        let item = GuidedRecoveryItem(
            slot: report.slot,
            libraryID: libraryID,
            displayName: report.displayName ?? report.slot.displayName,
            kind: .bookmarkDenied,
            reason: report.reason
        )
        enqueueItem(item)
    }

    func reportVolumeOffline(_ report: OfflineVolumeReport) {
        guard !report.libraryID.isEmpty else { return }
        let label = report.displayName.isEmpty
            ? "Personal library (\(report.libraryID))"
            : report.displayName
        let item = GuidedRecoveryItem(
            slot: .personalLibrary(report.libraryID),
            libraryID: report.libraryID,
            displayName: label,
            kind: .volumeOffline,
            reason: report.reason
        )
        enqueueItem(item)
    }

    func reportVolumeAvailable(for targetSlot: SecurityScopedBookmarkSlot) {
        if let active = activeItem, active.slot == targetSlot, active.kind == .volumeOffline {
            advanceQueue()
            return
        }
        pendingItems.removeAll { $0.slot == targetSlot && $0.kind == .volumeOffline }
    }

    func markSlotAuthorized(_ slot: SecurityScopedBookmarkSlot) {
        if activeItem?.slot == slot {
            advanceQueue()
            return
        }
        pendingItems.removeAll { $0.slot == slot }
    }

    func dismissActiveItem() {
        guard !state.isBusy else { return }
        advanceQueue()
    }

    func openWizard() {
        guard activeItem != nil else { return }
        isWizardPresented = true
    }

    func closeWizard() {
        isWizardPresented = false
    }

    @discardableResult
    func migratePersonalLibraryBookmark(
        _ migration: PersonalLibraryBookmarkMigration
    ) throws -> Data {
        let saved = try bookmarkStore.migratePersonalLibraryBookmark(
            fromTemporaryKey: migration.fromPath,
            toLibraryID: migration.libraryID,
            url: migration.url
        )
        markSlotAuthorized(.personalLibrary(migration.fromPath))
        markSlotAuthorized(.personalLibrary(migration.libraryID))
        return saved
    }

    @discardableResult
    func relinkActiveItem(
        isRelinkBlocked: Bool = false,
        onVerified: (@MainActor (String, ManagedLibraryReply) -> Void)? = nil
    ) async -> Bool {
        guard let item = activeItem, !state.isBusy else { return false }
        if isRelinkBlocked {
            let reason = "Cannot relink while an indexing job is active or waiting for reconciliation."
            failRecovery(reason: reason, item: item)
            return false
        }
        guard let chosenURL = presentOpenPanel(for: item) else { return false }
        return await performRelink(item: item, url: chosenURL, onVerified: onVerified)
    }

    @discardableResult
    func relinkSlot(
        _ slot: SecurityScopedBookmarkSlot,
        isRelinkBlocked: Bool = false,
        onVerified: (@MainActor (String, ManagedLibraryReply) -> Void)? = nil
    ) async -> Bool {
        guard !state.isBusy else { return false }
        promoteSlotToActive(slot)
        return await relinkActiveItem(isRelinkBlocked: isRelinkBlocked, onVerified: onVerified)
    }

    private func promoteSlotToActive(_ slot: SecurityScopedBookmarkSlot) {
        if activeItem?.slot == slot { return }
        if let previous = activeItem {
            pendingItems.insert(previous, at: 0)
        }
        if let index = pendingItems.firstIndex(where: { $0.slot == slot }) {
            let existing = pendingItems.remove(at: index)
            activeItem = existing
            state = recoveryState(for: existing.kind)
        } else {
            let libraryID: String?
            if case .personalLibrary(let id) = slot { libraryID = id } else { libraryID = nil }
            let item = GuidedRecoveryItem(
                slot: slot,
                libraryID: libraryID,
                displayName: slot.displayName,
                kind: .bookmarkDenied,
                reason: "\(slot.displayName) access expired or target moved; reselect via Open Panel."
            )
            activeItem = item
            state = .bookmarkDenied
        }
        notifyPromptChanged()
    }

    @discardableResult
    func retryActiveVolume(
        onVerified: (@MainActor (String, ManagedLibraryReply) -> Void)? = nil
    ) async -> Bool {
        guard let item = activeItem, !state.isBusy, item.libraryID != nil else { return false }
        guard let manage = manageLibraryHandler else {
            failRecovery(reason: "Local library bridge is unavailable. Refresh and try again.", item: item)
            return false
        }
        state = .verifying
        announcer.announce("Checking availability for \(item.displayName).")
        return await verifyLibraryAvailability(
            item: item,
            manage: manage,
            onVerified: onVerified
        )
    }

    private func enqueueItem(_ item: GuidedRecoveryItem) {
        if let current = activeItem, current.slot == item.slot {
            activeItem = item
            if !state.isBusy {
                state = recoveryState(for: item.kind)
            }
            notifyPromptChanged()
            return
        }
        if let existingIndex = pendingItems.firstIndex(where: { $0.slot == item.slot }) {
            pendingItems[existingIndex] = item
            return
        }
        if activeItem == nil {
            activeItem = item
            state = recoveryState(for: item.kind)
            notifyPromptChanged()
            announcer.announce(promptArrivalAnnouncement(for: item))
        } else {
            pendingItems.append(item)
        }
    }

    private func performRelink(
        item: GuidedRecoveryItem,
        url: URL,
        onVerified: (@MainActor (String, ManagedLibraryReply) -> Void)?
    ) async -> Bool {
        state = .relinking
        announcer.announce("Starting recovery for \(item.displayName).")
        do {
            _ = try bookmarkStore.saveBookmark(for: url, slot: item.slot)
            onSlotAuthorized?(item.slot, url)
        } catch {
            let reason = "Could not save folder access for \(item.displayName). Choose the folder again."
            bookmarkStore.markReauthorizationRequired(for: item.slot, reason: reason)
            failRecovery(reason: reason, item: item)
            return false
        }

        guard let libraryID = item.libraryID else {
            announcer.announce("Recovery complete for \(item.displayName).")
            advanceQueue()
            return true
        }
        guard let manage = manageLibraryHandler else {
            failRecovery(reason: "Local library bridge is unavailable to relink \(item.displayName).", item: item)
            return false
        }
        do {
            _ = try await manage(.library_relink, ["library_id": libraryID, "path": url.path])
        } catch {
            failRecovery(reason: personalLibraryErrorMessage(error), item: item)
            return false
        }
        state = .verifying
        return await verifyLibraryAvailability(
            item: item,
            manage: manage,
            onVerified: onVerified
        )
    }

    private func verifyLibraryAvailability(
        item: GuidedRecoveryItem,
        manage: GuidedRecoveryDependencies.ManageLibraryHandler,
        onVerified: (@MainActor (String, ManagedLibraryReply) -> Void)?
    ) async -> Bool {
        guard let libraryID = item.libraryID else { return false }
        do {
            let statusReply = try await manage(.library_status, ["library_id": libraryID])
            try statusReply.validateStatus(for: libraryID)
            guard statusReply.availability == "AVAILABLE" else {
                let guidance = "Library \(item.displayName) is still offline. Reconnect the volume or choose Relink folder again."
                failRecovery(reason: guidance, item: item)
                return false
            }
            onVerified?(libraryID, statusReply)
            announcer.announce("Recovery complete for \(item.displayName). Library is now available.")
            advanceQueue()
            return true
        } catch {
            failRecovery(reason: personalLibraryErrorMessage(error), item: item)
            return false
        }
    }

    private func failRecovery(reason: String, item: GuidedRecoveryItem) {
        state = .failed(reason)
        announcer.announce("Recovery failed for \(item.displayName). \(reason)")
    }

    private func advanceQueue() {
        if pendingItems.isEmpty {
            activeItem = nil
            state = .healthy
            isWizardPresented = false
        } else {
            let next = pendingItems.removeFirst()
            activeItem = next
            state = recoveryState(for: next.kind)
            announcer.announce(promptArrivalAnnouncement(for: next))
        }
        notifyPromptChanged()
    }

    private func presentOpenPanel(for item: GuidedRecoveryItem) -> URL? {
        let choosesFiles = item.slot == .manifestFile || item.slot == .mediaPresentationConfig
        let title = item.libraryID != nil
            ? "Relink \(item.displayName)"
            : "Reauthorize \(item.displayName)"
        return openPanelPresenter.selectURL(
            title: title,
            prompt: "Authorize",
            canChooseFiles: choosesFiles,
            canChooseDirectories: !choosesFiles,
            initialDirectory: nil,
            showsHiddenFiles: item.slot == .pythonRuntime
        )
    }

    private func recoveryState(for kind: GuidedRecoveryKind) -> GuidedRecoveryState {
        switch kind {
        case .bookmarkDenied: return .bookmarkDenied
        case .volumeOffline: return .volumeOffline
        }
    }

    private func promptArrivalAnnouncement(for item: GuidedRecoveryItem) -> String {
        switch item.kind {
        case .bookmarkDenied:
            return "Folder access recovery needed for \(item.displayName). \(item.reason)"
        case .volumeOffline:
            return "Volume offline for \(item.displayName). \(item.reason)"
        }
    }

    private func notifyPromptChanged() {
        onPromptChanged?(activeItem?.slot, activeItem?.reason)
    }
}
