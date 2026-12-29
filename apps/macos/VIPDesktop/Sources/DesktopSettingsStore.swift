import Darwin
import Foundation

/// Editable, non-authorizing desktop preferences. Bookmark bytes, release identity,
/// credentials, and opt-in model activation are deliberately not represented here.
struct DesktopSettingsDocument: Codable, Equatable, Sendable {
    var schemaVersion: Int = 1
    var presentation: WorkspacePreferenceRecord?
    var manifestPath: String = ""
    var indexRoot: String = ""
    var modelProfilePath: String = ""
    var sourceManifestPaths: [String] = []
    var expectedAttestationSHA256: String = ""
    var allowedInventoryRoot: String = ""
    var attributeVerifiedOccurrences: Bool = true
    var hybridConfigPath: String = ""
    var videoConfigPath: String = ""

    init(
        manifestPath: String = "",
        indexRoot: String = "", modelProfilePath: String = "", sourceManifestPaths: [String] = [],
        expectedAttestationSHA256: String = "", allowedInventoryRoot: String = "",
        attributeVerifiedOccurrences: Bool = true, hybridConfigPath: String = "", videoConfigPath: String = ""
    ) {
        self.manifestPath = manifestPath
        self.indexRoot = indexRoot
        self.modelProfilePath = modelProfilePath
        self.sourceManifestPaths = sourceManifestPaths
        self.expectedAttestationSHA256 = expectedAttestationSHA256
        self.allowedInventoryRoot = allowedInventoryRoot
        self.attributeVerifiedOccurrences = attributeVerifiedOccurrences
        self.hybridConfigPath = hybridConfigPath
        self.videoConfigPath = videoConfigPath
    }

    init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        schemaVersion = try values.decode(Int.self, forKey: .schemaVersion)
        guard schemaVersion == 1 else {
            throw DecodingError.dataCorruptedError(forKey: .schemaVersion, in: values, debugDescription: "Unsupported VIP desktop settings version.")
        }
        presentation = try values.decodeIfPresent(WorkspacePreferenceRecord.self, forKey: .presentation)
        if let presentation, presentation.version != WorkspacePreferenceRecord.currentVersion {
            throw DecodingError.dataCorruptedError(forKey: .presentation, in: values,
                debugDescription: "Unsupported appearance version.")
        }
        manifestPath = try values.decodeIfPresent(String.self, forKey: .manifestPath) ?? ""
        indexRoot = try values.decodeIfPresent(String.self, forKey: .indexRoot) ?? ""
        modelProfilePath = try values.decodeIfPresent(String.self, forKey: .modelProfilePath) ?? ""
        sourceManifestPaths = try values.decodeIfPresent([String].self, forKey: .sourceManifestPaths) ?? []
        expectedAttestationSHA256 = try values.decodeIfPresent(String.self, forKey: .expectedAttestationSHA256) ?? ""
        allowedInventoryRoot = try values.decodeIfPresent(String.self, forKey: .allowedInventoryRoot) ?? ""
        attributeVerifiedOccurrences = try values.decodeIfPresent(Bool.self, forKey: .attributeVerifiedOccurrences) ?? true
        hybridConfigPath = try values.decodeIfPresent(String.self, forKey: .hybridConfigPath) ?? ""
        videoConfigPath = try values.decodeIfPresent(String.self, forKey: .videoConfigPath) ?? ""
    }
}

struct DesktopSettingsStore: Sendable {
    static let maxFileBytes = 1_048_576
    let fileURL: URL

    init(fileURL: URL) { self.fileURL = fileURL }

    static func applicationDefault(bundleIdentifier: String = Bundle.main.bundleIdentifier ?? "VIPDesktop") throws -> DesktopSettingsStore {
        let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        return DesktopSettingsStore(fileURL: support.appendingPathComponent(bundleIdentifier, isDirectory: true).appendingPathComponent("settings.json"))
    }

    func load() throws -> DesktopSettingsDocument? {
        guard try validateExistingDirectory(fileURL.deletingLastPathComponent(), allowMissing: true),
              let data = try readValidatedFileBytes() else {
            return nil
        }
        return try JSONDecoder().decode(DesktopSettingsDocument.self, from: data)
    }

