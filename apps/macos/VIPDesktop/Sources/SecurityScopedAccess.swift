import AppKit
import Darwin
import Foundation

@_silgen_name("sandbox_check")
private func vip_kernel_sandbox_check(
    _ pid: pid_t,
    _ operation: UnsafePointer<CChar>?,
    _ type: Int32
) -> Int32

func isCurrentProcessKernelSandboxed() -> Bool {
    vip_kernel_sandbox_check(getpid(), nil, 0) == 1
}

enum SecurityScopedBookmarkSlot: Hashable, Sendable {
    case workspaceRoot
    case manifestFile
    case indexRoot
    case sourceDirectory
    case mediaPresentationConfig
    case pythonRuntime
    case projectRoot
    case personalLibrary(String)

    var storageKey: String {
        switch self {
        case .workspaceRoot: "workspaceRoot"
        case .manifestFile: "manifestFile"
        case .indexRoot: "indexRoot"
        case .sourceDirectory: "sourceDirectory"
        case .mediaPresentationConfig: "mediaPresentationConfig"
        case .pythonRuntime: "pythonRuntime"
        case .projectRoot: "projectRoot"
        case .personalLibrary(let id): "personalLibrary:\(id)"
        }
    }

    var defaultsKey: String {
        "vip.desktop.security-bookmarks.v1.\(storageKey)"
    }

    var reauthorizationReasonDefaultsKey: String {
        "vip.desktop.security-bookmarks.v1.reauth.\(storageKey)"
    }

    var displayName: String {
        switch self {
        case .workspaceRoot: "Workspace folder"
        case .manifestFile: "Manifest file"
        case .indexRoot: "Index folder"
        case .sourceDirectory: "Source media folder"
        case .mediaPresentationConfig: "Media presentation config"
        case .pythonRuntime: "Python runtime"
        case .projectRoot: "Project folder"
        case .personalLibrary(let id): "Personal library (\(id))"
        }
    }

    static let startupSlots: [SecurityScopedBookmarkSlot] = [
        .workspaceRoot,
        .manifestFile,
        .indexRoot,
        .sourceDirectory,
        .mediaPresentationConfig,
        .pythonRuntime,
        .projectRoot,
    ]
}

struct SecurityScopedResolvedBookmark: Equatable, Sendable {
    let url: URL
    let wasStale: Bool
    let refreshedData: Data?
}

enum SecurityScopedSlotState: Equatable, Sendable {
    case notConfigured
    case persistedUnresolved
    case authorized(path: String)
    case reauthorizationRequired(reason: String)
}

struct ReauthorizationPrompt: Equatable, Sendable, Identifiable {
    let slot: SecurityScopedBookmarkSlot
    let message: String

    var id: String { slot.storageKey }
}

protocol SecurityScopedBookmarkCodec: Sendable {
    func createBookmarkData(for url: URL) throws -> Data
    func resolveBookmarkData(_ data: Data) throws -> SecurityScopedResolvedBookmark
}

struct SystemSecurityScopedBookmarkCodec: SecurityScopedBookmarkCodec {
    func createBookmarkData(for url: URL) throws -> Data {
        try url.bookmarkData(
            options: [.withSecurityScope],
            includingResourceValuesForKeys: nil,
            relativeTo: nil
        )
    }

    func resolveBookmarkData(_ data: Data) throws -> SecurityScopedResolvedBookmark {
        var isStale = false
        let resolvedURL = try URL(
            resolvingBookmarkData: data,
            options: [.withSecurityScope],
            relativeTo: nil,
            bookmarkDataIsStale: &isStale
        )
        var refreshedData: Data? = nil
        if isStale {
            let started = resolvedURL.startAccessingSecurityScopedResource()
            defer { if started { resolvedURL.stopAccessingSecurityScopedResource() } }
            guard started || !isCurrentProcessKernelSandboxed() else {
                throw CocoaError(.fileReadNoPermission)
            }
            refreshedData = try resolvedURL.bookmarkData(
                options: [.withSecurityScope],
                includingResourceValuesForKeys: nil,
                relativeTo: nil
            )
        }
        return SecurityScopedResolvedBookmark(
            url: resolvedURL,
            wasStale: isStale,
            refreshedData: refreshedData
        )
    }
}

protocol SecurityScopedResourceAccessor: Sendable {
    func startAccessing(_ url: URL) -> Bool
    func stopAccessing(_ url: URL)
}

struct SystemSecurityScopedResourceAccessor: SecurityScopedResourceAccessor {
    func startAccessing(_ url: URL) -> Bool {
        url.startAccessingSecurityScopedResource()
    }

