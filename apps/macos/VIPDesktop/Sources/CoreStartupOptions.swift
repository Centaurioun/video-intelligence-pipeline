import Foundation

struct CoreStartupOptions {
    private(set) var values: [String: String] = [:]
    private(set) var manifests: [String] = []
    private(set) var switches: Set<String> = []
    private static let toggles: Set<String> = [
        "--development-runtime", "--allow-host-workspace-fallback", "--attribute-verified-occurrences",
    ]
    private static let singleFlags: Set<String> = [
        "--python-path",
        "--project-root",
        "--manifest-path",
        "--index-root",
        "--allowed-inventory-root",
        "--expected-attestation-sha256",
        "--model-profile-json",
        "--hybrid-config-json",
        "--video-config-json",
        "--actual-pilot-retrieval-config",
        "--expected-actual-pilot-retrieval-config-sha256",
        "--personal-local-retrieval-config",
        "--workspace-root",
        "--synthetic-recovery-config",
    ]

    init?(_ arguments: [String]) {
        var tokens = arguments.makeIterator()
        while let flag = tokens.next() {
            if Self.toggles.contains(flag) {
                guard switches.insert(flag).inserted else { return nil }
                continue
            }
            guard Self.singleFlags.contains(flag) || flag == "--source-manifest-json" else { continue }
            guard let value = tokens.next(), record(flag, value) else { return nil }
        }
        if values.isEmpty && manifests.isEmpty && switches.isEmpty { return nil }
    }

    private mutating func record(_ flag: String, _ value: String) -> Bool {
        guard !value.isEmpty, !value.hasPrefix("--"), values[flag] == nil else { return false }
        switch flag {
        case "--source-manifest-json":
            manifests.append(value)
            return true
        case "--expected-attestation-sha256", "--expected-actual-pilot-retrieval-config-sha256":
            guard isValidSHA256(value) else { return false }
        case "--workspace-root", "--synthetic-recovery-config":
            guard isSafeAbsoluteStartupPath(value) else { return false }
        default: break
        }
        values[flag] = value
        return true
    }

    var retrieval: (pilot: ActualPilotRetrievalStartupConfiguration?, local: PersonalLocalRetrievalStartupConfiguration?)? {
        let pilot = values["--actual-pilot-retrieval-config"]
        let digest = values["--expected-actual-pilot-retrieval-config-sha256"]
        let local = values["--personal-local-retrieval-config"]
        switch (pilot, digest, local) {
        case (nil, nil, nil): return (nil, nil)
        case (let path?, let hash?, nil):
            guard !path.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
            return (ActualPilotRetrievalStartupConfiguration(configPath: path, expectedConfigSHA256: hash), nil)
        case (nil, nil, let path?):
            guard !path.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
            return (nil, PersonalLocalRetrievalStartupConfiguration(configPath: path))
        default: return nil
        }
    }
}

struct MediaPresentationStartupConfiguration: Equatable, Sendable {
    let configPath: String
    let configSHA256: String

    static func parse(arguments: [String]) -> MediaPresentationStartupConfiguration? {
        let pathFlag = "--media-presentation-config"
        let digestFlag = "--expected-media-presentation-config-sha256"
        var values: [String: String] = [:]
        var index = 0
        while index < arguments.count {
            let flag = arguments[index]
            guard flag == pathFlag || flag == digestFlag else { index += 1; continue }
            guard index + 1 < arguments.count, !arguments[index + 1].hasPrefix("--"), values[flag] == nil else { return nil }
            values[flag] = arguments[index + 1]
            index += 2
        }
        guard values.count == 2, let path = values[pathFlag], !path.isEmpty,
              let digest = values[digestFlag], isValidSHA256(digest) else { return nil }
        return MediaPresentationStartupConfiguration(configPath: path, configSHA256: digest)
    }
}

struct CoreBridgeStartupConfiguration: Equatable, Sendable {
    var pythonPath: String = ""
    var projectRoot: String = ""
    var manifestPath: String = ""
    var indexRoot: String = ""
    var sourceManifestPaths: [String] = []
    var allowedInventoryRoot: String = ""
    var expectedAttestationSHA256: String = ""
    var modelProfilePath: String = ""
    var hybridConfigPath: String = ""
    var videoConfigPath: String = ""
    var actualPilotRetrievalConfiguration: ActualPilotRetrievalStartupConfiguration? = nil
    var personalLocalRetrievalConfiguration: PersonalLocalRetrievalStartupConfiguration? = nil
    var developmentRuntimeOverride: Bool = false
    var workspaceRoot: String = ""
    var syntheticRecoveryConfigPath: String = ""
    var allowHostWorkspaceFallback: Bool = false
    var attributeVerifiedOccurrences: Bool? = nil

    static func parse(arguments: [String]) -> CoreBridgeStartupConfiguration? {
        guard let parsed = CoreStartupOptions(arguments) else { return nil }
        let singleValues = parsed.values
        let sourceManifestPaths = parsed.manifests
        let developmentRuntimeOverride = parsed.switches.contains("--development-runtime")
        let allowHostWorkspaceFallback = parsed.switches.contains("--allow-host-workspace-fallback")
        let attributeVerifiedOccurrences: Bool? = parsed.switches.contains("--attribute-verified-occurrences") ? true : nil
        guard let retrieval = parsed.retrieval else { return nil }
        let workspaceRoot = singleValues["--workspace-root"] ?? ""
        if developmentRuntimeOverride && !workspaceRoot.isEmpty { return nil }
        return CoreBridgeStartupConfiguration(
            pythonPath: singleValues["--python-path"] ?? "",
            projectRoot: singleValues["--project-root"] ?? "",
            manifestPath: singleValues["--manifest-path"] ?? "",
            indexRoot: singleValues["--index-root"] ?? "",
            sourceManifestPaths: sourceManifestPaths,
            allowedInventoryRoot: singleValues["--allowed-inventory-root"] ?? "",
            expectedAttestationSHA256: singleValues["--expected-attestation-sha256"] ?? "",
            modelProfilePath: singleValues["--model-profile-json"] ?? "",
            hybridConfigPath: singleValues["--hybrid-config-json"] ?? "",
            videoConfigPath: singleValues["--video-config-json"] ?? "",
            actualPilotRetrievalConfiguration: retrieval.pilot,
            personalLocalRetrievalConfiguration: retrieval.local,
            developmentRuntimeOverride: developmentRuntimeOverride,
            workspaceRoot: workspaceRoot,
            syntheticRecoveryConfigPath: singleValues["--synthetic-recovery-config"] ?? "",
            allowHostWorkspaceFallback: allowHostWorkspaceFallback,
            attributeVerifiedOccurrences: attributeVerifiedOccurrences
        )
    }
}
