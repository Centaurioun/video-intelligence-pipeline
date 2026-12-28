import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

struct BundledSandboxHelpers: Equatable, Sendable {
    let pythonExecutable: String?
    let ffmpegExecutable: String?
    let ffprobeExecutable: String?

    static var current: BundledSandboxHelpers {
        let bundleURL = Bundle.main.bundleURL
        let fm = FileManager.default
        let venvPython = bundleURL.appendingPathComponent("Contents/Resources/venv/bin/python3").path
        let helperPython = bundleURL.appendingPathComponent("Contents/Helpers/python3").path
        let pythonPath = fm.isExecutableFile(atPath: venvPython)
            ? venvPython
            : (fm.isExecutableFile(atPath: helperPython) ? helperPython : nil)
        let ffmpeg = bundleURL.appendingPathComponent("Contents/Helpers/ffmpeg").path
        let ffprobe = bundleURL.appendingPathComponent("Contents/Helpers/ffprobe").path
        return BundledSandboxHelpers(
            pythonExecutable: pythonPath,
            ffmpegExecutable: fm.isExecutableFile(atPath: ffmpeg) ? ffmpeg : nil,
            ffprobeExecutable: fm.isExecutableFile(atPath: ffprobe) ? ffprobe : nil
        )
    }
}

struct ActualPilotRetrievalStartupConfiguration: Equatable, Sendable {
    let configPath: String
    let expectedConfigSHA256: String

    fileprivate var arguments: [(String, String)] {
        [
            ("--actual-pilot-retrieval-config", configPath),
            ("--expected-actual-pilot-retrieval-config-sha256", expectedConfigSHA256),
        ]
    }
}

struct PersonalLocalRetrievalStartupConfiguration: Equatable, Sendable {
    let configPath: String
    fileprivate var arguments: [(String, String)] {
        [("--personal-local-retrieval-config", configPath)]
    }
}

struct BridgeStartupSettings: Equatable, Sendable {
    var pythonPath: String = ""
    var projectRoot: String = ""
    var manifestPath: String = ""
    var indexRoot: String = ""
    var modelProfilePath: String = ""
    var sourceManifestPaths: [String] = []
    var expectedAttestationSHA256: String = ""
    var allowedInventoryRoot: String = ""
    var attributeVerifiedOccurrences: Bool = true
    var hybridConfigPath: String = ""
    var videoConfigPath: String = ""
    var realEG2ModelRoot: String = ""
    var realEG2ReceiptPath: String = ""
    var expectedRealEG2ReceiptSHA256: String = ""
    var localV2Selected: Bool = false
    var localV2ConfigPath: String = ""
    var expectedLocalV2ConfigSHA256: String = ""
    var mediaPresentationConfigPath: String = ""
    var expectedMediaPresentationConfigSHA256: String = ""
    var personalLocalLibrarySearchConfiguration: PersonalLocalLibrarySearchStartupConfiguration?
    var actualPilotRetrievalConfiguration: ActualPilotRetrievalStartupConfiguration? = nil
    var personalLocalRetrievalConfiguration: PersonalLocalRetrievalStartupConfiguration? = nil
    var developmentRuntimeOverride: Bool = false
    var workspaceRoot: String = ""
    var syntheticRecoveryConfigPath: String = ""
    var allowHostWorkspaceFallback: Bool = false
}

struct PersonalLocalLibrarySearchStartupConfiguration: Equatable, Sendable {
    let authorizationRecord: String
    let authorizationSHA256: String
    let modelRoot: String
    let modelRevision: String
    let weightsSHA256: String
    let processorDigest: String
    var modelOwnerSocket: String? = nil
    var modelOwnerReleaseJSON: String? = nil

    fileprivate var arguments: [(String, String)] {
        var result = [
            ("--personal-local-library-search-authorization-record", authorizationRecord),
            ("--expected-personal-local-library-search-authorization-sha256", authorizationSHA256),
            ("--personal-local-library-model-root", modelRoot),
            ("--personal-local-library-model-revision", modelRevision),
            ("--personal-local-library-weights-sha256", weightsSHA256),
            ("--personal-local-library-processor-digest", processorDigest),
        ]
        if let modelOwnerSocket, let modelOwnerReleaseJSON {
            result += [
                ("--personal-local-model-owner-socket", modelOwnerSocket),
                ("--personal-local-model-owner-release-json", modelOwnerReleaseJSON),
            ]
        }
        return result
    }