    func stopAccessing(_ url: URL) {
        url.stopAccessingSecurityScopedResource()
    }
}

final class SecurityScopedBookmarkStore: @unchecked Sendable {
    private static let personalLibraryIndexKey = "vip.desktop.security-bookmarks.v1.personalLibraryIndex"
    private let lock = NSLock()
    private let defaults: UserDefaults?
    private let codec: any SecurityScopedBookmarkCodec
    private var transientData: [String: Data] = [:]
    private var transientReauthorizationReasons: [String: String] = [:]
    private var transientPersonalIDs: [String] = []
    private var states: [SecurityScopedBookmarkSlot: SecurityScopedSlotState] = [:]

    init(
        defaults: UserDefaults?,
        codec: any SecurityScopedBookmarkCodec = SystemSecurityScopedBookmarkCodec()
    ) {
        self.defaults = defaults
        self.codec = codec
    }

    func createStagedBookmarkData(for url: URL) throws -> Data {
        try codec.createBookmarkData(for: url)
    }

    func commitStagedBookmarkData(
        _ data: Data,
        for url: URL,
        slot: SecurityScopedBookmarkSlot
    ) {
        lock.lock()
        defer { lock.unlock() }
        writeDataLocked(data, for: slot)
        deleteReauthorizationReasonLocked(for: slot)
        if case .personalLibrary(let id) = slot {
            registerPersonalLibraryIDLocked(id)
        }
        states[slot] = .authorized(path: url.standardizedFileURL.path)
    }

    @discardableResult
    func saveBookmark(for url: URL, slot: SecurityScopedBookmarkSlot) throws -> Data {
        let data = try createStagedBookmarkData(for: url)
        commitStagedBookmarkData(data, for: url, slot: slot)
        return data
    }

    func rawBookmarkData(for slot: SecurityScopedBookmarkSlot) -> Data? {
        lock.lock()
        defer { lock.unlock() }
        return readDataLocked(for: slot)
    }

    func resolveBookmark(for slot: SecurityScopedBookmarkSlot) throws -> URL? {
        lock.lock()
        guard let data = readDataLocked(for: slot) else {
            lock.unlock()
            return nil
        }
        lock.unlock()

        do {
            let resolved = try codec.resolveBookmarkData(data)
            try recordResolution(resolved, for: slot)
            return resolved.url
        } catch {
            clearBookmarkOnFailure(
                for: slot,
                reason: "\(slot.displayName) access expired or target moved; reselect via Open Panel."
            )
            throw error
        }
    }

    private func recordResolution(
        _ resolved: SecurityScopedResolvedBookmark, for slot: SecurityScopedBookmarkSlot
    ) throws {
        lock.lock()
        defer { lock.unlock() }
        if resolved.wasStale {
            guard let refreshed = resolved.refreshedData else {
                throw CocoaError(.fileReadNoPermission)
            }
            writeDataLocked(refreshed, for: slot)
        }
        deleteReauthorizationReasonLocked(for: slot)
        states[slot] = .authorized(path: resolved.url.standardizedFileURL.path)
    }

    func removeBookmark(for slot: SecurityScopedBookmarkSlot) {
        lock.lock()
        defer { lock.unlock() }
        deleteDataLocked(for: slot)
        deleteReauthorizationReasonLocked(for: slot)
        if case .personalLibrary(let id) = slot {
            unregisterPersonalLibraryIDLocked(id)
        }
        states[slot] = .notConfigured
    }

    func persistedReauthorizationReason(for slot: SecurityScopedBookmarkSlot) -> String? {
        lock.lock()
        defer { lock.unlock() }
        return readReauthorizationReasonLocked(for: slot)
    }

    func state(for slot: SecurityScopedBookmarkSlot) -> SecurityScopedSlotState {
        lock.lock()
        defer { lock.unlock() }
        if let state = states[slot] {
            return state
        }
        if readDataLocked(for: slot) != nil {
            return .persistedUnresolved
        }
        if let reason = readReauthorizationReasonLocked(for: slot) {
            return .reauthorizationRequired(reason: reason)
        }
        return .notConfigured
    }

    func markReauthorizationRequired(for slot: SecurityScopedBookmarkSlot, reason: String) {
        persistReauthorizationRequired(for: slot, reason: reason)
    }

    func allPersonalLibraryIDs() -> [String] {
        lock.lock()
        defer { lock.unlock() }
        if let defaults {
            return defaults.stringArray(forKey: Self.personalLibraryIndexKey) ?? []
        }
        return transientPersonalIDs
    }

    private func clearBookmarkOnFailure(for slot: SecurityScopedBookmarkSlot, reason: String) {
        persistReauthorizationRequired(for: slot, reason: reason)
    }

