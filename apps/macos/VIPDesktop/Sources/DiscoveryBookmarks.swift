import Foundation

extension DiscoveryModel {
    func restorePersistedSecurityScopedBookmarks() {
        for slot in SecurityScopedBookmarkSlot.startupSlots {
            restoreBookmark(slot)
        }
        restorePersonalLibraryBookmarks()
    }

    func restorePersonalLibraryBookmarks() {
        for libraryID in bookmarkStore.allPersonalLibraryIDs() {
            let slot = SecurityScopedBookmarkSlot.personalLibrary(libraryID)
            do {
                guard let url = try bookmarkStore.resolveBookmark(for: slot) else {
                    markMissingPersonalLibraryBookmark(slot)
                    continue
                }
                resolvedBookmarkURLs[slot] = url
                slotStates[slot] = bookmarkStore.state(for: slot)
            } catch {
                let state = bookmarkStore.state(for: slot)
                slotStates[slot] = state
                if case .reauthorizationRequired(let reason) = state {
                    enqueueReauthorizationPrompt(slot: slot, message: reason)
                }
            }
        }
    }

    func enqueueReauthorizationPrompt(slot: SecurityScopedBookmarkSlot, message: String) {
        if let index = reauthorizationPromptQueue.firstIndex(where: { $0.slot == slot }) {
            reauthorizationPromptQueue[index] = ReauthorizationPrompt(slot: slot, message: message)
        } else {
            reauthorizationPromptQueue.append(ReauthorizationPrompt(slot: slot, message: message))
        }
    }

    func dismissCurrentReauthorizationPrompt() {
        guard !reauthorizationPromptQueue.isEmpty else { return }
        reauthorizationPromptQueue.removeFirst()
    }

    func completeReauthorizationPrompt(for slot: SecurityScopedBookmarkSlot) {
        reauthorizationPromptQueue.removeAll { $0.slot == slot }
    }

    private func applyResolvedBookmarkURL(_ url: URL, for slot: SecurityScopedBookmarkSlot, onlyIfEmpty: Bool) {
        guard let field = bookmarkField(for: slot) else { return }
        if !onlyIfEmpty || self[keyPath: field].isEmpty {
            self[keyPath: field] = url.path
        }
    }

    @discardableResult
    func presentOpenPanel(
        title: String,
        prompt: String,
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL? = nil,
        showsHiddenFiles: Bool = false
    ) -> URL? {
        openPanelPresenter.selectURL(
            title: title,
            prompt: prompt,
            canChooseFiles: canChooseFiles,
            canChooseDirectories: canChooseDirectories,
            initialDirectory: initialDirectory,
            showsHiddenFiles: showsHiddenFiles
        )
    }

    @discardableResult
    func selectAndAuthorizeSlot(
        _ slot: SecurityScopedBookmarkSlot,
        title: String,
        prompt: String = "Authorize",
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL? = nil,
        showsHiddenFiles: Bool = false
    ) -> URL? {
        guard let url = presentOpenPanel(
            title: title,
            prompt: prompt,
            canChooseFiles: canChooseFiles,
            canChooseDirectories: canChooseDirectories,
            initialDirectory: initialDirectory,
            showsHiddenFiles: showsHiddenFiles
        ) else { return nil }
        return authorizeSelectedSlotURL(url, for: slot)
    }

    @discardableResult
    func authorizeSelectedSlotURL(_ url: URL, for slot: SecurityScopedBookmarkSlot) -> URL? {
        do {
            _ = try bookmarkStore.saveBookmark(for: url, slot: slot)
            resolvedBookmarkURLs[slot] = url
            slotStates[slot] = .authorized(path: url.standardizedFileURL.path)
            completeReauthorizationPrompt(for: slot)
            applyResolvedBookmarkURL(url, for: slot, onlyIfEmpty: false)
            handleStartupSettingsChange()
            status = "Authorized \(slot.displayName): \(url.lastPathComponent)"
            return url
        } catch {
            bookmarkStore.markReauthorizationRequired(
                for: slot,
                reason: "Could not persist access for \(slot.displayName): \(error.localizedDescription)"
            )
            slotStates[slot] = bookmarkStore.state(for: slot)
            enqueueReauthorizationPrompt(
                slot: slot,
                message: "Could not persist access for \(slot.displayName)."
            )
            status = "Could not authorize \(slot.displayName)."
            return nil
        }
    }

    private func restoreBookmark(_ slot: SecurityScopedBookmarkSlot) {
        do {
            guard let url = try bookmarkStore.resolveBookmark(for: slot) else {
                slotStates[slot] = bookmarkStore.state(for: slot)
                return
            }
            resolvedBookmarkURLs[slot] = url
            slotStates[slot] = bookmarkStore.state(for: slot)
            applyResolvedBookmarkURL(url, for: slot, onlyIfEmpty: true)
        } catch {
            recordBookmarkFailure(slot)
        }
    }

    private func bookmarkField(for slot: SecurityScopedBookmarkSlot) -> ReferenceWritableKeyPath<DiscoveryModel, String>? {
        let fields: [SecurityScopedBookmarkSlot: ReferenceWritableKeyPath<DiscoveryModel, String>] = [
            .workspaceRoot: \.workspaceRoot, .manifestFile: \.manifestPath,
            .indexRoot: \.indexRoot, .sourceDirectory: \.allowedInventoryRoot,
            .pythonRuntime: \.pythonPath, .projectRoot: \.projectRoot,
        ]
        return fields[slot]
    }

    private func markMissingPersonalLibraryBookmark(_ slot: SecurityScopedBookmarkSlot) {
        let reason: String
        if case .reauthorizationRequired(let existingReason) = bookmarkStore.state(for: slot) {
            reason = existingReason
        } else {
            reason = "\(slot.displayName) access expired or target moved; reselect via Open Panel."
            bookmarkStore.markReauthorizationRequired(for: slot, reason: reason)
        }
        resolvedBookmarkURLs.removeValue(forKey: slot)
        slotStates[slot] = .reauthorizationRequired(reason: reason)
        enqueueReauthorizationPrompt(slot: slot, message: reason)
    }

    private func recordBookmarkFailure(_ slot: SecurityScopedBookmarkSlot) {
        let state = bookmarkStore.state(for: slot)
        slotStates[slot] = state
        if case .reauthorizationRequired(let reason) = state {
            enqueueReauthorizationPrompt(slot: slot, message: reason)
            status = reason
        }
    }
}