    private func readValidatedFileBytes() throws -> Data? {
        let fd = open(fileURL.path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK)
        if fd < 0 {
            let code = errno
            if code == ENOENT { return nil }
            if code == ELOOP { throw SettingsStoreError.invalidFileType }
            throw POSIXError(POSIXErrorCode(rawValue: code) ?? .EIO)
        }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close() }
        try validateOpenFileDescriptor(fd)
        let data = try handle.read(upToCount: Self.maxFileBytes + 1) ?? Data()
        guard data.count <= Self.maxFileBytes else {
            throw SettingsStoreError.fileTooLarge
        }
        return data
    }

    private func validateOpenFileDescriptor(_ fd: Int32) throws {
        var info = stat()
        guard fstat(fd, &info) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
        guard (info.st_mode & S_IFMT) == S_IFREG,
              info.st_uid == getuid(),
              info.st_nlink == 1 else {
            throw SettingsStoreError.invalidFileType
        }
        guard info.st_size <= Int64(Self.maxFileBytes) else {
            throw SettingsStoreError.fileTooLarge
        }
    }

    func save(_ settings: DesktopSettingsDocument) throws {
        try save(settings, beforeRename: nil)
    }

    func save(_ settings: DesktopSettingsDocument, beforeRename: ((URL) throws -> Void)?) throws {
        guard settings.schemaVersion == 1 else { throw SettingsStoreError.unsupportedVersion }
        let data = try encodeSettings(settings)
        let directory = fileURL.deletingLastPathComponent()
        try ensureSafeDirectory(directory)
        try validateTargetForSave()

        let tempURL = directory.appendingPathComponent(".\(fileURL.lastPathComponent).tmp-\(UUID().uuidString)")
        let fd = open(tempURL.path, O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW, 0o600)
        guard fd >= 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        var closed = false
        var renamed = false
        defer {
            if !closed { try? handle.close() }
            if !renamed { unlink(tempURL.path) }
        }
        try handle.write(contentsOf: data)
        try handle.synchronize()
        try handle.close()
        closed = true
        try beforeRename?(tempURL)
        try validateTargetForSave()
        guard rename(tempURL.path, fileURL.path) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
        renamed = true
    }

    func clear() throws {
        var info = stat()
        guard lstat(fileURL.path, &info) == 0 else {
            if errno == ENOENT { return }
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
        guard (info.st_mode & S_IFMT) != S_IFDIR else {
            throw SettingsStoreError.invalidFileType
        }
        guard fileURL.withUnsafeFileSystemRepresentation({ path in path.map { unlink($0) } ?? -1 }) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
    }

    private func encodeSettings(_ settings: DesktopSettingsDocument) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        var data = try encoder.encode(settings)
        data.append(0x0a)
        guard data.count <= Self.maxFileBytes else {
            throw SettingsStoreError.fileTooLarge
        }
        return data
    }

    private func validateExistingDirectory(_ directory: URL, allowMissing: Bool) throws -> Bool {
        var info = stat()
        guard lstat(directory.path, &info) == 0 else {
            let code = errno
            if allowMissing && code == ENOENT { return false }
            if code == ENOENT { throw SettingsStoreError.invalidFileType }
            throw POSIXError(POSIXErrorCode(rawValue: code) ?? .EIO)
        }
        guard (info.st_mode & S_IFMT) == S_IFDIR, info.st_uid == getuid() else {
            throw SettingsStoreError.invalidFileType
        }
        return true
    }

    private func ensureSafeDirectory(_ directory: URL) throws {
        var info = stat()
        if lstat(directory.path, &info) != 0 {
            let code = errno
            guard code == ENOENT else {
                throw POSIXError(POSIXErrorCode(rawValue: code) ?? .EIO)
            }
            try FileManager.default.createDirectory(
                at: directory,
                withIntermediateDirectories: true,
                attributes: [.posixPermissions: 0o700]
            )
        }
        _ = try validateExistingDirectory(directory, allowMissing: false)
    }

    private func validateTargetForSave() throws {
        var info = stat()
        guard lstat(fileURL.path, &info) == 0 else {
            let code = errno
            if code == ENOENT { return }
            throw POSIXError(POSIXErrorCode(rawValue: code) ?? .EIO)
        }
        guard (info.st_mode & S_IFMT) == S_IFREG,
              info.st_uid == getuid(),
              info.st_nlink == 1 else {
            throw SettingsStoreError.invalidFileType
        }
    }
}

enum SettingsStoreError: Error, Equatable { case unsupportedVersion, invalidFileType, fileTooLarge }
