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
        let key = (libraryID?.isEmpty == false ? libraryID! : url.standardizedFileURL.path)
        let slot = SecurityScopedBookmarkSlot.personalLibrary(key)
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
            bookmarkStore.markReauthorizationRequired(
                for: slot,
                reason: "Could not persist access for \(url.lastPathComponent)."
            )
            slotStates[slot] = bookmarkStore.state(for: slot)
            return false
        }
    }

    func rekeyPersonalLibraryBookmark(for url: URL, to libraryID: String) {
        let trimmedID = libraryID.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedID.isEmpty else { return }
        let tempKey = url.standardizedFileURL.path
        guard authorizePersonalLibraryURL(url, libraryID: trimmedID) else { return }
        if tempKey != trimmedID {
            removePersonalLibraryBookmark(forKey: tempKey)
        }
    }

    func removePersonalLibraryBookmark(forKey key: String) {
        let slot = SecurityScopedBookmarkSlot.personalLibrary(key)
        bookmarkStore.removeBookmark(for: slot)
        resolvedBookmarkURLs.removeValue(forKey: slot)
        slotStates[slot] = .notConfigured
        completeReauthorizationPrompt(for: slot)
        ensureBridgeAccessLease()
    }

    func commitStagedPersonalLibraryBookmark(_ data: Data, for url: URL, libraryID: String) {
        let slot = SecurityScopedBookmarkSlot.personalLibrary(libraryID)
        bookmarkStore.commitStagedBookmarkData(data, for: url, slot: slot)
        resolvedBookmarkURLs[slot] = url
        slotStates[slot] = .authorized(path: url.standardizedFileURL.path)
        ensureBridgeAccessLease()
        completeReauthorizationPrompt(for: slot)
    }

    @discardableResult
    func reauthorizePersonalLibrary(
        _ id: String,
        url: URL,
        onRelinked: (@MainActor (ManagedLibraryReply?) -> Void)? = nil
    ) async -> Bool {
        guard !isReauthorizing else { return false }
        let slot = SecurityScopedBookmarkSlot.personalLibrary(id)
        isReauthorizing = true
        defer { isReauthorizing = false }

        let stagedBookmarkData: Data
        do {
            stagedBookmarkData = try bookmarkStore.createStagedBookmarkData(for: url)
        } catch {
            let reason = "Could not persist access for \(slot.displayName)."
            enqueueReauthorizationPrompt(slot: slot, message: reason)
            status = reason
            return false
        }

        let stagedAccessLease = accessManager.acquire(url: url, requireAccess: false)
        defer { stagedAccessLease?.release() }

        do {
            _ = try await manageLibrary(.library_relink, [
                "library_id": id,
                "path": url.path,
            ])
        } catch {
            let failureMessage = personalLibraryErrorMessage(error)
            enqueueReauthorizationPrompt(slot: slot, message: failureMessage)
            status = failureMessage
            return false
        }

        commitStagedPersonalLibraryBookmark(stagedBookmarkData, for: url, libraryID: id)

        do {
            let refreshedStatus = try await manageLibrary(.library_status, [
                "library_id": id,
            ])
            try refreshedStatus.validateStatus(for: id)
            onRelinked?(refreshedStatus)
            status = "Reauthorized \(slot.displayName): \(url.lastPathComponent)"
            return true
        } catch {
            onRelinked?(nil)
            let refreshMessage = personalLibraryErrorMessage(error)
            status = "Reauthorized and relinked \(slot.displayName), but status refresh failed: \(refreshMessage)"
            return true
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
