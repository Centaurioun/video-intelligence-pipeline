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
    let fileURL: URL

    init(fileURL: URL) { self.fileURL = fileURL }

    static func applicationDefault(bundleIdentifier: String = Bundle.main.bundleIdentifier ?? "VIPDesktop") throws -> DesktopSettingsStore {
        let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        return DesktopSettingsStore(fileURL: support.appendingPathComponent(bundleIdentifier, isDirectory: true).appendingPathComponent("settings.json"))
    }

    func load() throws -> DesktopSettingsDocument? {
        guard FileManager.default.fileExists(atPath: fileURL.path) else { return nil }
        let attributes = try FileManager.default.attributesOfItem(atPath: fileURL.path)
        guard attributes[.type] as? FileAttributeType == .typeRegular else {
            throw SettingsStoreError.invalidFileType
        }
        let data = try Data(contentsOf: fileURL, options: [.mappedIfSafe])
        return try JSONDecoder().decode(DesktopSettingsDocument.self, from: data)
    }

    func save(_ settings: DesktopSettingsDocument) throws {
        guard settings.schemaVersion == 1 else { throw SettingsStoreError.unsupportedVersion }
        let directory = fileURL.deletingLastPathComponent()
        if !FileManager.default.fileExists(atPath: directory.path) {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                                                    attributes: [.posixPermissions: 0o700])
        }
        let directoryAttributes = try FileManager.default.attributesOfItem(atPath: directory.path)
        guard directoryAttributes[.type] as? FileAttributeType == .typeDirectory else {
            throw SettingsStoreError.invalidFileType
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        var data = try encoder.encode(settings)
        data.append(0x0a)
        try data.write(to: fileURL, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: fileURL.path)
    }

    func clear() throws {
        guard FileManager.default.fileExists(atPath: fileURL.path) else { return }
        guard fileURL.withUnsafeFileSystemRepresentation({ path in path.map { unlink($0) } ?? -1 }) == 0 else {
            throw POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
        }
    }
}

enum SettingsStoreError: Error { case unsupportedVersion, invalidFileType }