    private func persistReauthorizationRequired(for slot: SecurityScopedBookmarkSlot, reason: String) {
        lock.lock()
        defer { lock.unlock() }
        deleteDataLocked(for: slot)
        writeReauthorizationReasonLocked(reason, for: slot)
        if case .personalLibrary(let id) = slot {
            registerPersonalLibraryIDLocked(id)
        }
        states[slot] = .reauthorizationRequired(reason: reason)
    }

    private func readReauthorizationReasonLocked(for slot: SecurityScopedBookmarkSlot) -> String? {
        if let defaults {
            return defaults.string(forKey: slot.reauthorizationReasonDefaultsKey)
        }
        return transientReauthorizationReasons[slot.reauthorizationReasonDefaultsKey]
    }

    private func writeReauthorizationReasonLocked(_ reason: String, for slot: SecurityScopedBookmarkSlot) {
        if let defaults {
            defaults.set(reason, forKey: slot.reauthorizationReasonDefaultsKey)
        } else {
            transientReauthorizationReasons[slot.reauthorizationReasonDefaultsKey] = reason
        }
    }

    private func deleteReauthorizationReasonLocked(for slot: SecurityScopedBookmarkSlot) {
        if let defaults {
            defaults.removeObject(forKey: slot.reauthorizationReasonDefaultsKey)
        } else {
            transientReauthorizationReasons.removeValue(forKey: slot.reauthorizationReasonDefaultsKey)
        }
    }

    private func readDataLocked(for slot: SecurityScopedBookmarkSlot) -> Data? {
        if let defaults {
            return defaults.data(forKey: slot.defaultsKey)
        }
        return transientData[slot.defaultsKey]
    }

    private func writeDataLocked(_ data: Data, for slot: SecurityScopedBookmarkSlot) {
        if let defaults {
            defaults.set(data, forKey: slot.defaultsKey)
        } else {
            transientData[slot.defaultsKey] = data
        }
    }

    private func deleteDataLocked(for slot: SecurityScopedBookmarkSlot) {
        if let defaults {
            defaults.removeObject(forKey: slot.defaultsKey)
        } else {
            transientData.removeValue(forKey: slot.defaultsKey)
        }
    }

    private func registerPersonalLibraryIDLocked(_ id: String) {
        if let defaults {
            var current = defaults.stringArray(forKey: Self.personalLibraryIndexKey) ?? []
            if !current.contains(id) {
                current.append(id)
                defaults.set(current, forKey: Self.personalLibraryIndexKey)
            }
        } else if !transientPersonalIDs.contains(id) {
            transientPersonalIDs.append(id)
        }
    }

    private func unregisterPersonalLibraryIDLocked(_ id: String) {
        if let defaults {
            var current = defaults.stringArray(forKey: Self.personalLibraryIndexKey) ?? []
            current.removeAll { $0 == id }
            defaults.set(current, forKey: Self.personalLibraryIndexKey)
        } else {
            transientPersonalIDs.removeAll { $0 == id }
        }
    }
}

final class SecurityScopedAccessLease: @unchecked Sendable {
    private let lock = NSLock()
    private var released = false
    private let urls: [URL]
    private let releaseHandler: @Sendable ([URL]) -> Void

    init(urls: [URL], releaseHandler: @escaping @Sendable ([URL]) -> Void) {
        self.urls = urls
        self.releaseHandler = releaseHandler
    }

    func release() {
        lock.lock()
        guard !released else {
            lock.unlock()
            return
        }
        released = true
        let urlsToRelease = urls
        lock.unlock()
        releaseHandler(urlsToRelease)
    }

    deinit {
        release()
    }
}

final class SecurityScopedAccessManager: @unchecked Sendable {
    private let lock = NSLock()
    private let accessor: any SecurityScopedResourceAccessor
    private var activeEntries: [String: (url: URL, count: Int)] = [:]

    init(accessor: any SecurityScopedResourceAccessor = SystemSecurityScopedResourceAccessor()) {
        self.accessor = accessor
    }