    static func parse(arguments: [String]) -> PersonalLocalLibrarySearchCapability {
        let recognized: Set<String> = [
            "--personal-local-library-search-authorization-record",
            "--expected-personal-local-library-search-authorization-sha256",
            "--personal-local-library-model-root",
            "--personal-local-library-model-revision",
            "--personal-local-library-weights-sha256",
            "--personal-local-library-processor-digest",
            "--personal-local-model-owner-socket",
            "--personal-local-model-owner-release-json",
        ]
        var values: [String: String] = [:]
        var index = 0
        while index < arguments.count {
            let name = arguments[index]
            guard recognized.contains(name) else { index += 1; continue }
            guard index + 1 < arguments.count, !arguments[index + 1].hasPrefix("--"),
                  values[name] == nil else { return .invalid }
            values[name] = arguments[index + 1]
            index += 2
        }
        guard !values.isEmpty else { return .unconfigured }
        guard values.count == 6 || values.count == 8,
              let authorizationRecord = values["--personal-local-library-search-authorization-record"],
              let authorizationSHA256 = values["--expected-personal-local-library-search-authorization-sha256"],
              let modelRoot = values["--personal-local-library-model-root"],
              let modelRevision = values["--personal-local-library-model-revision"],
              let weightsSHA256 = values["--personal-local-library-weights-sha256"],
              let processorDigest = values["--personal-local-library-processor-digest"],
              !authorizationRecord.isEmpty, !modelRoot.isEmpty, !modelRevision.isEmpty, !processorDigest.isEmpty,
              isSHA256(authorizationSHA256), isSHA256(weightsSHA256) else { return .invalid }
        let ownerSocket = values["--personal-local-model-owner-socket"]
        let ownerRelease = values["--personal-local-model-owner-release-json"]
        guard (ownerSocket == nil) == (ownerRelease == nil),
              ownerSocket?.isEmpty != true, ownerRelease?.isEmpty != true else { return .invalid }
        return .configured(PersonalLocalLibrarySearchStartupConfiguration(
            authorizationRecord: authorizationRecord,
            authorizationSHA256: authorizationSHA256,
            modelRoot: modelRoot,
            modelRevision: modelRevision,
            weightsSHA256: weightsSHA256,
            processorDigest: processorDigest,
            modelOwnerSocket: ownerSocket,
            modelOwnerReleaseJSON: ownerRelease
        ))
    }

    private static func isSHA256(_ value: String) -> Bool {
        value.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}

enum PersonalLocalLibrarySearchCapability: Equatable, Sendable {
    case unconfigured
    case invalid
    case configured(PersonalLocalLibrarySearchStartupConfiguration)
    case operationallyAccepted(
        PersonalLocalLibrarySearchStartupConfiguration,
        requestID: String,
        startupContextID: UUID,
        querySHA256: String
    )
    case unavailableOrError(String, PersonalLocalLibrarySearchStartupConfiguration?)

