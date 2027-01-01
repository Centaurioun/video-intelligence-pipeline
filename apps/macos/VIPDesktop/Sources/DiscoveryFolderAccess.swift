import Foundation

extension DiscoveryModel {
    func chooseWorkspaceFolder() {
        _ = selectAndAuthorizeSlot(
            .workspaceRoot,
            title: "Choose VIP Workspace Folder",
            canChooseFiles: false,
            canChooseDirectories: true
        )
    }

    func chooseManifestFile() {
        _ = selectAndAuthorizeSlot(
            .manifestFile,
            title: "Choose Source Manifest JSON",
            canChooseFiles: true,
            canChooseDirectories: false
        )
    }

    func chooseIndexFolder() {
        _ = selectAndAuthorizeSlot(
            .indexRoot,
            title: "Choose Local Index Folder",
            canChooseFiles: false,
            canChooseDirectories: true
        )
    }

    func chooseSourceDirectory() {
        _ = selectAndAuthorizeSlot(
            .sourceDirectory,
            title: "Grant Source Media Folder",
            canChooseFiles: false,
            canChooseDirectories: true
        )
    }

    func choosePythonRuntime() {
        guard let url = presentOpenPanel(
            title: "Choose Python Environment Folder",
            prompt: "Authorize",
            canChooseFiles: false,
            canChooseDirectories: true,
            showsHiddenFiles: true
        ) else { return }
        do {
            _ = try validateDevelopmentPythonEnvironmentDirectory(url)
        } catch {
            status = error.localizedDescription
            return
        }
        _ = authorizeSelectedSlotURL(url, for: .pythonRuntime)
    }

    @discardableResult
    func authorizePersonalLibraryURL(
        _ url: URL,
        libraryID: String? = nil,
        advancePromptQueue: Bool = true
    ) -> Bool {
        let key = libraryID ?? url.standardizedFileURL.path
        let slot = SecurityScopedBookmarkSlot.personalLibrary(key)
        guard libraryID == nil || !slot.isTemporaryLibrarySlot else { return false }
        do {
            _ = try bookmarkStore.saveBookmark(for: url, slot: slot)
            resolvedBookmarkURLs[slot] = url
            slotStates[slot] = .authorized(path: url.standardizedFileURL.path)
            if advancePromptQueue {
                completeReauthorizationPrompt(for: slot)
            }
            ensureBridgeAccessLease()
            return true
        } catch {
            if slot.isTemporaryLibrarySlot {
                removePersonalLibraryBookmark(forKey: key)
                return false
            }
            bookmarkStore.markReauthorizationRequired(
                for: slot,
                reason: "Could not persist access for \(url.lastPathComponent)."
            )
            syncSlotStateAndPromptIfNeeded(slot)
            return false
        }
    }

    func rekeyPersonalLibraryBookmark(for url: URL, to libraryID: String) {
        defer { removePersonalLibraryBookmark(forKey: url.standardizedFileURL.path) }
        let trimmedID = libraryID.trimmingCharacters(in: .whitespacesAndNewlines)
        authorizePersonalLibraryURL(url, libraryID: trimmedID)
    }

    func removePersonalLibraryBookmark(forKey key: String) {
        let slot = SecurityScopedBookmarkSlot.personalLibrary(key)
        bookmarkStore.removeBookmark(for: slot)
        resolvedBookmarkURLs.removeValue(forKey: slot)
        slotStates[slot] = .notConfigured
        completeReauthorizationPrompt(for: slot)
        ensureBridgeAccessLease()
    }

    @discardableResult
    func reauthorizePersonalLibrary(
        _ id: String,
        url: URL,
        enqueuePromptOnFailure: Bool = true,
        onRelinked: (@MainActor (ManagedLibraryReply?) -> Void)? = nil
    ) async -> Bool {
        guard !isReauthorizing else { return false }
        let slot = SecurityScopedBookmarkSlot.personalLibrary(id)
        isReauthorizing = true
        defer { isReauthorizing = false }

        guard let stagedBookmarkData = stagePersonalLibraryBookmark(
            for: url,
            slot: slot,
            enqueuePromptOnFailure: enqueuePromptOnFailure
        ) else {
            return false
        }

        guard let stagedAccessLease = accessManager.acquire(
            url: url, requireAccess: isCurrentProcessKernelSandboxed()
        ) else {
            recordReauthorizationFailure(
                slot: slot, message: "Could not access the selected library folder.",
                enqueuePrompt: enqueuePromptOnFailure
            )
            return false
        }
        defer { stagedAccessLease.release() }

        do {
            let relinked = try await manageLibrary(.library_relink, [
                "library_id": id,
                "path": url.path,
            ])
            guard relinked.library_id == id else { throw BridgeError.invalidPayload }
        } catch {
            recordReauthorizationFailure(
                slot: slot,
                message: personalLibraryErrorMessage(error),
                enqueuePrompt: enqueuePromptOnFailure
            )
            return false
        }

        commitRelinkedPersonalLibrary(stagedBookmarkData, for: url, slot: slot)
        await refreshRelinkedPersonalLibraryStatus(id, url: url, slot: slot, onRelinked: onRelinked)
        return true
    }

