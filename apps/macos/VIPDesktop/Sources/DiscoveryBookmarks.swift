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
            // Older versions persisted an in-progress folder selection as an ID.
            guard !slot.isTemporaryLibrarySlot else {
                removePersonalLibraryBookmark(forKey: libraryID)
                continue
            }
            do {
                guard let url = try bookmarkStore.resolveBookmark(for: slot) else {
                    // Older releases kept the ID after deleting an expired bookmark.
                    if case .notConfigured = bookmarkStore.state(for: slot) {
                        bookmarkStore.markReauthorizationRequired(
                            for: slot, reason: "Library access expired. Choose the folder again."
                        )
                    }
                    syncSlotStateAndPromptIfNeeded(slot)
                    continue
                }
                resolvedBookmarkURLs[slot] = url
                slotStates[slot] = bookmarkStore.state(for: slot)
            } catch {
                syncSlotStateAndPromptIfNeeded(slot)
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
                reason: "Could not persist access for \(slot.displayName)."
            )
            syncSlotStateAndPromptIfNeeded(slot)
            status = "Could not authorize \(slot.displayName)."
            return nil
        }
    }

    private func restoreBookmark(_ slot: SecurityScopedBookmarkSlot) {
        do {
            guard let url = try bookmarkStore.resolveBookmark(for: slot) else {
                syncSlotStateAndPromptIfNeeded(slot)
                return
            }
            resolvedBookmarkURLs[slot] = url
            slotStates[slot] = bookmarkStore.state(for: slot)
            applyResolvedBookmarkURL(url, for: slot, onlyIfEmpty: true)
        } catch {
            syncSlotStateAndPromptIfNeeded(slot, reportFailure: true)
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

    func syncSlotStateAndPromptIfNeeded(_ slot: SecurityScopedBookmarkSlot, reportFailure: Bool = false) {
        let state = bookmarkStore.state(for: slot)
        slotStates[slot] = state
        if case .reauthorizationRequired(let reason) = state {
            if resolvedBookmarkURLs.removeValue(forKey: slot) != nil {
                ensureBridgeAccessLease()
            }
            enqueueReauthorizationPrompt(slot: slot, message: reason)
            if reportFailure { status = reason }
        }
    }
}