    var startupConfiguration: PersonalLocalLibrarySearchStartupConfiguration? {
        switch self {
        case .configured(let configuration), .operationallyAccepted(let configuration, _, _, _): configuration
        case .unavailableOrError(_, let configuration): configuration
        case .unconfigured, .invalid: nil
        }
    }
}

struct BridgeLaunchConfiguration: Equatable, Sendable {
    let executable: String
    let arguments: [String]
    let environment: [String: String]
}

var discoveryWorkspace: String? {
    Bundle.main.object(forInfoDictionaryKey: "VIPDiscoveryWorkspace") as? String
}

var discoveryWorkspaceRoot: String? {
    Bundle.main.object(forInfoDictionaryKey: "VIPWorkspaceRoot") as? String
}

func resolveWorkspacePreferenceDefaults(arguments: [String], environment: [String: String]) -> UserDefaults? {
    let ephemeralTokens: Set<String> = ["1", "true", "yes", "ephemeral", "in-memory"]
    if arguments.contains("--ephemeral-preferences") {
        return nil
    }
    if let envEphemeral = environment["VIP_EPHEMERAL_PREFERENCES"]?.trimmingCharacters(in: .whitespacesAndNewlines).lowercased(),
       ephemeralTokens.contains(envEphemeral) {
        return nil
    }
    let suiteFlag = "--isolated-preferences-suite"
    var requestedSuite: String?
    if let idx = arguments.firstIndex(of: suiteFlag) {
        let nextIdx = idx + 1
        guard nextIdx < arguments.count else { return nil }
        let value = arguments[nextIdx].trimmingCharacters(in: .whitespacesAndNewlines)
        guard !value.isEmpty, !value.hasPrefix("--") else { return nil }
        requestedSuite = value
    } else if let envSuite = environment["VIP_ISOLATED_PREFERENCES_SUITE"] {
        requestedSuite = envSuite.trimmingCharacters(in: .whitespacesAndNewlines)
    }
    guard let requestedSuite else {
        return .standard
    }
    let lower = requestedSuite.lowercased()
    if requestedSuite.isEmpty || lower == "ephemeral" || lower == "in-memory" {
        return nil
    }
    let forbiddenDomains: Set<String?> = [
        Bundle.main.bundleIdentifier,
        "org.centaurioun.vip.local-discovery",
        "NSGlobalDomain",
        "Apple Global Domain",
        UserDefaults.globalDomain,
    ]
    if forbiddenDomains.contains(requestedSuite) {
        return nil
    }
    return UserDefaults(suiteName: requestedSuite)
}

private func isSafeAbsoluteStartupPath(_ path: String) -> Bool {
    guard !path.isEmpty, path.hasPrefix("/") else { return false }
    return !path.split(separator: "/").contains("..")
}

// Generated qualification is available only in debug builds.
func generatedQualificationFixture(in environment: [String: String]) -> String? {
    #if DEBUG
    return environment["VIP_CP05_FIXTURE"]
    #else
    return nil
    #endif
}

func makeBridgeLaunchConfiguration(settings: BridgeStartupSettings,
                                   parentEnvironment: [String: String],
                                   bundleWorkspace: String? = discoveryWorkspace,
                                   bundleWorkspaceRoot: String? = discoveryWorkspaceRoot,
                                   isSandboxed: Bool = isCurrentProcessKernelSandboxed(),
                                   bundledHelpers: BundledSandboxHelpers = .current) throws -> BridgeLaunchConfiguration {
    try BridgeLaunchPlan(settings: settings, parentEnvironment: parentEnvironment,
                         bundleWorkspace: bundleWorkspace, bundleWorkspaceRoot: bundleWorkspaceRoot,
                         isSandboxed: isSandboxed, bundledHelpers: bundledHelpers).configuration()
}

private struct BridgeLaunchPlan {
    let settings: BridgeStartupSettings
    let parentEnvironment: [String: String]
    let bundleWorkspace: String?
    let bundleWorkspaceRoot: String?
    let isSandboxed: Bool
    let bundledHelpers: BundledSandboxHelpers

    func configuration() throws -> BridgeLaunchConfiguration {
        if generatedQualificationFixture(in: parentEnvironment) != nil && !settings.developmentRuntimeOverride {
            throw BridgeError.invalidArguments
        }
        if let bundleWorkspace { return try personalDesktop(bundleWorkspace) }
        var arguments = try bridgeArguments()
        if settings.developmentRuntimeOverride { return try development(arguments) }
        arguments.removeFirst(2)
        return try installed(arguments)
    }