    private func stagePersonalLibraryBookmark(
        for url: URL,
        slot: SecurityScopedBookmarkSlot,
        enqueuePromptOnFailure: Bool
    ) -> Data? {
        do {
            return try bookmarkStore.createStagedBookmarkData(for: url)
        } catch {
            recordReauthorizationFailure(
                slot: slot,
                message: "Could not persist access for \(slot.displayName).",
                enqueuePrompt: enqueuePromptOnFailure
            )
            return nil
        }
    }

    private func recordReauthorizationFailure(
        slot: SecurityScopedBookmarkSlot,
        message: String,
        enqueuePrompt: Bool
    ) {
        if enqueuePrompt {
            enqueueReauthorizationPrompt(slot: slot, message: message)
        }
        status = message
    }

    private func commitRelinkedPersonalLibrary(
        _ stagedBookmarkData: Data,
        for url: URL,
        slot: SecurityScopedBookmarkSlot
    ) {
        bookmarkStore.commitStagedBookmarkData(stagedBookmarkData, for: url, slot: slot)
        resolvedBookmarkURLs[slot] = url
        slotStates[slot] = .authorized(path: url.standardizedFileURL.path)
        ensureBridgeAccessLease()
        completeReauthorizationPrompt(for: slot)
    }

    private func refreshRelinkedPersonalLibraryStatus(
        _ id: String,
        url: URL,
        slot: SecurityScopedBookmarkSlot,
        onRelinked: (@MainActor (ManagedLibraryReply?) -> Void)?
    ) async {
        do {
            let refreshedStatus = try await manageLibrary(.library_status, [
                "library_id": id,
            ])
            try refreshedStatus.validateStatus(for: id)
            status = "Reauthorized \(slot.displayName): \(url.lastPathComponent)"
            onRelinked?(refreshedStatus)
        } catch {
            let refreshMessage = personalLibraryErrorMessage(error)
            status = "Reauthorized and relinked \(slot.displayName), but status refresh failed: \(refreshMessage)"
            onRelinked?(nil)
        }
    }

    func reauthorizeSlot(
        _ slot: SecurityScopedBookmarkSlot,
        onPersonalLibraryRelinked: (@MainActor (String, ManagedLibraryReply?) -> Void)? = nil
    ) {
        if let choose = startupPicker(for: slot) {
            choose()
            return
        }
        switch slot {
        case .mediaPresentationConfig:
            _ = selectAndAuthorizeSlot(
                .mediaPresentationConfig,
                title: "Choose Media Presentation Config",
                canChooseFiles: true,
                canChooseDirectories: false
            )
        case .projectRoot:
            _ = selectAndAuthorizeSlot(
                .projectRoot,
                title: "Choose Project Root Folder",
                canChooseFiles: false,
                canChooseDirectories: true
            )
        case .personalLibrary(let id):
            promptForLibraryAccess(id, onPersonalLibraryRelinked)
        default: break
        }
    }

    func authorizedBookmarkURLs() -> [URL] {
        Array(resolvedBookmarkURLs.values)
    }

    func ensureBridgeAccessLease() {
        let urls = authorizedBookmarkURLs()
        guard !urls.isEmpty else {
            leaseHolder.replaceBridgeLease(nil)
            return
        }
        leaseHolder.replaceBridgeLease(accessManager.acquire(urls: urls, requireAccess: false))
    }

    func acquirePlaybackLease(for url: URL) -> SecurityScopedAccessLease? {
        accessManager.acquireBestMatchingURL(
            for: url,
            among: authorizedBookmarkURLs(),
            requireAccess: false
        )
    }

    func acquirePlaybackLeaseForTesting(url: URL) -> SecurityScopedAccessLease? {
        acquirePlaybackLease(for: url)
    }

    private func promptForLibraryAccess(
        _ id: String, _ onPersonalLibraryRelinked: (@MainActor (String, ManagedLibraryReply?) -> Void)?
    ) {
        if let url = presentOpenPanel(
            title: "Reauthorize Personal Library Folder",
            prompt: "Authorize",
            canChooseFiles: false,
            canChooseDirectories: true
        ) {
            Task { @MainActor in
                _ = await reauthorizePersonalLibrary(id, url: url) { refreshedStatus in
                    onPersonalLibraryRelinked?(id, refreshedStatus)
                }
            }
        }
    }

    private func startupPicker(for slot: SecurityScopedBookmarkSlot) -> (() -> Void)? {
        switch slot {
        case .workspaceRoot: chooseWorkspaceFolder
        case .manifestFile: chooseManifestFile
        case .indexRoot: chooseIndexFolder
        case .sourceDirectory: chooseSourceDirectory
        case .pythonRuntime: choosePythonRuntime
        default: nil
        }
    }
}