    func acquire(url: URL, requireAccess: Bool = true) -> SecurityScopedAccessLease? {
        let key = url.standardizedFileURL.path
        guard !key.isEmpty else { return nil }
        lock.lock()
        if let existing = activeEntries[key] {
            activeEntries[key] = (existing.url, existing.count + 1)
            lock.unlock()
            return SecurityScopedAccessLease(urls: [existing.url]) { [weak self] urls in
                self?.releaseURLs(urls)
            }
        }
        lock.unlock()

        let started = accessor.startAccessing(url)
        guard started || !requireAccess else {
            return nil
        }
        if !started {
            return SecurityScopedAccessLease(urls: []) { _ in }
        }

        lock.lock()
        if let raced = activeEntries[key] {
            activeEntries[key] = (raced.url, raced.count + 1)
            lock.unlock()
            accessor.stopAccessing(url)
            return SecurityScopedAccessLease(urls: [raced.url]) { [weak self] urls in
                self?.releaseURLs(urls)
            }
        }
        activeEntries[key] = (url, 1)
        lock.unlock()

        return SecurityScopedAccessLease(urls: [url]) { [weak self] urls in
            self?.releaseURLs(urls)
        }
    }

    func acquire(urls: [URL], requireAccess: Bool = false) -> SecurityScopedAccessLease {
        var acquired: [URL] = []
        var seen: Set<String> = []
        for url in urls {
            let key = url.standardizedFileURL.path
            guard !key.isEmpty, seen.insert(key).inserted else { continue }
            if let lease = acquireOneUnwrapped(url: url, requireAccess: requireAccess) {
                acquired.append(lease)
            }
        }
        return SecurityScopedAccessLease(urls: acquired) { [weak self] released in
            self?.releaseURLs(released)
        }
    }

    func acquireBestMatchingURL(
        for targetURL: URL,
        among authorizedURLs: [URL],
        requireAccess: Bool = false
    ) -> SecurityScopedAccessLease? {
        let targetPath = targetURL.standardizedFileURL.path
        let bestMatch = authorizedURLs
            .sorted { $0.standardizedFileURL.path.count > $1.standardizedFileURL.path.count }
            .first { candidate in
                let base = candidate.standardizedFileURL.path
                return targetPath == base || targetPath.hasPrefix(base == "/" ? "/" : base + "/")
            }
        let chosen = bestMatch ?? targetURL
        return acquire(url: chosen, requireAccess: requireAccess)
    }

    func activeCount(for url: URL) -> Int {
        let key = url.standardizedFileURL.path
        lock.lock(); defer { lock.unlock() }
        return activeEntries[key]?.count ?? 0
    }

    func totalActiveURLCount() -> Int {
        lock.lock(); defer { lock.unlock() }
        return activeEntries.count
    }

    func releaseAll() {
        lock.lock()
        let snapshot = Array(activeEntries.values)
        activeEntries.removeAll()
        lock.unlock()
        for entry in snapshot {
            accessor.stopAccessing(entry.url)
        }
    }

    private func acquireOneUnwrapped(url: URL, requireAccess: Bool) -> URL? {
        let key = url.standardizedFileURL.path
        lock.lock()
        if let existing = activeEntries[key] {
            activeEntries[key] = (existing.url, existing.count + 1)
            lock.unlock()
            return existing.url
        }
        lock.unlock()
        let started = accessor.startAccessing(url)
        guard started else {
            return nil
        }
        lock.lock()
        if let raced = activeEntries[key] {
            activeEntries[key] = (raced.url, raced.count + 1)
            lock.unlock()
            accessor.stopAccessing(url)
            return raced.url
        }
        activeEntries[key] = (url, 1)
        lock.unlock()
        return url
    }

    private func releaseURLs(_ urls: [URL]) {
        var toStop: [URL] = []
        lock.lock()
        for url in urls.reversed() {
            let key = url.standardizedFileURL.path
            guard let existing = activeEntries[key] else { continue }
            if existing.count <= 1 {
                activeEntries.removeValue(forKey: key)
                toStop.append(existing.url)
            } else {
                activeEntries[key] = (existing.url, existing.count - 1)
            }
        }
        lock.unlock()
        for url in toStop {
            accessor.stopAccessing(url)
        }
    }
}

@MainActor
protocol OpenPanelPresenting {
    func selectURL(
        title: String,
        prompt: String,
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL?,
        showsHiddenFiles: Bool
    ) -> URL?
}

@MainActor
struct SystemOpenPanelPresenter: OpenPanelPresenting {
    func selectURL(
        title: String,
        prompt: String,
        canChooseFiles: Bool,
        canChooseDirectories: Bool,
        initialDirectory: URL?,
        showsHiddenFiles: Bool = false
    ) -> URL? {
        let panel = NSOpenPanel()
        panel.title = title
        panel.message = title
        panel.prompt = prompt
        panel.canChooseFiles = canChooseFiles
        panel.canChooseDirectories = canChooseDirectories
        panel.allowsMultipleSelection = false
        panel.canCreateDirectories = false
        panel.showsHiddenFiles = showsHiddenFiles
        panel.directoryURL = initialDirectory
        return panel.runModal() == .OK ? panel.url : nil
    }
}