    func personalDesktop(_ workspace: String) throws -> BridgeLaunchConfiguration {
        guard workspace.hasPrefix("/"), !settings.developmentRuntimeOverride,
              settings.workspaceRoot.isEmpty, settings.syntheticRecoveryConfigPath.isEmpty,
              generatedQualificationFixture(in: parentEnvironment) == nil else { throw BridgeError.invalidArguments }
        let launcher = workspace + "/runtime/current/launchers/vip-runtime.sh"
        var environment = ["VIP_WORKSPACE": workspace, "HOME": NSHomeDirectory(),
                           "PATH": "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "en_US.UTF-8"]
        if isSandboxed {
            if let ffmpeg = bundledHelpers.ffmpegExecutable { environment["VIP_FFMPEG"] = ffmpeg }
            if let ffprobe = bundledHelpers.ffprobeExecutable { environment["VIP_FFPROBE"] = ffprobe }
        }
        return BridgeLaunchConfiguration(executable: "/bin/sh", arguments: [launcher, "personal-desktop"],
            environment: environment)
    }

    func bridgeArguments() throws -> [String] {
        let collections = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("collections.sqlite3").path
        let previewCache = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("preview-cache").path
        let playbackPolicy = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("source-playback-policy.json").path
        var arguments = ["-m", "vip_fvs.bridge", "--manifest", settings.manifestPath,
                         "--index-root", settings.indexRoot]
        try appendRetrieval(to: &arguments)
        appendLocalOptions(to: &arguments)
        arguments += ["--collections-db", collections,
                      "--source-playback-policy", playbackPolicy,
                      "--preview-cache-root", previewCache]
        appendSourceOptions(to: &arguments)
        try appendRecovery(to: &arguments)
        return arguments
    }

    func appendRetrieval(to arguments: inout [String]) throws {
        let usesRealEG2 = !settings.realEG2ModelRoot.isEmpty
            || !settings.realEG2ReceiptPath.isEmpty
            || !settings.expectedRealEG2ReceiptSHA256.isEmpty
        let usesLocalV2 = settings.localV2Selected
            || !settings.localV2ConfigPath.isEmpty
            || !settings.expectedLocalV2ConfigSHA256.isEmpty
        let usesPersonalLocalLibrary = settings.personalLocalLibrarySearchConfiguration != nil
        if let actualPilot = settings.actualPilotRetrievalConfiguration {
            guard !actualPilot.configPath.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  isValidSHA256(actualPilot.expectedConfigSHA256),
                  settings.personalLocalRetrievalConfiguration == nil,
                  !usesRealEG2,
                  !usesLocalV2,
                  !usesPersonalLocalLibrary else {
                throw BridgeError.invalidArguments
            }
            for (name, value) in actualPilot.arguments { arguments += [name, value] }
        } else if let personalLocal = settings.personalLocalRetrievalConfiguration {
            guard !personalLocal.configPath.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  !usesRealEG2, !usesLocalV2, !usesPersonalLocalLibrary else {
                throw BridgeError.invalidArguments
            }
            for (name, value) in personalLocal.arguments { arguments += [name, value] }
        } else if usesRealEG2 {
            if !settings.realEG2ModelRoot.isEmpty {
                arguments += ["--real-eg2-model-root", settings.realEG2ModelRoot]
            }
            if !settings.realEG2ReceiptPath.isEmpty {
                arguments += ["--real-eg2-receipt-json", settings.realEG2ReceiptPath]
            }
            if !settings.expectedRealEG2ReceiptSHA256.isEmpty {
                arguments += ["--expected-real-eg2-receipt-sha256", settings.expectedRealEG2ReceiptSHA256]
            }
        } else {
            arguments += ["--fake-embedder"]
        }
    }

    func appendLocalOptions(to arguments: inout [String]) {
        if settings.localV2Selected { arguments.append("--local-v2-selected") }
        if !settings.localV2ConfigPath.isEmpty {
            arguments += ["--local-v2-config", settings.localV2ConfigPath]
        }
        if !settings.expectedLocalV2ConfigSHA256.isEmpty {
            arguments += ["--expected-local-v2-config-sha256", settings.expectedLocalV2ConfigSHA256]
        }
        if !settings.mediaPresentationConfigPath.isEmpty,
           isValidSHA256(settings.expectedMediaPresentationConfigSHA256) {
            arguments += ["--media-presentation-config", settings.mediaPresentationConfigPath,
                          "--expected-media-presentation-config-sha256", settings.expectedMediaPresentationConfigSHA256]
        }
        if let personalLocalLibrarySearch = settings.personalLocalLibrarySearchConfiguration {
            for (name, value) in personalLocalLibrarySearch.arguments { arguments += [name, value] }
        }
    }

    func appendSourceOptions(to arguments: inout [String]) {
        if settings.attributeVerifiedOccurrences {
            arguments += ["--attribute-verified-occurrences"]
        }
        if !settings.modelProfilePath.isEmpty {
            arguments += ["--model-profile-json", settings.modelProfilePath]
        }
        for sourceManifestPath in settings.sourceManifestPaths where !sourceManifestPath.isEmpty {
            arguments += ["--source-manifest-json", sourceManifestPath]
        }
        if !settings.expectedAttestationSHA256.isEmpty {
            arguments += ["--expected-attestation-sha256", settings.expectedAttestationSHA256]
        }
        if !settings.allowedInventoryRoot.isEmpty {
            arguments += ["--allowed-inventory-root", settings.allowedInventoryRoot]
        }
        if !settings.hybridConfigPath.isEmpty {
            arguments += ["--hybrid-config-json", settings.hybridConfigPath]
        }
        if !settings.videoConfigPath.isEmpty {
            arguments += ["--video-config-json", settings.videoConfigPath]
        }
    }

    func appendRecovery(to arguments: inout [String]) throws {
        let usesPersonalLocalLibrary = settings.personalLocalLibrarySearchConfiguration != nil
        if !settings.syntheticRecoveryConfigPath.isEmpty {
            guard isSafeAbsoluteStartupPath(settings.syntheticRecoveryConfigPath),
                  !usesPersonalLocalLibrary,
                  generatedQualificationFixture(in: parentEnvironment) == nil else {
                throw BridgeError.invalidArguments
            }
            arguments += ["--synthetic-recovery-config", settings.syntheticRecoveryConfigPath]
        }
    }

    func development(_ original: [String]) throws -> BridgeLaunchConfiguration {
        var arguments = original
        #if DEBUG
        guard settings.workspaceRoot.isEmpty,
              !settings.pythonPath.isEmpty, !settings.projectRoot.isEmpty else { throw BridgeError.invalidArguments }
        var environment = [
            "PYTHONPATH": ["\(settings.projectRoot)/src", "\(settings.projectRoot)/experiments"].joined(separator: ":"),
            "PYTHONNOUSERSITE": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        ]
        for key in ["PATH", "TMPDIR", "LANG", "LC_ALL"] {
            if let value = parentEnvironment[key] { environment[key] = value }
        }
        if isSandboxed {
            if environment["VIP_FFMPEG"] == nil, let ffmpeg = bundledHelpers.ffmpegExecutable {
                environment["VIP_FFMPEG"] = ffmpeg
            }
            if environment["VIP_FFPROBE"] == nil, let ffprobe = bundledHelpers.ffprobeExecutable {
                environment["VIP_FFPROBE"] = ffprobe
            }
        }
        var executable = settings.pythonPath
        if isSandboxed, let bundledPython = bundledHelpers.pythonExecutable,
           !settings.pythonPath.hasPrefix(Bundle.main.bundlePath + "/") {
            executable = bundledPython
        }
        executable = try resolveDevelopmentPythonExecutable(executable)
        if let fixture = generatedQualificationFixture(in: parentEnvironment) {
            guard fixture.range(of: #"^/private/tmp/vip-generated-[a-z0-9]+$"#, options: .regularExpression) != nil,
                  settings.indexRoot.isEmpty, settings.manifestPath.isEmpty else { throw BridgeError.invalidArguments }
            environment["PYTHONDONTWRITEBYTECODE"] = "1"
            environment.removeValue(forKey: "PYTHONPATH")
            arguments = ["-I", "-B", "\(settings.projectRoot)/tests/vip_fvs/integration/personal_library_fixture.py",
                         "desktop", fixture]
        }
        return BridgeLaunchConfiguration(executable: executable, arguments: arguments, environment: environment)
        #else
        throw BridgeError.invalidArguments
        #endif
    }

    func resolveWorkspace() throws -> String {
        let roots = [settings.workspaceRoot, bundleWorkspaceRoot, parentEnvironment["VIP_WORKSPACE"]]
        if let path = roots.compactMap({ $0 }).first(where: { !$0.isEmpty }) {
            guard isSafeAbsoluteStartupPath(path) else { throw BridgeError.invalidArguments }
            return path
        }
        #if DEBUG
        guard settings.allowHostWorkspaceFallback
                || parentEnvironment["VIP_ALLOW_HOST_WORKSPACE_FALLBACK"] == "1" else {
            throw BridgeError.invalidArguments
        }
        return FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("VIP-Workspace", isDirectory: true).path
        #else
        throw BridgeError.invalidArguments
        #endif
    }

    func installed(_ arguments: [String]) throws -> BridgeLaunchConfiguration {
        let workspacePath = try resolveWorkspace()
        let launcher = URL(fileURLWithPath: workspacePath, isDirectory: true)
            .appendingPathComponent("runtime/current/launchers/vip-runtime.sh").path
        var environment = [
            "VIP_WORKSPACE": workspacePath,
            "PYTHONNOUSERSITE": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        ]
        for key in ["PATH", "TMPDIR", "LANG", "LC_ALL"] {
            if let value = parentEnvironment[key] { environment[key] = value }
        }
        if isSandboxed {
            if environment["VIP_FFMPEG"] == nil, let ffmpeg = bundledHelpers.ffmpegExecutable {
                environment["VIP_FFMPEG"] = ffmpeg
            }
            if environment["VIP_FFPROBE"] == nil, let ffprobe = bundledHelpers.ffprobeExecutable {
                environment["VIP_FFPROBE"] = ffprobe
            }
        }
        return BridgeLaunchConfiguration(executable: "/bin/sh", arguments: [launcher, "desktop"] + arguments,
                                         environment: environment)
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
        let singleFlags: Set<String> = [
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
        let sourceManifestFlag = "--source-manifest-json"
        var singleValues: [String: String] = [:]
        var sourceManifestPaths: [String] = []
        var sawRecognizedFlag = false
        var developmentRuntimeOverride = false
        var allowHostWorkspaceFallback = false
        var attributeVerifiedOccurrences: Bool?
        var index = 0
        while index < arguments.count {
            let flag = arguments[index]
            if flag == "--development-runtime" {
                guard !developmentRuntimeOverride else { return nil }
                developmentRuntimeOverride = true
                sawRecognizedFlag = true
                index += 1
            } else if flag == "--allow-host-workspace-fallback" {
                guard !allowHostWorkspaceFallback else { return nil }
                allowHostWorkspaceFallback = true
                sawRecognizedFlag = true
                index += 1
            } else if flag == "--attribute-verified-occurrences" {
                guard attributeVerifiedOccurrences == nil else { return nil }
                attributeVerifiedOccurrences = true
                sawRecognizedFlag = true
                index += 1
            } else if singleFlags.contains(flag) {
                sawRecognizedFlag = true
                guard index + 1 < arguments.count else { return nil }
                let value = arguments[index + 1]
                guard !value.isEmpty, !value.hasPrefix("--"), singleValues[flag] == nil else { return nil }
                if (flag == "--expected-attestation-sha256" || flag == "--expected-actual-pilot-retrieval-config-sha256"),
                   !isValidSHA256(value) { return nil }
                if (flag == "--workspace-root" || flag == "--synthetic-recovery-config"),
                   !isSafeAbsoluteStartupPath(value) { return nil }
                singleValues[flag] = value
                index += 2
            } else if flag == sourceManifestFlag {
                sawRecognizedFlag = true
                guard index + 1 < arguments.count else { return nil }
                let value = arguments[index + 1]
                guard !value.isEmpty, !value.hasPrefix("--") else { return nil }
                sourceManifestPaths.append(value)
                index += 2
            } else {
                index += 1
            }
        }
        guard sawRecognizedFlag else { return nil }
        let actualPilotConfigPath = singleValues["--actual-pilot-retrieval-config"]
        let actualPilotConfigSHA256 = singleValues["--expected-actual-pilot-retrieval-config-sha256"]
        let actualPilotConfiguration: ActualPilotRetrievalStartupConfiguration?
        switch (actualPilotConfigPath, actualPilotConfigSHA256) {
        case (nil, nil):
            actualPilotConfiguration = nil
        case let (path?, digest?):
            guard !path.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  isValidSHA256(digest) else { return nil }
            actualPilotConfiguration = ActualPilotRetrievalStartupConfiguration(
                configPath: path,
                expectedConfigSHA256: digest
            )
        default:
            return nil
        }
        let personalPath = singleValues["--personal-local-retrieval-config"]
        let personalConfiguration: PersonalLocalRetrievalStartupConfiguration?
        if let personalPath {
            guard actualPilotConfiguration == nil,
                  !personalPath.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
            personalConfiguration = PersonalLocalRetrievalStartupConfiguration(configPath: personalPath)
        } else {
            personalConfiguration = nil
        }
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
            actualPilotRetrievalConfiguration: actualPilotConfiguration,
            personalLocalRetrievalConfiguration: personalConfiguration,
            developmentRuntimeOverride: developmentRuntimeOverride,
            workspaceRoot: workspaceRoot,
            syntheticRecoveryConfigPath: singleValues["--synthetic-recovery-config"] ?? "",
            allowHostWorkspaceFallback: allowHostWorkspaceFallback,
            attributeVerifiedOccurrences: attributeVerifiedOccurrences
        )
    }
}

func makeBridgeLaunchConfiguration(python: String, projectRoot: String, manifest: String,
                                   indexRoot: String, modelProfile: String,
                                   hybridConfigPath: String = "",
                                   videoConfigPath: String = "",
                                   parentEnvironment: [String: String]) -> BridgeLaunchConfiguration {
    try! makeBridgeLaunchConfiguration(
        settings: BridgeStartupSettings(
            pythonPath: python,
            projectRoot: projectRoot,
            manifestPath: manifest,
            indexRoot: indexRoot,
            modelProfilePath: modelProfile,
            hybridConfigPath: hybridConfigPath,
            videoConfigPath: videoConfigPath
        ),
        parentEnvironment: parentEnvironment
    )
}
