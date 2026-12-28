import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

let maximumBridgeLineBytes = 65_536

private final class BridgeIOWorkBox<Value>: @unchecked Sendable {
    let work: () throws -> Value
    init(_ work: @escaping () throws -> Value) { self.work = work }
}

struct BridgeCorrelatedExchange: Sendable {
    let requestID: String
    let data: Data
}

private final class BridgeRequestArgumentsBox: @unchecked Sendable {
    let arguments: [String: Any]
    init(_ arguments: [String: Any]) { self.arguments = arguments }
}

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

private final class ActiveSecurityScopedLeases: @unchecked Sendable {
    private let lock = NSLock()
    private var bridgeLease: SecurityScopedAccessLease?
    private var playbackLease: SecurityScopedAccessLease?

    func replaceBridgeLease(_ next: SecurityScopedAccessLease?) {
        lock.lock()
        let previous = bridgeLease
        bridgeLease = next
        lock.unlock()
        previous?.release()
    }

    func replacePlaybackLease(_ next: SecurityScopedAccessLease?) {
        lock.lock()
        let previous = playbackLease
        if previous === next {
            lock.unlock()
            return
        }
        playbackLease = next
        lock.unlock()
        previous?.release()
    }

    func releaseAll() {
        lock.lock()
        let prevBridge = bridgeLease
        let prevPlayback = playbackLease
        bridgeLease = nil
        playbackLease = nil
        lock.unlock()
        prevPlayback?.release()
        prevBridge?.release()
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
    if generatedQualificationFixture(in: parentEnvironment) != nil && !settings.developmentRuntimeOverride {
        throw BridgeError.invalidArguments
    }
    if let workspace = bundleWorkspace {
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
    let collections = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("collections.sqlite3").path
    let previewCache = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("preview-cache").path
    let playbackPolicy = URL(fileURLWithPath: settings.indexRoot).appendingPathComponent("source-playback-policy.json").path
    var arguments = ["-m", "vip_fvs.bridge", "--manifest", settings.manifestPath,
                     "--index-root", settings.indexRoot]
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
    arguments += ["--collections-db", collections,
                  "--source-playback-policy", playbackPolicy,
                  "--preview-cache-root", previewCache]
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
    if !settings.syntheticRecoveryConfigPath.isEmpty {
        guard isSafeAbsoluteStartupPath(settings.syntheticRecoveryConfigPath),
              !usesPersonalLocalLibrary,
              generatedQualificationFixture(in: parentEnvironment) == nil else {
            throw BridgeError.invalidArguments
        }
        arguments += ["--synthetic-recovery-config", settings.syntheticRecoveryConfigPath]
    }
    if settings.developmentRuntimeOverride {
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
    arguments.removeFirst(2)
    let workspacePath: String
    if !settings.workspaceRoot.isEmpty {
        guard isSafeAbsoluteStartupPath(settings.workspaceRoot) else { throw BridgeError.invalidArguments }
        workspacePath = settings.workspaceRoot
    } else if let bundleWorkspaceRoot, !bundleWorkspaceRoot.isEmpty {
        guard isSafeAbsoluteStartupPath(bundleWorkspaceRoot) else { throw BridgeError.invalidArguments }
        workspacePath = bundleWorkspaceRoot
    } else if let envWorkspace = parentEnvironment["VIP_WORKSPACE"], !envWorkspace.isEmpty {
        guard isSafeAbsoluteStartupPath(envWorkspace) else { throw BridgeError.invalidArguments }
        workspacePath = envWorkspace
    } else {
        #if DEBUG
        guard settings.allowHostWorkspaceFallback
                || parentEnvironment["VIP_ALLOW_HOST_WORKSPACE_FALLBACK"] == "1" else {
            throw BridgeError.invalidArguments
        }
        workspacePath = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("VIP-Workspace", isDirectory: true).path
        #else
        throw BridgeError.invalidArguments
        #endif
    }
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

struct BridgeEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: BridgeResult?
}

private struct RawMediaEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let result: JSONValue?
}

private struct MediaAckPayload: Decodable {
    let status: String
    let query_id: String?
    let accepted_hit_count: Int?
}

enum PersonalPreviewImageResult {
    case available(NSImage)
    case unavailable
    case failed(String)
}

private struct MediaManifestPayload: Decodable {
    let status: String
    let scope: MediaScope
    let samples: [MediaSample]
    let manifest_commitment_sha256: String
    let physical_sample_count: Int?
    let rendition_count: Int?
    let limit: Int?
    let offset: Int?
    let next_offset: Int?
}

private struct MediaCatalogItemPayload: Decodable {
    let source_key: SourceKey?
}

private struct MediaCatalogPayload: Decodable {
    let status: String
    let items: [MediaCatalogItemPayload]
    let filtered_count: Int
    let offset: Int
    let next_offset: Int?
}

private struct MediaImagePayload: Decodable {
    let status: String
    let scope: MediaScope
    let sample: MediaSample
    let manifest_commitment_sha256: String
    let image_bytes_base64: String
    let image_byte_length: Int
}

struct RawBridgeTransportEnvelope: Decodable {
    let protocol_version: Int
    let request_id: String?
    let status: String
    let error_code: String?
    let result: PersonalLocalJSONValue?
}

private enum BridgeJSONValidationError: Error {
    case duplicateKey
    case malformed
}

private struct BridgeJSONSpanScanner {
    private static let maximumNestingDepth = 64
    private let bytes: [UInt8]
    private var index = 0

    init(_ data: Data) { bytes = Array(data) }

    mutating func resultSpan(required: Bool = true) throws -> Range<Int>? {
        skipWhitespace()
        guard peek == 0x7b else { throw BridgeJSONValidationError.malformed }
        let span = try object(capturingResult: true, depth: 0).result
        skipWhitespace()
        guard index == bytes.count else { throw BridgeJSONValidationError.malformed }
        if required && span == nil { throw BridgeJSONValidationError.malformed }
        return span
    }

    private var peek: UInt8? { index < bytes.count ? bytes[index] : nil }

    private mutating func skipWhitespace() {
        while let byte = peek, byte == 0x20 || byte == 0x09 || byte == 0x0a || byte == 0x0d { index += 1 }
    }

    private mutating func object(capturingResult: Bool = false, depth: Int) throws -> (end: Int, result: Range<Int>?) {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        guard consume(0x7b) else { throw BridgeJSONValidationError.malformed }
        skipWhitespace()
        var keys = Set<String>()
        var resultSpan: Range<Int>?
        if consume(0x7d) { return (index, nil) }
        while true {
            skipWhitespace()
            let keyBytes = try stringToken()
            let key = try JSONDecoder().decode(String.self, from: Data(keyBytes))
            guard keys.insert(key).inserted else { throw BridgeJSONValidationError.duplicateKey }
            skipWhitespace()
            guard consume(0x3a) else { throw BridgeJSONValidationError.malformed }
            skipWhitespace()
            let start = index
            let end = try value(depth: depth + 1)
            if capturingResult && key == "result" { resultSpan = start..<end }
            skipWhitespace()
            if consume(0x7d) { return (index, resultSpan) }
            guard consume(0x2c) else { throw BridgeJSONValidationError.malformed }
        }
    }

    private mutating func array(depth: Int) throws -> Int {
        guard depth <= Self.maximumNestingDepth else { throw BridgeJSONValidationError.malformed }
        guard consume(0x5b) else { throw BridgeJSONValidationError.malformed }
        skipWhitespace()
        if consume(0x5d) { return index }
        while true {
            _ = try value(depth: depth + 1)
            skipWhitespace()
            if consume(0x5d) { return index }
            guard consume(0x2c) else { throw BridgeJSONValidationError.malformed }
        }
    }

    private mutating func value(depth: Int) throws -> Int {
        skipWhitespace()
        switch peek {
        case 0x7b: return try object(depth: depth).end
        case 0x5b: return try array(depth: depth)
        case 0x22: _ = try stringToken(); return index
        case nil: throw BridgeJSONValidationError.malformed
        default:
            let start = index
            while let byte = peek,
                  byte != 0x20 && byte != 0x09 && byte != 0x0a && byte != 0x0d
                    && byte != 0x2c && byte != 0x5d && byte != 0x7d { index += 1 }
            guard index > start,
                  (try? JSONDecoder().decode(PersonalLocalJSONValue.self, from: Data(bytes[start..<index]))) != nil else {
                throw BridgeJSONValidationError.malformed
            }
            return index
        }
    }

    private mutating func stringToken() throws -> [UInt8] {
        let start = index
        guard consume(0x22) else { throw BridgeJSONValidationError.malformed }
        while let byte = peek {
            index += 1
            if byte == 0x5c {
                guard peek != nil else { throw BridgeJSONValidationError.malformed }
                index += 1
            } else if byte == 0x22 {
                return Array(bytes[start..<index])
            } else if byte < 0x20 {
                throw BridgeJSONValidationError.malformed
            }
        }
        throw BridgeJSONValidationError.malformed
    }

    private mutating func consume(_ byte: UInt8) -> Bool {
        guard peek == byte else { return false }
        index += 1
        return true
    }
}

private struct PersonalLocalB22SearchPayload: Decodable {
    let query_id: String
    let snapshot_sha256: String
    let query_sha256: String
    let compatibility_sha256: String
    let hits: [PersonalLocalSearchHit]
}

func decodePersonalLocalSearchResponse(
    from data: Data, expectedRequestID: String, submittedQuery: String, requestedTopK: Int? = nil
) throws -> PersonalLocalSearchResponse {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard envelope.protocol_version == 1, envelope.request_id == expectedRequestID else {
        throw BridgeError.responseMismatch
    }
    guard ["OK", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
        throw BridgeError.invalidEnvelope
    }
    if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }
    if envelope.status == "ERROR" || envelope.status == "UNAVAILABLE" {
        if case let .object(resultObject)? = envelope.result,
           case let .string(operationStatus)? = resultObject["status"],
           operationStatus == envelope.status {
            if case let .string(code)? = resultObject["error_code"] { throw BridgeError.operationFailure(code) }
            throw BridgeError.operationFailure(operationStatus)
        }
        throw BridgeError.transportFailure(envelope.status)
    }
    guard let resultSpan else { throw BridgeError.invalidPayload }
    guard envelope.status == "OK",
          let resultValue = envelope.result,
          case let .object(resultObject) = resultValue,
          Set(resultObject.keys) == Set(["query_id", "snapshot_sha256", "query_sha256",
                                         "compatibility_sha256", "hits"]) else { throw BridgeError.invalidPayload }
    let rawResult = Data(Array(data)[resultSpan])
    try validatePersonalLocalIntegerFields(in: rawResult)
    let payload = try JSONDecoder().decode(PersonalLocalB22SearchPayload.self, from: rawResult)
    let response = PersonalLocalSearchResponse(
        status: "OK", error_code: nil, query: nil,
        query_id: payload.query_id, snapshot_sha256: payload.snapshot_sha256,
        query_sha256: payload.query_sha256, compatibility_sha256: payload.compatibility_sha256,
        hits: payload.hits
    )
    let submittedDigest = SHA256.hash(data: Data(submittedQuery.utf8))
        .map { String(format: "%02x", $0) }.joined()
    guard response.status == "OK",
          let queryID = response.query_id, !queryID.isEmpty,
          isValidSHA256(response.snapshot_sha256 ?? ""),
          isValidSHA256(response.compatibility_sha256 ?? ""),
          response.query_sha256 == submittedDigest,
          isValidSHA256(response.query_sha256 ?? ""),
          response.hits.count <= (requestedTopK ?? 100) else {
        throw BridgeError.invalidPayload
    }
    for (index, hit) in response.hits.enumerated() {
        guard hit.rank == index + 1, hit.score.isFinite, (-1...1).contains(hit.score),
              !hit.generation_id.isEmpty, !hit.revision_id.isEmpty, hit.row_id >= 0,
              hit.expected_ordinal >= 0, !hit.window_fingerprint.isEmpty,
              !hit.occurrence_id.isEmpty, !hit.source_revision_id.isEmpty,
              isValidSHA256(hit.source_sha256), hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive, hit.timebase_num > 0, hit.timebase_den > 0,
              !hit.processor_receipt.isEmpty, !hit.policy.isEmpty,
              ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"].contains(hit.evidence_class) else {
            throw BridgeError.invalidPayload
        }
    }
    return response
}

private func validatePersonalLocalIntegerFields(in resultData: Data) throws {
    guard let object = try JSONSerialization.jsonObject(with: resultData) as? [String: Any],
          let rawHits = object["hits"] as? [[String: Any]] else { throw BridgeError.invalidPayload }
    let exactHitFields: Set<String> = [
        "rank", "score", "generation_id", "revision_id", "row_id", "expected_ordinal",
        "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256",
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
        "processor_receipt", "policy", "evidence_class", "binding_eligible",
    ]
    let integerFields = ["rank", "row_id", "expected_ordinal", "stream_index", "start_pts",
                         "end_pts_exclusive", "timebase_num", "timebase_den"]
    for hit in rawHits {
        guard Set(hit.keys) == exactHitFields else { throw BridgeError.invalidPayload }
        for field in integerFields {
            guard let number = hit[field] as? NSNumber,
                  CFGetTypeID(number) != CFBooleanGetTypeID(),
                  !["f", "d"].contains(String(cString: number.objCType)) else {
                throw BridgeError.invalidPayload
            }
        }
    }
}

func decodeActualPilotVideoSearchResponse(
    from data: Data, expectedRequestID: String, requestedTopK: Int? = nil
) throws -> BridgeEnvelope {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let rawEnvelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard rawEnvelope.protocol_version == 1, rawEnvelope.request_id == expectedRequestID,
          ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(rawEnvelope.status) else {
        throw BridgeError.responseMismatch
    }
    if let errorCode = rawEnvelope.error_code { throw BridgeError.transportFailure(errorCode) }
    if rawEnvelope.status == "ERROR" || rawEnvelope.status == "UNAVAILABLE" {
        if case let .object(resultObject)? = rawEnvelope.result,
           case let .string(operationStatus)? = resultObject["status"],
           operationStatus == rawEnvelope.status {
            if case let .string(code)? = resultObject["error_code"], !code.isEmpty {
                throw BridgeError.operationFailure(code)
            }
            throw BridgeError.operationFailure(operationStatus)
        }
        throw BridgeError.transportFailure(rawEnvelope.status)
    }
    guard let resultSpan else { throw BridgeError.invalidPayload }
    let rawResult = Data(Array(data)[resultSpan])
    try validateActualPilotVideoIntegerFields(in: rawResult)
    let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
    guard let hits = envelope.result?.hits, hits.count <= (requestedTopK ?? 100) else {
        throw BridgeError.invalidPayload
    }
    let validEvidenceClasses: Set<String> = [
        "MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE",
    ]
    for (index, hit) in hits.enumerated() {
        let effectiveGenerationID = hit.generation_id.isEmpty ? (envelope.result?.generation_id ?? "") : hit.generation_id
        let effectiveRevisionID = hit.revision_id.isEmpty ? (envelope.result?.revision_id ?? "") : hit.revision_id
        guard hit.rank == index + 1,
              hit.score.isFinite,
              !effectiveGenerationID.isEmpty,
              !effectiveRevisionID.isEmpty,
              !hit.window_fingerprint.isEmpty,
              isValidSHA256(hit.source_sha256),
              hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive,
              hit.timebase_num > 0,
              hit.timebase_den > 0,
              validEvidenceClasses.contains(hit.evidence_class) else {
            throw BridgeError.invalidPayload
        }
    }
    return envelope
}

private func validateActualPilotVideoIntegerFields(in resultData: Data) throws {
    guard let object = try JSONSerialization.jsonObject(with: resultData) as? [String: Any],
          let rawHits = object["hits"] as? [[String: Any]] else { throw BridgeError.invalidPayload }
    let requiredIntegerFields = [
        "rank", "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    ]
    let optionalIntegerFields = ["vector_row_id", "row_id", "expected_ordinal"]
    for hit in rawHits {
        for field in requiredIntegerFields {
            guard let number = hit[field] as? NSNumber,
                  CFGetTypeID(number) != CFBooleanGetTypeID(),
                  !["f", "d"].contains(String(cString: number.objCType)) else {
                throw BridgeError.invalidPayload
            }
        }
        for field in optionalIntegerFields where hit[field] != nil {
            guard let number = hit[field] as? NSNumber,
                  CFGetTypeID(number) != CFBooleanGetTypeID(),
                  !["f", "d"].contains(String(cString: number.objCType)) else {
                throw BridgeError.invalidPayload
            }
        }
    }
}

func decodePersonalLocalPlaybackResponse(
    from data: Data, expectedRequestID: String, occurrenceID: String, sourceRevisionID: String
) throws -> PersonalLocalPlaybackResponse {
    guard data.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
    var scanner = BridgeJSONSpanScanner(data)
    let resultSpan = try scanner.resultSpan(required: false)
    let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: data)
    guard envelope.protocol_version == 1, envelope.request_id == expectedRequestID,
          ["OK", "UNAVAILABLE", "ERROR"].contains(envelope.status) else {
        throw BridgeError.responseMismatch
    }
    if let errorCode = envelope.error_code { throw BridgeError.transportFailure(errorCode) }
    guard let resultSpan else { throw BridgeError.transportFailure(envelope.status) }
    let response = try JSONDecoder().decode(
        PersonalLocalPlaybackResponse.self, from: Data(Array(data)[resultSpan])
    )
    guard response.status == envelope.status else { throw BridgeError.invalidPayload }
    if response.status == "ERROR" || response.status == "UNAVAILABLE" {
        throw BridgeError.operationFailure(response.error_code ?? response.status)
    }
    guard response.status == "OK", response.availability == "AVAILABLE",
          response.error_code == nil,
          response.occurrence_id == occurrenceID,
          response.occurrence_identity_state == "VERIFIED",
          response.custody_state == "PRESERVED",
          response.source_revision_id == sourceRevisionID,
          response.playback_identity_continuity == "NOT_ESTABLISHED",
          let locator = response.source_locator, locator.hasPrefix("/") else {
        throw BridgeError.invalidPayload
    }
    return response
}

func sourceIdentityPlaybackArguments(occurrenceID: String, sourceRevisionID: String) -> [String: String] {
    ["occurrence_id": occurrenceID, "source_revision_id": sourceRevisionID]
}

/// Converts source-native PTS to seconds using the declared rational timebase.
/// This does not infer nominal frame rate or alter the source coordinates.
func sourcePTSAsCMTime(pts: Int, timebaseNumerator: Int, timebaseDenominator: Int) -> CMTime? {
    guard timebaseNumerator > 0, timebaseDenominator > 0,
          timebaseNumerator <= Int(Int32.max), timebaseDenominator <= Int(Int32.max) else { return nil }
    let ticks = CMTime(value: Int64(pts), timescale: Int32(timebaseDenominator))
    let time = CMTimeMultiplyByRatio(ticks, multiplier: Int32(timebaseNumerator), divisor: 1)
    return CMTIME_IS_NUMERIC(time) ? time : nil
}

@MainActor
final class PythonBridgePersonalLocalDiscoveryClient: PersonalLocalDiscoveryClient {
    private let bridge: PythonBridge
    private let settings: BridgeStartupSettings
    private let startupContextID: UUID
    private let onSearchStarted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration) -> Void)?
    private let onSearchAccepted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String, String) -> Void)?
    private let onSearchUnavailable: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String) -> Void)?

    init(
        bridge: PythonBridge,
        settings: BridgeStartupSettings,
        startupContextID: UUID = UUID(),
        onSearchStarted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration) -> Void)? = nil,
        onSearchAccepted: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String, String) -> Void)? = nil,
        onSearchUnavailable: (@MainActor (UUID, UUID, PersonalLocalLibrarySearchStartupConfiguration, String) -> Void)? = nil
    ) {
        self.bridge = bridge
        self.settings = settings
        self.startupContextID = startupContextID
        self.onSearchStarted = onSearchStarted
        self.onSearchAccepted = onSearchAccepted
        self.onSearchUnavailable = onSearchUnavailable
    }

    func searchPersonalLocalLibrary(query: String, topK: Int) async throws -> PersonalLocalSearchResponse {
        guard let configuration = settings.personalLocalLibrarySearchConfiguration else { throw BridgeError.invalidPayload }
        let operationID = UUID()
        onSearchStarted?(operationID, startupContextID, configuration)
        let bridge = self.bridge
        let settings = self.settings
        do {
            let (requestID, data) = try await Task.detached {
                return try await bridge.performOnIOWorker {
                    try bridge.searchPersonalLocalLibrary(query: query, topK: topK, settings: settings)
                }
            }.value
            let response = try decodePersonalLocalSearchResponse(
                from: data, expectedRequestID: requestID, submittedQuery: query, requestedTopK: topK
            )
            let queryDigest = querySHA256(query)
            guard response.query_sha256 == queryDigest else { throw BridgeError.invalidPayload }
            onSearchAccepted?(operationID, startupContextID, configuration, requestID, queryDigest)
            return response
        } catch {
            onSearchUnavailable?(operationID, startupContextID, configuration, String(describing: error))
            throw error
        }
    }

    func playOriginalSource(occurrenceID: String, sourceRevisionID: String) async throws -> PersonalLocalPlaybackResponse {
        guard settings.personalLocalLibrarySearchConfiguration != nil else { throw BridgeError.invalidPayload }
        let bridge = self.bridge
        let settings = self.settings
        let (requestID, data) = try await Task.detached {
            return try await bridge.performOnIOWorker {
                try bridge.sourceIdentityPlayback(
                    occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID, settings: settings
                )
            }
        }.value
        return try decodePersonalLocalPlaybackResponse(
            from: data, expectedRequestID: requestID, occurrenceID: occurrenceID,
            sourceRevisionID: sourceRevisionID
        )
    }
}

private func querySHA256(_ query: String) -> String {
    SHA256.hash(data: Data(query.utf8)).map { String(format: "%02x", $0) }.joined()
}

private func isValidSHA256(_ value: String) -> Bool {
    value.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
}

enum DiscoveryResultOrigin: Equatable {
    case submittedQuery(DiscoverySubmission)
    case similarity(mode: String)
}

enum CachedPreviewByteAdmission {
    static let maximumBytes = 40 * 1024

    static func admittedData(_ encoded: String?) -> Data? {
        guard let encoded,
              let bytes = Data(base64Encoded: encoded),
              bytes.count <= maximumBytes else { return nil }
        return bytes
    }

    static func decodedImage(_ encoded: String?) -> NSImage? {
        guard let bytes = admittedData(encoded) else { return nil }
        return NSImage(data: bytes)
    }
}

struct BridgeAuthorityReceipt: Decodable, Equatable {
    let authority_id: String?
    let authority_sha256: String?
    let admission_receipt_sha256: String?
    let query_sha256: String?
}

struct BridgeMediaAcceptSnapshot: Decodable, Equatable {
    let query_id: String
    let query_sha256: String
    let snapshot_sha256: String
    let compatibility_sha256: String
    let accepted_hit_count: Int?
}

struct BridgeResult: Decodable {
    let status: String?
    let index_availability: String?
    let error_code: String?
    let candidates: [BridgeCandidate]?
    let candidate: BridgeCandidate?
    let availability: String?
    let source_locator: String?
    let source_verification_state: String?
    let playback_identity_continuity: String?
    let preview_bytes_base64: String?
    let preview_kind: String?
    let requested_sample_offsets_seconds: [Double]?
    let timing_basis: String?
    let sources: [BridgeSource]?
    let collections: [BridgeCollection]?
    let collection: BridgeCollection?
    let selections: [BridgeSavedSelection]?
    let references: [BridgeSavedWindowReference]?
    let reference: BridgeSavedWindowReference?
    let total: Int?
    let offset: Int?
    let scope: BridgeLibraryScope?
    let index_evidence_state: String?
    let generation_id: String?
    let revision_id: String?
    let source_revision_id: String?
    let video_space_id: String?
    let semantic_space_id: String?
    let source_count: Int?
    let reconciliation_preview: [[String: String]]?
    let mutation_capability: String?
    let activation_state: String?
    let frame_count: Int?
    let stream_index: Int?
    let layout: String?
    let representation_kind: String?
    let lexical_state: String?
    let metadata_snapshot_id: String?
    let original_query: String?
    let terminology: BridgeTerminology?
    let queries: [String]?
    let hits: [BridgeVideoHit]?
    let selection: BridgeSavedSelection?
    let resolution_state: String?
    let seek_request: BridgeSeekRequest?
    let query_id: String?
    let query_sha256: String?
    let snapshot_sha256: String?
    let compatibility_sha256: String?
    let profile_fingerprint: String?
    let authority_receipt: BridgeAuthorityReceipt?
    let media_accept_snapshot: BridgeMediaAcceptSnapshot?

    var resolvedMediaAcceptSnapshot: BridgeMediaAcceptSnapshot? {
        if let nested = media_accept_snapshot,
           !nested.query_id.isEmpty,
           isValidSHA256(nested.query_sha256),
           isValidSHA256(nested.snapshot_sha256),
           isValidSHA256(nested.compatibility_sha256) {
            return nested
        }
        if let queryID = query_id, !queryID.isEmpty,
           let querySHA = query_sha256, isValidSHA256(querySHA),
           let snapshotSHA = snapshot_sha256, isValidSHA256(snapshotSHA),
           let compatibilitySHA = compatibility_sha256, isValidSHA256(compatibilitySHA) {
            return BridgeMediaAcceptSnapshot(
                query_id: queryID,
                query_sha256: querySHA,
                snapshot_sha256: snapshotSHA,
                compatibility_sha256: compatibilitySHA,
                accepted_hit_count: nil
            )
        }
        if let receipt = authority_receipt,
           let queryID = receipt.authority_id, !queryID.isEmpty,
           let querySHA = receipt.query_sha256, isValidSHA256(querySHA),
           let snapshotSHA = receipt.admission_receipt_sha256, isValidSHA256(snapshotSHA),
           let compatibilitySHA = profile_fingerprint, isValidSHA256(compatibilitySHA) {
            return BridgeMediaAcceptSnapshot(
                query_id: queryID,
                query_sha256: querySHA,
                snapshot_sha256: snapshotSHA,
                compatibility_sha256: compatibilitySHA,
                accepted_hit_count: nil
            )
        }
        return nil
    }
}

private struct MediaStatusBridgeEnvelope: Decodable {
    let status: String
    let error_code: String?
    let result: MediaStatusBridgeResult?
}

private struct MediaStatusBridgeResult: Decodable {
    let status: String
    let error_code: String?
    let declared_count: Int?
    let presence_counts: [String: Int]?
    let index_counts: [String: Int]?
    let preview_counts: [String: Int]?
    let scope: MediaStatusScope?
    let coverage_state: String?
    let operation_eligibility: [String: String]?
}

private struct MediaStatusScope: Decodable {
    let basis: String
    let declared_entry_count: Int
    let archive_coverage_state: String
}

enum WorkspaceSection: String, CaseIterable, Identifiable {
    case search = "AI Search", library = "Video Library", collections = "Collections"
    case indexManager = "Index Manager", settings = "Settings"
    var id: String { rawValue }
    var symbol: String {
        switch self {
        case .search: "sparkle.magnifyingglass"
        case .library: "film.stack"
        case .collections: "rectangle.stack"
        case .indexManager: "externaldrive"
        case .settings: "gearshape"
        }
    }
}

enum DiscoverSearchMode: String, CaseIterable, Identifiable {
    case workspace = "Workspace"
    case personalLocal = "Personal Local"

    var id: String { rawValue }
}

struct PersonalLocalSearchAcceptance: Equatable {
    let query: String
    let queryID: String
    let snapshotSHA256: String
    let compatibilitySHA256: String
    let querySHA256: String
    let topK: Int
    let hitCount: Int
    let requestID: String?
    let startupContextID: UUID
    let configuration: PersonalLocalLibrarySearchStartupConfiguration
}

struct BridgeSource: Decodable, Identifiable {
    let occurrence_id: String?
    let occurrence_identity_state: String?
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let source_availability: String
    let index_evidence_state: String
    let generation_id: String?
    let semantic_space_id: String?
    let preview_availability: String
    let playback_state: String
    var id: String { occurrence_id ?? revision_id }
    var presentationIdentity: LibrarySourcePresentationIdentity {
        LibrarySourcePresentationIdentity(
            occurrenceID: occurrence_id,
            occurrenceIdentityState: occurrence_identity_state,
            revisionID: revision_id,
            sourceSHA256: source_sha256,
            streamIndex: stream_index
        )
    }
}

struct BridgeCollection: Decodable, Identifiable {
    let collection_id: String
    let title: String
    let created_at: String
    let updated_at: String
    var id: String { collection_id }
}

struct BridgeSavedSelection: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let occurrence_id: String
    let revision_id: String
    let source_sha256: String
    let stream_index: Int
    let pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let generation_id: String?
    let semantic_space_id: String?
    let source_availability: String?
    let current_identity_state: String?
    let index_evidence_state: String?
    var id: String { selection_id }
}

struct BridgeSeekRequest: Decodable {
    let selection_kind: String
    let occurrence_id: String
    let source_revision_id: String
    let source_sha256: String
    let stream_index: Int
    let target_pts: Int
    let timebase_num: Int
    let timebase_den: Int
    let end_pts_exclusive: Int?
}

struct BridgeSavedWindowReference: Decodable, Identifiable {
    let selection_id: String
    let collection_id: String
    let hit_key: HitKey
    let original_query: String
    let original_rank: Int
    let score: Double
    let evidence_class: String
    let created_at: String

    var id: String { selection_id }

    private enum CodingKeys: String, CodingKey {
        case selection_id, collection_id, hit_key, original_query, original_rank, score, evidence_class, created_at
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        selection_id = try container.decode(String.self, forKey: .selection_id)
        collection_id = try container.decode(String.self, forKey: .collection_id)
        hit_key = try container.decode(HitKey.self, forKey: .hit_key)
        original_query = try container.decode(String.self, forKey: .original_query)
        original_rank = try container.decode(Int.self, forKey: .original_rank)
        score = try container.decode(Double.self, forKey: .score)
        evidence_class = try container.decode(String.self, forKey: .evidence_class)
        created_at = try container.decode(String.self, forKey: .created_at)

        let evidenceClasses = ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"]
        guard !selection_id.isEmpty, !collection_id.isEmpty,
              !original_query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              original_rank > 0, score.isFinite, evidenceClasses.contains(evidence_class), !created_at.isEmpty,
              SHA256.hash(data: Data(original_query.utf8)).map({ String(format: "%02x", $0) }).joined() == hit_key.querySHA256 else {
            throw DecodingError.dataCorruptedError(forKey: .hit_key, in: container,
                debugDescription: "Saved window reference provenance does not match its exact hit identity.")
        }
    }
}

struct BridgeCandidate: Decodable, Identifiable {
    let candidate_ref: String?
    let source_revision_ref: String?
    let source_occurrence_ref: String?
    let query: String?
    let rank: Int?
    let score: Double?
    let candidate_type: String?
    let evidence_class: String?
    let source_sample_pts: Int?
    let source_timebase_num: Int?
    let source_timebase_den: Int?
    let selected_stream_index: Int?
    let stream_attribution_state: String?
    let occurrence_identity_state: String?
    let source_availability: String?
    let preview_availability: String?
    let interval_availability: String?
    let interval_start_pts: Int?
    let interval_end_pts_exclusive: Int?
    let interval_timebase_num: Int?
    let interval_timebase_den: Int?
    let interval_provenance: String?
    let point_key: String?
    let has_dense_evidence: Bool?
    let has_lexical_evidence: Bool?
    let dense_score: Double?
    let exact_term_matches: [String]?
    let source_revision_id: String?
    let occurrence_id: String?
    let binding_eligible: Bool?
    let location_kind: String?

    private enum CodingKeys: String, CodingKey {
        case candidate_ref, source_revision_ref, source_occurrence_ref, query, rank, score
        case candidate_type, evidence_class, source_sample_pts, source_timebase_num, source_timebase_den
        case selected_stream_index, stream_attribution_state, occurrence_identity_state
        case source_availability, preview_availability, interval_availability
        case interval_start_pts, interval_end_pts_exclusive, interval_timebase_num, interval_timebase_den
        case interval_provenance, point_key, has_dense_evidence, has_lexical_evidence
        case dense_score, exact_term_matches, source_revision_id, occurrence_id
        case binding_eligible, location_kind
    }

    init(
        candidate_ref: String?, source_revision_ref: String?, source_occurrence_ref: String?,
        query: String?, rank: Int?, score: Double?, candidate_type: String?, evidence_class: String?,
        source_sample_pts: Int?, source_timebase_num: Int?, source_timebase_den: Int?,
        selected_stream_index: Int?, stream_attribution_state: String?, occurrence_identity_state: String?,
        source_availability: String?, preview_availability: String?, interval_availability: String?,
        interval_start_pts: Int?, interval_end_pts_exclusive: Int?, interval_timebase_num: Int?,
        interval_timebase_den: Int?, interval_provenance: String?, point_key: String?,
        has_dense_evidence: Bool?, has_lexical_evidence: Bool?, dense_score: Double?,
        exact_term_matches: [String]?, source_revision_id: String?, occurrence_id: String?,
        binding_eligible: Bool?, location_kind: String?
    ) {
        self.candidate_ref = candidate_ref
        self.source_revision_ref = source_revision_ref
        self.source_occurrence_ref = source_occurrence_ref
        self.query = query
        self.rank = rank
        self.score = score
        self.candidate_type = candidate_type
        self.evidence_class = evidence_class
        self.source_sample_pts = source_sample_pts
        self.source_timebase_num = source_timebase_num
        self.source_timebase_den = source_timebase_den
        self.selected_stream_index = selected_stream_index
        self.stream_attribution_state = stream_attribution_state
        self.occurrence_identity_state = occurrence_identity_state
        self.source_availability = source_availability
        self.preview_availability = preview_availability
        self.interval_availability = interval_availability
        self.interval_start_pts = interval_start_pts
        self.interval_end_pts_exclusive = interval_end_pts_exclusive
        self.interval_timebase_num = interval_timebase_num
        self.interval_timebase_den = interval_timebase_den
        self.interval_provenance = interval_provenance
        self.point_key = point_key
        self.has_dense_evidence = has_dense_evidence
        self.has_lexical_evidence = has_lexical_evidence
        self.dense_score = dense_score
        self.exact_term_matches = exact_term_matches
        self.source_revision_id = source_revision_id
        self.occurrence_id = occurrence_id
        self.binding_eligible = binding_eligible
        self.location_kind = location_kind
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        candidate_ref = try container.decodeIfPresent(String.self, forKey: .candidate_ref)
        source_revision_ref = try container.decodeIfPresent(String.self, forKey: .source_revision_ref)
        source_occurrence_ref = try container.decodeIfPresent(String.self, forKey: .source_occurrence_ref)
        query = try container.decodeIfPresent(String.self, forKey: .query)
        rank = try container.decodeIfPresent(Int.self, forKey: .rank)
        score = try container.decodeIfPresent(Double.self, forKey: .score)
        candidate_type = try container.decodeIfPresent(String.self, forKey: .candidate_type)
        let decodedEvidenceClass = try container.decodeIfPresent(String.self, forKey: .evidence_class)
        if let decodedEvidenceClass, !AssertionEvidenceClass.isValid(decodedEvidenceClass) {
            throw DecodingError.dataCorruptedError(
                forKey: .evidence_class,
                in: container,
                debugDescription: "Invalid assertion evidence_class: \(decodedEvidenceClass)"
            )
        }
        evidence_class = decodedEvidenceClass
        source_sample_pts = try container.decodeIfPresent(Int.self, forKey: .source_sample_pts)
        source_timebase_num = try container.decodeIfPresent(Int.self, forKey: .source_timebase_num)
        source_timebase_den = try container.decodeIfPresent(Int.self, forKey: .source_timebase_den)
        if source_timebase_num != nil || source_timebase_den != nil {
            guard TemporalContract.isValidReducedTimebase(source_timebase_num, source_timebase_den) else {
                throw DecodingError.dataCorruptedError(
                    forKey: .source_timebase_num,
                    in: container,
                    debugDescription: "Invalid or unreduced source timebase: \(String(describing: source_timebase_num))/\(String(describing: source_timebase_den))"
                )
            }
        }
        selected_stream_index = try container.decodeIfPresent(Int.self, forKey: .selected_stream_index)
        if let selected_stream_index, selected_stream_index < 0 {
            throw DecodingError.dataCorruptedError(
                forKey: .selected_stream_index,
                in: container,
                debugDescription: "Invalid negative selected_stream_index: \(selected_stream_index)"
            )
        }
        stream_attribution_state = try container.decodeIfPresent(String.self, forKey: .stream_attribution_state)
        occurrence_identity_state = try container.decodeIfPresent(String.self, forKey: .occurrence_identity_state)
        source_availability = try container.decodeIfPresent(String.self, forKey: .source_availability)
        preview_availability = try container.decodeIfPresent(String.self, forKey: .preview_availability)
        interval_availability = try container.decodeIfPresent(String.self, forKey: .interval_availability)
        interval_start_pts = try container.decodeIfPresent(Int.self, forKey: .interval_start_pts)
        interval_end_pts_exclusive = try container.decodeIfPresent(Int.self, forKey: .interval_end_pts_exclusive)
        if interval_start_pts != nil || interval_end_pts_exclusive != nil {
            guard let start = interval_start_pts, let end = interval_end_pts_exclusive, end > start else {
                throw DecodingError.dataCorruptedError(
                    forKey: .interval_end_pts_exclusive,
                    in: container,
                    debugDescription: "Invalid interval PTS bounds"
                )
            }
        }
        interval_timebase_num = try container.decodeIfPresent(Int.self, forKey: .interval_timebase_num)
        interval_timebase_den = try container.decodeIfPresent(Int.self, forKey: .interval_timebase_den)
        if interval_timebase_num != nil || interval_timebase_den != nil {
            guard TemporalContract.isValidReducedTimebase(interval_timebase_num, interval_timebase_den) else {
                throw DecodingError.dataCorruptedError(
                    forKey: .interval_timebase_num,
                    in: container,
                    debugDescription: "Invalid or unreduced interval timebase"
                )
            }
        }
        interval_provenance = try container.decodeIfPresent(String.self, forKey: .interval_provenance)
        point_key = try container.decodeIfPresent(String.self, forKey: .point_key)
        has_dense_evidence = try container.decodeIfPresent(Bool.self, forKey: .has_dense_evidence)
        has_lexical_evidence = try container.decodeIfPresent(Bool.self, forKey: .has_lexical_evidence)
        dense_score = try container.decodeIfPresent(Double.self, forKey: .dense_score)
        exact_term_matches = try container.decodeIfPresent([String].self, forKey: .exact_term_matches)
        source_revision_id = try container.decodeIfPresent(String.self, forKey: .source_revision_id)
        occurrence_id = try container.decodeIfPresent(String.self, forKey: .occurrence_id)
        binding_eligible = try container.decodeIfPresent(Bool.self, forKey: .binding_eligible)
        location_kind = try container.decodeIfPresent(String.self, forKey: .location_kind)
    }

    var id: String { candidate_ref ?? point_key ?? "candidate-\(rank ?? 0)" }
    var playbackOwnerID: String { candidate_ref ?? id }

    var hasVerifiedSourceIdentity: Bool {
        !(occurrence_id ?? "").isEmpty
            && !(source_revision_id ?? "").isEmpty
            && occurrence_identity_state == "VERIFIED"
    }

    var hasVerifiedNativeSeekTiming: Bool {
        occurrence_identity_state == "VERIFIED"
            && stream_attribution_state == "VERIFIED"
            && (selected_stream_index ?? -1) >= 0
            && source_sample_pts != nil
            && TemporalContract.isValidReducedTimebase(source_timebase_num, source_timebase_den)
    }

    func mergingHybridMetadata(from searchHit: BridgeCandidate) -> BridgeCandidate {
        BridgeCandidate(
            candidate_ref: candidate_ref ?? searchHit.candidate_ref,
            source_revision_ref: source_revision_ref ?? searchHit.source_revision_ref,
            source_occurrence_ref: source_occurrence_ref ?? searchHit.source_occurrence_ref,
            query: query ?? searchHit.query,
            rank: rank ?? searchHit.rank,
            score: score ?? searchHit.score,
            candidate_type: candidate_type ?? searchHit.candidate_type,
            evidence_class: evidence_class ?? searchHit.evidence_class,
            source_sample_pts: source_sample_pts ?? searchHit.source_sample_pts,
            source_timebase_num: source_timebase_num ?? searchHit.source_timebase_num,
            source_timebase_den: source_timebase_den ?? searchHit.source_timebase_den,
            selected_stream_index: selected_stream_index ?? searchHit.selected_stream_index,
            stream_attribution_state: stream_attribution_state ?? searchHit.stream_attribution_state,
            occurrence_identity_state: occurrence_identity_state ?? searchHit.occurrence_identity_state,
            source_availability: source_availability ?? searchHit.source_availability,
            preview_availability: preview_availability ?? searchHit.preview_availability,
            interval_availability: interval_availability ?? searchHit.interval_availability,
            interval_start_pts: interval_start_pts ?? searchHit.interval_start_pts,
            interval_end_pts_exclusive: interval_end_pts_exclusive ?? searchHit.interval_end_pts_exclusive,
            interval_timebase_num: interval_timebase_num ?? searchHit.interval_timebase_num,
            interval_timebase_den: interval_timebase_den ?? searchHit.interval_timebase_den,
            interval_provenance: interval_provenance ?? searchHit.interval_provenance,
            point_key: point_key ?? searchHit.point_key,
            has_dense_evidence: has_dense_evidence ?? searchHit.has_dense_evidence,
            has_lexical_evidence: has_lexical_evidence ?? searchHit.has_lexical_evidence,
            dense_score: dense_score ?? searchHit.dense_score,
            exact_term_matches: exact_term_matches ?? searchHit.exact_term_matches,
            source_revision_id: source_revision_id ?? searchHit.source_revision_id,
            occurrence_id: occurrence_id ?? searchHit.occurrence_id,
            binding_eligible: binding_eligible ?? searchHit.binding_eligible,
            location_kind: location_kind ?? searchHit.location_kind
        )
    }

    var channelSummary: String? {
        guard let dense = has_dense_evidence, let lexical = has_lexical_evidence else { return nil }
        switch (dense, lexical) {
        case (true, true): return "Dense + Lexical (FTS5)"
        case (true, false): return "Dense only"
        case (false, true): return "Lexical only (FTS5)"
        case (false, false): return "No channel evidence"
        }
    }
}

/// Serializes all IO so a live reference context cannot be used concurrently or out of order.
final class PythonBridge: @unchecked Sendable {
    private let controller: BridgeChildController
    private let ioWorker = DispatchQueue(label: "vip.bridge.io.\(UUID().uuidString)", qos: .userInitiated)
    private let operationOwnership = BridgeOperationOwnership()
    private let operationTimeout: TimeInterval
    private let childExitTimeout: TimeInterval
    private let parentEnvironmentProvider: @Sendable () -> [String: String]

    init(
        controller: BridgeChildController = ProcessBridgeChildController(),
        operationTimeout: TimeInterval = 5,
        childExitTimeout: TimeInterval = 5,
        parentEnvironmentProvider: @escaping @Sendable () -> [String: String] = { ProcessInfo.processInfo.environment }
    ) {
        self.controller = controller
        self.operationTimeout = operationTimeout
        self.childExitTimeout = childExitTimeout
        self.parentEnvironmentProvider = parentEnvironmentProvider
    }

    func performOnIOWorker<Value>(_ work: @escaping () throws -> Value) async throws -> Value {
        let box = BridgeIOWorkBox(work)
        return try await withCheckedThrowingContinuation { continuation in
            ioWorker.async {
                do { continuation.resume(returning: try box.work()) }
                catch { continuation.resume(throwing: error) }
            }
        }
    }

    func start(settings: BridgeStartupSettings) throws {
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings,
            parentEnvironment: parentEnvironmentProvider()
        )
        try start(configuration: configuration)
    }

    func start(configuration: BridgeLaunchConfiguration) throws {
        let transition = try beginTransition()
        do {
            _ = try launchOrReuseChild(configuration: configuration, transition: transition)
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
        } catch {
            let pending = operationOwnership.currentUninstalledChildGeneration()
            if pending != nil { operationOwnership.markTransitionUnresolved(.childExitTimedOut) }
            let active = operationOwnership.currentChildGeneration()
            if pending == nil, active == nil, !controller.isRunning {
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
            } else {
                _ = operationOwnership.finishTransition(
                    transition, configuration: operationOwnership.activeChildConfiguration(),
                    childRunning: controller.isRunning || pending != nil, success: false
                )
            }
            throw error
        }
    }

    func run(settings: BridgeStartupSettings, operation: String, arguments: [String: Any]) throws -> Data {
        try withConfigurationBoundExchange(settings: settings, operation: operation, arguments: arguments).data
    }

    func runCorrelated(settings: BridgeStartupSettings, operation: String,
                       arguments: [String: Any]) throws -> BridgeCorrelatedExchange {
        let exchange = try withConfigurationBoundExchange(settings: settings, operation: operation, arguments: arguments)
        return BridgeCorrelatedExchange(requestID: exchange.requestID, data: exchange.data)
    }

    func search(query: String, topK: Int) throws -> Data {
        try exchange(operation: "search", arguments: ["query": query, "top_k": topK])
    }

    func searchHybrid(query: String, topK: Int = 10, perQueryTopK: Int = 10) throws -> Data {
        try exchange(operation: "search_hybrid", arguments: [
            "query": query, "top_k": topK, "per_query_top_k": perQueryTopK,
        ])
    }

    func searchVideo(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video", arguments: ["query": query, "top_k": topK])
    }

    func searchVideoV2(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_video_v2", arguments: ["query": query, "top_k": topK])
    }

    func searchActualPilotVideo(query: String, topK: Int = 10) throws -> Data {
        try exchange(operation: "search_actual_pilot_video", arguments: ["query": query, "top_k": topK])
    }

    func searchActualPilotVideo(query: String, topK: Int = 10, settings: BridgeStartupSettings) throws -> Data {
        try run(settings: settings, operation: "search_actual_pilot_video", arguments: ["query": query, "top_k": topK])
    }

    func detail(candidateRef: String) throws -> Data {
        try exchange(operation: "candidate_detail", arguments: ["candidate_ref": candidateRef])
    }

    func sourcePlayback(candidateRef: String) throws -> Data {
        try exchange(operation: "source_playback", arguments: ["candidate_ref": candidateRef])
    }

    func cachedPreview(candidateRef: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview", arguments: [
            "candidate_ref": candidateRef, "preview_kind": kind,
        ])
    }

    func similarity(candidateRef: String, mode: String, topK: Int) throws -> Data {
        try exchange(operation: "similarity", arguments: [
            "candidate_ref": candidateRef, "mode": mode, "top_k": topK,
        ])
    }

    func library(limit: Int = 50, offset: Int = 0) throws -> Data {
        try exchange(operation: "library", arguments: ["limit": limit, "offset": offset])
    }

    func collectionList() throws -> Data {
        try exchange(operation: "collection_list", arguments: ["limit": 100, "offset": 0])
    }

    func collectionCreate(title: String) throws -> Data {
        try exchange(operation: "collection_create", arguments: ["title": title])
    }

    func collectionDetail(id: String) throws -> Data {
        try exchange(operation: "collection_detail", arguments: ["collection_id": id])
    }

    func collectionRename(id: String, title: String) throws -> Data {
        try exchange(operation: "collection_rename", arguments: ["collection_id": id, "title": title])
    }

    func collectionAddCandidate(collectionID: String, candidateRef: String) throws -> Data {
        try exchange(operation: "collection_add_candidate", arguments: [
            "collection_id": collectionID, "candidate_ref": candidateRef,
        ])
    }

    func collectionAddWindowReference(settings: BridgeStartupSettings, collectionID: String,
                                      hit: [String: Any]) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_add_window.rawValue, arguments: [
            "collection_id": collectionID, "hit": hit,
        ])
    }

    func collectionRemoveSelection(collectionID: String, selectionID: String) throws -> Data {
        try exchange(operation: "collection_remove_selection", arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func collectionListReferences(settings: BridgeStartupSettings, collectionID: String,
                                  limit: Int, offset: Int) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_list_references.rawValue, arguments: [
            "collection_id": collectionID, "limit": limit, "offset": offset,
        ])
    }

    func collectionSeekRequest(settings: BridgeStartupSettings, collectionID: String,
                               selectionID: String) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_seek_request.rawValue, arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func collectionRemoveWindow(settings: BridgeStartupSettings, collectionID: String,
                                selectionID: String) throws -> Data {
        try run(settings: settings, operation: BridgeOperation.collection_remove_window.rawValue, arguments: [
            "collection_id": collectionID, "selection_id": selectionID,
        ])
    }

    func indexManager() throws -> Data {
        try exchange(operation: "index_manager", arguments: [:])
    }

    func indexManagerReconcile() throws -> Data {
        try exchange(operation: "index_manager_reconcile", arguments: [:])
    }

    func searchPersonalLocalLibrary(query: String, topK: Int, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "search_personal_local_library", arguments: [
            "query": query, "top_k": topK,
        ])
    }

    func sourceIdentityPlayback(occurrenceID: String) throws -> Data {
        // An occurrence alone does not identify the exact source revision eligible for playback.
        // Keep this legacy entry point fail-closed before any bridge write.
        throw BridgeError.invalidArguments
    }

    func sourceIdentityPlayback(occurrenceID: String, sourceRevisionID: String, settings: BridgeStartupSettings) throws -> (requestID: String, data: Data) {
        try withConfigurationBoundExchange(settings: settings, operation: "source_identity_playback", arguments: sourceIdentityPlaybackArguments(
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID
        ))
    }

    func cachedPreviewIdentity(occurrenceID: String, kind: String) throws -> Data {
        try exchange(operation: "cached_preview_identity", arguments: [
            "occurrence_id": occurrenceID, "preview_kind": kind,
        ])
    }

    func invalidatePresentation() { operationOwnership.invalidatePresentation() }

    func stop() -> BridgeShutdownDisposition {
        guard let transition = operationOwnership.beginStop(seconds: operationTimeout) else {
            if operationOwnership.hasActiveExchange || operationOwnership.blockedDisposition != nil ||
                operationOwnership.currentUninstalledChildGeneration() != nil {
                let recovery = recoverAfterDrainTimeout()
                if recovery == .unresolved, operationOwnership.transitionInProgress { return .drainTimedOut }
                return recovery
            }
            return .drainTimedOut
        }
        let activeGeneration = currentChildGeneration()
        let generation = activeGeneration ?? operationOwnership.currentUninstalledChildGeneration()
        if let generation {
            let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
            guard exited, !controller.isRunning else {
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
                return .childExitTimedOut
            }
            guard controller.cleanupAfterExit(generation: generation) else {
                operationOwnership.markTransitionUnresolved(.unresolved)
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
                return .unresolved
            }
        } else if controller.isRunning {
            operationOwnership.markTransitionUnresolved(.unresolved)
            _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
            return .unresolved
        }
        if let generation {
            if activeGeneration != nil { clearActiveConfiguration(generation: generation) }
            else if !operationOwnership.reconcileUninstalledChild(generation: generation, transition: transition) {
                operationOwnership.markTransitionUnresolved(.unresolved)
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: true, success: false)
                return .unresolved
            }
        }
        _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
        return .stopped
    }

    private func exchange(operation: String, arguments: [String: Any]) throws -> Data {
        try exchangeWithRequestID(operation: operation, arguments: arguments).data
    }

    private func exchangeWithRequestID(operation: String, arguments: [String: Any]) throws -> (requestID: String, data: Data) {
        guard let ownershipToken = operationOwnership.beginExchange(seconds: operationTimeout) else { throw BridgeError.notRunning }
        let generation = currentChildGeneration()
        do {
            let response = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(ownershipToken) else { throw BridgeError.staleOperation }
            return response
        } catch {
            let corrupt = isBridgeCorruption(error)
            let current = operationOwnership.finishExchange(ownershipToken, terminal: corrupt)
            if current && corrupt { quarantineIfCorrupt(error, generation: generation, alreadyTerminal: true) }
            throw error
        }
    }

    private func withConfigurationBoundExchange(
        settings: BridgeStartupSettings,
        operation: String,
        arguments: [String: Any]
    ) throws -> (requestID: String, data: Data) {
        let configuration = try makeBridgeLaunchConfiguration(
            settings: settings, parentEnvironment: parentEnvironmentProvider()
        )
        let transition = try beginTransition()
        var operationToken: BridgeOperationOwnership.ExchangeToken?
        do {
            let generation = try launchOrReuseChild(configuration: configuration, transition: transition)
            guard operationOwnership.bindTransition(transition, configuration: configuration, childRunning: controller.isRunning),
                  let token = operationOwnership.beginTransitionExchange(transition, configuration: configuration) else {
                throw BridgeError.notRunning
            }
            operationToken = token
            let outcome = try exchangeOnController(operation: operation, arguments: arguments, generation: generation)
            guard operationOwnership.finishExchange(token) else { throw BridgeError.staleOperation }
            operationToken = nil
            guard operationOwnership.finishTransition(
                transition, configuration: configuration, childRunning: controller.isRunning, success: true
            ) else { throw BridgeError.notRunning }
            return outcome
        } catch {
            if let operationToken {
                let corrupt = isBridgeCorruption(error)
                _ = operationOwnership.finishExchange(operationToken, terminal: corrupt)
                if corrupt { quarantineIfCorrupt(error, generation: currentChildGeneration(), alreadyTerminal: true) }
            }
            if case BridgeError.childExitTimedOut = error { operationOwnership.markTransitionUnresolved(.childExitTimedOut) }
            if let pending = operationOwnership.currentUninstalledChildGeneration(),
               let current = operationOwnership.currentChildGeneration(), current != pending {
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            }
            if operationOwnership.currentChildGeneration() == nil,
               operationOwnership.currentUninstalledChildGeneration() == nil, !controller.isRunning {
                _ = operationOwnership.finishTransition(transition, configuration: nil, childRunning: false, success: true)
                throw error
            }
            if isNonCorruptOperationError(error), controller.isRunning {
                _ = operationOwnership.finishTransition(
                    transition, configuration: configuration, childRunning: true, success: true
                )
            } else {
                _ = operationOwnership.finishTransition(
                    transition, configuration: nil, childRunning: controller.isRunning, success: false
                )
            }
            throw error
        }
    }

    /// One transaction owns configuration replacement from reservation through activation or exact retirement.
    private func launchOrReuseChild(configuration: BridgeLaunchConfiguration, transition: UUID) throws -> UUID {
        if operationOwnership.activeChildConfiguration() == configuration,
           let active = operationOwnership.currentChildGeneration(), controller.isRunning {
            return active
        }

        let generation = UUID()
        guard operationOwnership.reserveChildStart(
            transition: transition, generation: generation, configuration: configuration
        ) else { throw BridgeError.notRunning }

        if let previous = operationOwnership.currentChildGeneration() {
            let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: previous)
            guard exited, !controller.isRunning, controller.cleanupAfterExit(generation: previous) else {
                _ = operationOwnership.cancelReservedChildStart(transition: transition, generation: generation)
                operationOwnership.markTransitionUnresolved(.childExitTimedOut)
                throw BridgeError.childExitTimedOut
            }
            guard operationOwnership.retireActiveForReplacement(transition: transition, generation: previous) else {
                operationOwnership.markTransitionUnresolved(.unresolved)
                throw BridgeError.lifecycleUnresolved
            }
        }

        do {
            let started = try controller.start(configuration: configuration, generation: generation)
            guard started == generation else { throw BridgeError.staleOperation }
            guard operationOwnership.installChild(
                transition: transition, generation: generation, configuration: configuration
            ) else {
                throw BridgeError.notRunning
            }
            return generation
        } catch {
            if operationOwnership.currentUninstalledChildGeneration() == generation {
                let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
                if exited, !controller.isRunning, controller.cleanupAfterExit(generation: generation) {
                    _ = operationOwnership.reconcileUninstalledChild(generation: generation, transition: transition)
                } else {
                    operationOwnership.markTransitionUnresolved(.childExitTimedOut)
                }
            }
            throw error
        }
    }

    private func exchangeOnController(
        operation: String, arguments: [String: Any], generation: UUID?
    ) throws -> (requestID: String, data: Data) {
        guard controller.isRunning else { throw BridgeError.notRunning }
        guard let generation else { throw BridgeError.notRunning }
        let requestID = operationOwnership.nextRequestID(generation: generation)
        let bytes = try BridgeRequestContract.encode(requestID: requestID, operation: operation, arguments: arguments)
        do { try controller.writeRequest(bytes, generation: generation) }
        catch { throw BridgeError.transportUncertain(String(describing: error)) }
        let response: Data
        do { response = try readResponse(generation: generation) }
        catch let error as BridgeError {
            switch error {
            case .notRunning, .processExited:
                throw BridgeError.transportUncertain(String(describing: error))
            default: throw error
            }
        } catch {
            throw BridgeError.transportUncertain(String(describing: error))
        }
        guard response.count <= maximumBridgeLineBytes else { throw BridgeError.responseTooLarge }
        var scanner = BridgeJSONSpanScanner(response)
        _ = try scanner.resultSpan(required: false)
        let envelope = try JSONDecoder().decode(RawBridgeTransportEnvelope.self, from: response)
        guard envelope.protocol_version == 1, envelope.request_id == requestID,
              ["OK", "NO_MATCH", "ERROR", "UNAVAILABLE"].contains(envelope.status) else {
            throw BridgeError.responseMismatch
        }
        guard let typedOperation = BridgeOperation(rawValue: operation) else { throw BridgeError.unsupportedOperation }
        try BridgeResponseContract.validate(envelope, operation: typedOperation)
        if operation == "search_personal_local_library" {
            guard let query = arguments["query"] as? String else { throw BridgeError.invalidPayload }
            _ = try decodePersonalLocalSearchResponse(
                from: response, expectedRequestID: requestID, submittedQuery: query,
                requestedTopK: arguments["top_k"] as? Int
            )
        }
        if operation == "search_actual_pilot_video" {
            _ = try decodeActualPilotVideoSearchResponse(
                from: response, expectedRequestID: requestID,
                requestedTopK: arguments["top_k"] as? Int
            )
        }
        if operation == "source_identity_playback" {
            guard let occurrenceID = arguments["occurrence_id"] as? String,
                  let sourceRevisionID = arguments["source_revision_id"] as? String else {
                throw BridgeError.invalidPayload
            }
            _ = try decodePersonalLocalPlaybackResponse(
                from: response, expectedRequestID: requestID, occurrenceID: occurrenceID,
                sourceRevisionID: sourceRevisionID
            )
        }
        return (requestID, response)
    }

    private func recoverAfterDrainTimeout() -> BridgeShutdownDisposition {
        let activeGeneration = currentChildGeneration()
        guard let generation = activeGeneration ?? operationOwnership.currentUninstalledChildGeneration() else { return .unresolved }
        guard let recoveryOwner = operationOwnership.beginRecovery(generation: generation) else { return .unresolved }
        defer { _ = operationOwnership.finishRecovery(recoveryOwner) }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        guard exited else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
            return .childExitTimedOut
        }
        guard controller.cleanupAfterExit(generation: generation), !controller.isRunning else {
            operationOwnership.markTransitionUnresolved(.unresolved)
            return .unresolved
        }
        let reconciled = activeGeneration != nil
            ? operationOwnership.reconcileChildExit(generation: generation, recovery: recoveryOwner)
            : operationOwnership.reconcilePendingChild(generation: generation, recovery: recoveryOwner)
        guard reconciled else { return .unresolved }
        return .drainTimedOut
    }

    private func beginTransition() throws -> UUID {
        if let transition = operationOwnership.beginTransition(seconds: operationTimeout) { return transition }
        guard operationOwnership.hasActiveExchange || operationOwnership.blockedDisposition != nil else {
            throw BridgeError.drainTimedOut
        }
        let recovery = recoverAfterDrainTimeout()
        guard recovery == .drainTimedOut,
              let retry = operationOwnership.beginTransition(seconds: 0) else { throw recovery.bridgeError }
        return retry
    }

    private func quarantineIfCorrupt(_ error: Error, generation: UUID?, alreadyTerminal: Bool = false) {
        if case BridgeError.requestTooLarge = error { return }
        if case BridgeError.staleOperation = error { return }
        let currentGeneration = currentChildGeneration()
        guard generation == currentGeneration else { return }
        guard !(error is BridgeError && {
            if case BridgeError.operationFailure = error { return true }
            if case BridgeError.transportFailure = error { return true }
            return false
        }()) else { return }
        guard let generation, let recovery = operationOwnership.beginRecovery(generation: generation) else { return }
        defer { _ = operationOwnership.finishRecovery(recovery) }
        if !alreadyTerminal { operationOwnership.markTransitionUnresolved() }
        let exited = controller.interruptAndWait(timeout: childExitTimeout, generation: generation)
        if exited, !controller.isRunning, controller.cleanupAfterExit(generation: generation) {
            _ = operationOwnership.reconcileChildExit(generation: generation, recovery: recovery)
        } else {
            operationOwnership.markTransitionUnresolved(.childExitTimedOut)
        }
    }

    private func isBridgeCorruption(_ error: Error) -> Bool {
        guard let bridgeError = error as? BridgeError else { return true }
        switch bridgeError {
        case .requestTooLarge, .unsupportedOperation, .invalidArguments, .invalidPythonEnvironment,
             .transportFailure, .operationFailure, .staleOperation:
            return false
        default:
            return true
        }
    }

    private func isNonCorruptOperationError(_ error: Error) -> Bool {
        guard let bridgeError = error as? BridgeError else { return false }
        switch bridgeError {
        case .requestTooLarge, .transportFailure, .operationFailure:
            return true
        default:
            return false
        }
    }

    private func clearActiveConfiguration(generation: UUID?) {
        operationOwnership.clearChild(generation: generation)
    }

    private func currentChildGeneration() -> UUID? {
        operationOwnership.currentChildGeneration()
    }

    private func readResponse(generation: UUID) throws -> Data {
        let deadline = DispatchTime.now() + operationTimeout
        while true {
            if let line = try operationOwnership.takeResponseLine(generation: generation) { return line }
            let chunk = try controller.readChunk(generation: generation, deadline: deadline)
            guard !chunk.isEmpty else { throw BridgeError.processExited }
            try operationOwnership.appendResponseChunk(chunk, generation: generation)
        }
    }
}

func encodeBridgeRequest(requestID: String, operation: String, arguments: [String: Any]) throws -> Data {
    let request: [String: Any] = [
        "protocol_version": 1, "request_id": requestID, "operation": operation, "arguments": arguments,
    ]
    var bytes = try JSONSerialization.data(withJSONObject: request, options: [.sortedKeys])
    guard bytes.count + 1 <= maximumBridgeLineBytes else { throw BridgeError.requestTooLarge }
    bytes.append(0x0a)
    return bytes
}

enum BridgeError: LocalizedError {
    case notRunning, requestTooLarge, responseTooLarge, responseMismatch, processExited
    case invalidEnvelope, invalidPayload, transportFailure(String), transportUncertain(String), operationFailure(String)
    case unsupportedOperation, invalidArguments, invalidPythonEnvironment(String)
    case drainTimedOut, childExitTimedOut, staleOperation, lifecycleUnresolved
    var errorDescription: String? {
        switch self {
        case .notRunning: "The local search bridge is not running."
        case .requestTooLarge: "The request exceeded the bridge limit."
        case .responseTooLarge: "The bridge response exceeded the limit."
        case .responseMismatch: "The bridge response did not match this request."
        case .processExited: "The local search bridge stopped. Start it again to search."
        case .invalidEnvelope: "The bridge returned an invalid transport envelope."
        case .invalidPayload: "The Personal Local bridge returned an invalid result."
        case .unsupportedOperation: "The bridge operation is not supported by this client."
        case .invalidArguments: "The bridge request arguments do not match this operation."
        case .invalidPythonEnvironment(let detail): "The selected Python environment is invalid: \(detail)"
        case .transportFailure(let code): "The bridge transport failed: \(code)."
        case .transportUncertain(let detail): "The bridge transport became uncertain after request I/O began: \(detail)."
        case .operationFailure(let code): "The Personal Local operation failed: \(code)."
        case .drainTimedOut: "The current bridge operation did not drain within five seconds."
        case .childExitTimedOut: "The bridge process did not exit within five seconds."
        case .staleOperation: "The bridge operation completed after its presentation was invalidated."
        case .lifecycleUnresolved: "The bridge lifecycle is unresolved and remains closed to new operations."
        }
    }
}

enum BridgeShutdownDisposition: Equatable {
    case running
    case stopped
    case drainTimedOut
    case childExitTimedOut
    case unresolved
}

private extension BridgeShutdownDisposition {
    var bridgeError: BridgeError {
        switch self {
        case .drainTimedOut: .drainTimedOut
        case .childExitTimedOut: .childExitTimedOut
        case .unresolved: .lifecycleUnresolved
        case .running, .stopped: .notRunning
        }
    }
}

@MainActor
final class DiscoveryModel: ObservableObject {
    @Published var section: WorkspaceSection = .search
    @Published var discoverSearchMode: DiscoverSearchMode = .workspace {
        didSet { if oldValue != discoverSearchMode { handleDiscoverSearchModeChange() } }
    }
    @Published var workspacePresentation = WorkspacePresentation() {
        didSet {
            guard !isApplyingSavedDesktopSettings else { return }
            workspacePreferenceStore.save(workspacePresentation)
        }
    }
    @Published private(set) var savedDesktopPresentation: WorkspacePresentation? = nil
    private var isApplyingSavedDesktopSettings = false
    var hasUnsavedPresentationChanges: Bool {
        guard let savedDesktopPresentation else { return false }
        return savedDesktopPresentation != workspacePresentation
    }
    @Published var projectRoot = "" { didSet { if oldValue != projectRoot { handleStartupSettingsChange() } } }
    @Published var pythonPath = "" { didSet { if oldValue != pythonPath { handleStartupSettingsChange() } } }
    private var developmentRuntimeOverride = false
    private var workspaceRoot = ""
    private var syntheticRecoveryConfigPath = ""
    private var allowHostWorkspaceFallback = false
    @Published var manifestPath = "" { didSet { if oldValue != manifestPath { handleStartupSettingsChange() } } }
    @Published var indexRoot = "" { didSet { if oldValue != indexRoot { handleStartupSettingsChange() } } }
    @Published var modelProfilePath = "" { didSet { if oldValue != modelProfilePath { handleStartupSettingsChange() } } }
    @Published var sourceManifestPaths: [String] = [] { didSet { if oldValue != sourceManifestPaths { handleStartupSettingsChange() } } }
    @Published var expectedAttestationSHA256 = "" { didSet { if oldValue != expectedAttestationSHA256 { handleStartupSettingsChange() } } }
    @Published var allowedInventoryRoot = "" { didSet { if oldValue != allowedInventoryRoot { handleStartupSettingsChange() } } }
    @Published var attributeVerifiedOccurrences = true { didSet { if oldValue != attributeVerifiedOccurrences { handleStartupSettingsChange() } } }
    @Published var localV2Selected = false { didSet { if oldValue != localV2Selected { handleStartupSettingsChange() } } }
    @Published var localV2ConfigPath = "" { didSet { if oldValue != localV2ConfigPath { handleStartupSettingsChange() } } }
    @Published var expectedLocalV2ConfigSHA256 = "" { didSet { if oldValue != expectedLocalV2ConfigSHA256 { handleStartupSettingsChange() } } }
    @Published var actualPilotRetrievalConfiguration: ActualPilotRetrievalStartupConfiguration? = nil {
        didSet { if oldValue != actualPilotRetrievalConfiguration { handleStartupSettingsChange() } }
    }
    @Published var personalLocalRetrievalConfiguration: PersonalLocalRetrievalStartupConfiguration? = nil {
        didSet { if oldValue != personalLocalRetrievalConfiguration { handleStartupSettingsChange() } }
    }
    @Published var query = ""
    @Published var candidates: [BridgeCandidate] = []
    @Published var selectedCandidate: BridgeCandidate?
    @Published var player: AVPlayer?
    @Published private(set) var playerPresentationOwner: PlaybackPresentationOwner?
    @Published var previewStatus = "Preview not requested."
    @Published var cachedPreviewImage: NSImage?
    @Published var cachedPreviewStatus = "Cached contact sheet not requested."
    @Published var status = "Configure a synthetic manifest and index to begin."
    @Published var isWorking = false
    @Published private(set) var libraryPresentation = LibraryPagePresentation<BridgeSource, NSImage>()
    @Published private(set) var libraryCatalogItems: [LibraryCatalogRow] = []
    @Published private(set) var libraryCatalogPage: LibraryPageState = .initial
    @Published private(set) var libraryCatalogDeclaredCount: Int?
    @Published private(set) var libraryCatalogFilteredCount: Int?
    @Published private(set) var libraryCatalogFilter = LibraryPageFilter()
    @Published private(set) var selectedLibraryCatalogKey: SourceKey?
    @Published private(set) var libraryCatalogScope: LibraryScopeDisclosure = .unobserved
#if DEBUG
    var libraryCatalogResponseBarrierForTesting: (() async -> Void)?
#endif
    @Published private(set) var libraryCatalogNextOffset: Int?
    @Published private(set) var libraryPreviewPresentation = LibraryPreviewPresentation<NSImage>()
    var librarySnapshot: LibraryPageSnapshot<BridgeSource> { libraryPresentation.snapshot }
    var sources: [BridgeSource] { librarySnapshot.items }
    var libraryPage: LibraryPageState { librarySnapshot.page }
    var selectedSource: BridgeSource? {
        get { libraryPresentation.selectedItem }
        set {
            libraryPresentation.select(newValue)
            libraryPreviewPresentation.select(newValue?.presentationIdentity)
        }
    }
    var libraryPreviewImage: NSImage? {
        get { libraryPreviewPresentation.preview }
        set { libraryPreviewPresentation.setPreview(newValue, status: libraryPreviewPresentation.previewStatus) }
    }
    var libraryPreviewStatus: String {
        get { libraryPreviewPresentation.previewStatus }
        set { libraryPreviewPresentation.setPreview(libraryPreviewPresentation.preview, status: newValue) }
    }
    @Published var collections: [BridgeCollection] = []
    @Published var personalCollectionError: String? = nil
    @Published var selectedCollection: BridgeCollection?
    @Published var savedSelections: [BridgeSavedSelection] = []
    @Published private(set) var savedWindowReferences: [BridgeSavedWindowReference] = []
    @Published var newCollectionTitle = ""
    @Published var renameCollectionTitle = ""
    @Published private(set) var collectionSeekStatus: [String: String] = [:]
    @Published private(set) var mediaStatusSummary = "Media metadata status has not been checked."
    @Published private(set) var mediaOperationEligibility: [String: String] = [:]
    @Published private(set) var mediaStatusPresenceCounts: [String: Int] = [:]
    @Published private(set) var mediaStatusIndexCounts: [String: Int] = [:]
    @Published private(set) var mediaStatusPreviewCounts: [String: Int] = [:]
    @Published var indexSummary = "Index status not checked."
    @Published var indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    var indexReconciliationAuthorizedAtStartup: Bool {
        !syntheticRecoveryConfigPath.isEmpty && personalLocalLibrarySearchStartupConfiguration == nil
    }
    @Published var retrievalMode: RetrievalMode = .dense { didSet { if oldValue != retrievalMode { handleRetrievalModeChange() } } }
    @Published var hybridConfigPath = "" { didSet { if oldValue != hybridConfigPath { handleStartupSettingsChange() } } }
    @Published var videoConfigPath = "" { didSet { if oldValue != videoConfigPath { handleStartupSettingsChange() } } }
    @Published private(set) var settingsFileStatus = "Settings have not been saved yet."
    private let desktopSettingsStore: DesktopSettingsStore?
    private let coreStartupOverrides: CoreBridgeStartupConfiguration?
    @Published var videoHits: [BridgeVideoHit] = []
    @Published var selectedVideoHit: BridgeVideoHit?
    @Published private(set) var acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot?
    private var acknowledgedActualPilotContextID: UUID?
    @Published private(set) var videoHitPreviews: [String: NSImage] = [:]
    @Published private(set) var videoHitPreviewStatuses: [String: String] = [:]
    private var videoHitPreviewGeneration: UInt64 = 0
    @Published private(set) var personalLocalLibrarySearchCapability: PersonalLocalLibrarySearchCapability = .unconfigured
    @Published var personalLocalQuery = "" {
        didSet { if oldValue != personalLocalQuery { invalidatePersonalLocalResultsForQueryChange() } }
    }
    @Published var personalLocalTopK = 10 {
        didSet { if oldValue != personalLocalTopK { invalidatePersonalLocalResultsForQueryChange() } }
    }
    @Published private(set) var personalLocalHits: [PersonalLocalSearchHit] = []
    @Published private(set) var personalLocalStatus = "Personal Local session is not connected."
    @Published private(set) var selectedPersonalLocalHit: PersonalLocalSearchHit?
    @Published private(set) var personalLocalAcceptance: PersonalLocalSearchAcceptance?
    @Published private(set) var personalLocalCardImageIdentities: [String: MediaImageRequestIdentity] = [:]
    @Published private(set) var selectedPersonalLocalImageIdentity: MediaImageRequestIdentity?
    @Published private(set) var selectedPersonalLocalImageHitID: String?
    @Published private(set) var personalLocalMediaSamples: [String: [MediaSample]] = [:]
    @Published private(set) var personalLocalMediaSelectionIndex: [String: Int] = [:]
    @Published private(set) var personalLocalMediaStatus = "Visual preview unavailable until a local media presentation configuration is admitted."
    @Published private(set) var sourceMediaImageIdentities: [LibrarySourcePresentationIdentity: MediaImageRequestIdentity] = [:]
    @Published private(set) var sourceMediaSamples: [LibrarySourcePresentationIdentity: [MediaSample]] = [:]
    @Published private(set) var sourceMediaSelectionIndex: [LibrarySourcePresentationIdentity: Int] = [:]
    @Published private(set) var sourceMediaStatus = "Select a source to request an admitted visual."
    @Published var hybridTerminology: BridgeTerminology?
    @Published var hybridLexicalState: String?
    @Published var activeRepresentationKind = "POINT"
    @Published private(set) var activeRepresentationIsExplicit = false
    @Published private(set) var discoveryQueryPresentation = DiscoveryQueryPresentation()
    @Published private(set) var resultOrigin: DiscoveryResultOrigin?
    private let bridge: PythonBridge
    private let workspacePreferenceStore: WorkspacePreferenceStore
    let bookmarkStore: SecurityScopedBookmarkStore
    let accessManager: SecurityScopedAccessManager
    private let openPanelPresenter: any OpenPanelPresenting
    private let leaseHolder = ActiveSecurityScopedLeases()
    private var resolvedBookmarkURLs: [SecurityScopedBookmarkSlot: URL] = [:]
    @Published private(set) var slotStates: [SecurityScopedBookmarkSlot: SecurityScopedSlotState] = [:]
    @Published private(set) var reauthorizationPromptQueue: [ReauthorizationPrompt] = []
    @Published private(set) var isReauthorizing = false
    var reauthorizationPrompt: ReauthorizationPrompt? {
        reauthorizationPromptQueue.first
    }
    private var personalLocalLibrarySearchStartupConfiguration: PersonalLocalLibrarySearchStartupConfiguration?
    private var mediaPresentationStartupConfiguration: MediaPresentationStartupConfiguration?
    private var activeLibraryRequestID: UUID?
    private var activeLibraryCatalogRequestID: UUID?
    private var activeCollectionOperationID: UUID?
    private var activeMediaStatusRequestID: UUID?
    private var activeIndexManagerRequestID: UUID?
#if DEBUG
    var collectionResponseBarrierForTesting: (() async -> Void)?
    var mediaStatusResponseBarrierForTesting: (() async -> Void)?
    var indexManagerResponseBarrierForTesting: (() async -> Void)?
    func setSavedWindowReferencesForTesting(_ references: [BridgeSavedWindowReference]) { savedWindowReferences = references }
    func forgetSourceSampleImageForTesting(_ sample: MediaSample, source: BridgeSource) {
        sourceMediaSampleImageIdentities[source.presentationIdentity]?[sample.sampleID] = nil
    }
    func bindPlayerForTesting(_ player: AVPlayer, to owner: PlaybackPresentationOwner) {
        bindPlayer(player, to: owner)
    }
#endif
    private var startupContextID = UUID()
    private(set) var activePersonalLocalSearchID: UUID?
    private var activePersonalLocalPresentationID: UUID?
    private var activePersonalLocalPlaybackID: UUID?
    private var discoverModeContextID = UUID()
    private var personalLocalInputGeneration: UInt64 = 0
    private let makePlaybackPlayer: (URL) -> AVPlayer
    private let seekPlaybackPlayer: @MainActor (AVPlayer, CMTime) async -> Bool
    private let loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])?
    private var activePlaybackSeekTask: Task<Bool, Never>?
    private let mediaImageCache = MediaImageCache()
    private var mediaRequestGeneration: UInt64 = 0
    private var livePersonalLocalMediaAcceptance: PersonalLocalSearchAcceptance?
    private var acknowledgedPersonalLocalAcceptance: PersonalLocalSearchAcceptance?
    private var sourceMediaRequestGeneration: UInt64 = 0
    private var sourceMediaManifestCommitments: [LibrarySourcePresentationIdentity: String] = [:]
    private var sourceMediaSampleImageIdentities: [LibrarySourcePresentationIdentity: [String: MediaImageRequestIdentity]] = [:]
    private var sourceMediaNextOffsets: [LibrarySourcePresentationIdentity: Int] = [:]
    private var sourceMediaScopeKeys: [LibrarySourcePresentationIdentity: SourceKey] = [:]
    private var sourceMediaPendingSelectionIndex: [LibrarySourcePresentationIdentity: Int] = [:]
    private var sourceMediaLoadingMoreIdentity: LibrarySourcePresentationIdentity?
    @Published private(set) var sourceMediaVisibleGroupIndices: [LibrarySourcePresentationIdentity: Int] = [:]
    @Published private(set) var sourceMediaVisibleGroupRevisions: [LibrarySourcePresentationIdentity: UInt64] = [:]
    @Published private(set) var hoveredSourceSampleIdentity: LibrarySourceSamplePresentationIdentity?
    @Published private(set) var sourceMediaInteractionRevision: UInt64 = 0

    var sourceMediaImageIdentity: MediaImageRequestIdentity? {
        guard let identity = selectedSource?.presentationIdentity else { return nil }
        return sourceMediaImageIdentities[identity]
    }

    var sourceMediaLoadingMore: Bool {
        sourceMediaLoadingMoreIdentity == selectedSource?.presentationIdentity
    }

    func personalLocalCardImage(for hit: PersonalLocalSearchHit) -> CGImage? {
        guard let identity = personalLocalCardImageIdentities[hit.id] else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func selectedPersonalLocalImage(for hit: PersonalLocalSearchHit) -> CGImage? {
        guard selectedPersonalLocalImageHitID == hit.id,
              let identity = selectedPersonalLocalImageIdentity else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaImage(for source: BridgeSource) -> CGImage? {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let identity = sourceMediaImageIdentity,
              case .source(let key) = identity.scope,
              key.streamIndex == Int64(source.stream_index),
              key.occurrenceID == source.occurrence_id,
              key.sourceRevisionID == source.revision_id,
              key.sourceSHA256 == source.source_sha256 else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaThumbnail(for source: BridgeSource, sample: MediaSample) -> CGImage? {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              sourceMediaManifestCommitments[source.presentationIdentity] == sample.parentCommitmentSHA256,
              let identity = sourceMediaSampleImageIdentities[source.presentationIdentity]?[sample.sampleID],
              case .source(let key) = identity.scope,
              key.streamIndex == Int64(source.stream_index), key.occurrenceID == source.occurrence_id,
              key.sourceRevisionID == source.revision_id, key.sourceSHA256 == source.source_sha256 else { return nil }
        return mediaImageCache.cachedImage(for: identity)
    }

    func sourceMediaHasMoreSamples(for source: BridgeSource) -> Bool {
        sourceMediaNextOffsets[source.presentationIdentity] != nil
    }

    func sourceMediaVisibleGroup(for source: BridgeSource) -> Int {
        sourceMediaVisibleGroupIndices[source.presentationIdentity] ?? 0
    }

    func sourceMediaVisibleGroupRevision(for source: BridgeSource) -> UInt64 {
        sourceMediaVisibleGroupRevisions[source.presentationIdentity] ?? 0
    }

    func sourceMediaVisibleTiles(for source: BridgeSource) -> [LibrarySourceSampleTile] {
        LibrarySourceSampleGroups.project(
            samples: sourceMediaSamples[source.presentationIdentity] ?? [],
            sourceIdentity: source.presentationIdentity,
            groupIndex: sourceMediaVisibleGroup(for: source)
        )
    }

    func sourceMediaGroupCount(for source: BridgeSource) -> Int {
        let count = sourceMediaSamples[source.presentationIdentity]?.count ?? 0
        return max(1, (count + LibrarySourceSampleGroups.maximumVisibleSamples - 1) / LibrarySourceSampleGroups.maximumVisibleSamples)
    }

    func moveSourceMediaGroup(_ delta: Int, for source: BridgeSource) {
        let identity = source.presentationIdentity
        let next = min(max(0, sourceMediaVisibleGroup(for: source) + delta), sourceMediaGroupCount(for: source) - 1)
        setSourceMediaVisibleGroup(next, for: identity)
    }

    private func setSourceMediaVisibleGroup(_ next: Int, for identity: LibrarySourcePresentationIdentity) {
        let current = sourceMediaVisibleGroupIndices[identity] ?? 0
        guard next != current else { return }
        hoveredSourceSampleIdentity = nil
        var visibleGroups = sourceMediaVisibleGroupIndices
        visibleGroups[identity] = next
        sourceMediaVisibleGroupIndices = visibleGroups
        var revisions = sourceMediaVisibleGroupRevisions
        revisions[identity] = (revisions[identity] ?? 0) &+ 1
        sourceMediaVisibleGroupRevisions = revisions
    }

    func selectedSourceMediaSampleIdentity(for source: BridgeSource) -> LibrarySourceSamplePresentationIdentity? {
        guard let samples = sourceMediaSamples[source.presentationIdentity],
              let index = sourceMediaSelectionIndex[source.presentationIdentity], samples.indices.contains(index) else { return nil }
        return LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: samples[index].sampleID)
    }

    func selectSourceMediaSample(_ tile: LibrarySourceSampleTile, for source: BridgeSource) {
        guard tile.identity.source == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity],
              samples.indices.contains(tile.globalIndex), samples[tile.globalIndex] == tile.sample,
              tile.identity.sampleID == tile.sample.sampleID,
              LibrarySourceSampleGroups.visibleRange(sampleCount: samples.count, groupIndex: sourceMediaVisibleGroup(for: source)).contains(tile.globalIndex) else { return }
        selectSourceMediaSample(tile.globalIndex, for: source)
    }

    func moveSourceMediaSelection(by delta: Int, for source: BridgeSource) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity], !samples.isEmpty else { return }
        let current = sourceMediaSelectionIndex[source.presentationIdentity] ?? 0
        guard let next = ResearchFocusPresentation.steppedSampleIndex(current: current, delta: delta, count: samples.count) else { return }
        selectSourceMediaSample(next, for: source)
    }

    func setHoveredSourceSample(
        _ tile: LibrarySourceSampleTile?, groupIndex: Int, groupRevision: UInt64,
        interactionRevision: UInt64, for source: BridgeSource
    ) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              groupIndex == sourceMediaVisibleGroup(for: source),
              groupRevision == sourceMediaVisibleGroupRevision(for: source),
              interactionRevision == sourceMediaInteractionRevision else { return }
        guard let tile else {
            hoveredSourceSampleIdentity = nil
            return
        }
        guard sourceMediaVisibleTiles(for: source).contains(tile),
              sourceMediaThumbnail(for: source, sample: tile.sample) != nil else {
            hoveredSourceSampleIdentity = nil
            return
        }
        hoveredSourceSampleIdentity = tile.identity
    }

    func sourceMediaDisplayPresentation(for source: BridgeSource) -> LibrarySourceMediaDisplayPresentation? {
        if let hoveredSourceSampleIdentity, hoveredSourceSampleIdentity.source == source.presentationIdentity,
           let sample = sourceMediaSamples[source.presentationIdentity]?.first(where: { $0.sampleID == hoveredSourceSampleIdentity.sampleID }),
           let image = sourceMediaThumbnail(for: source, sample: sample) {
            return LibrarySourceMediaDisplayPresentation(image: image,
                identity: hoveredSourceSampleIdentity, sample: sample, isHover: true)
        }
        if let samples = sourceMediaSamples[source.presentationIdentity],
           let index = sourceMediaSelectionIndex[source.presentationIdentity], samples.indices.contains(index),
           let image = sourceMediaThumbnail(for: source, sample: samples[index]) {
            return LibrarySourceMediaDisplayPresentation(image: image,
                identity: LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: samples[index].sampleID),
                sample: samples[index], isHover: false)
        }
        guard let image = sourceMediaImage(for: source) else { return nil }
        let samples = sourceMediaSamples[source.presentationIdentity] ?? []
        let selectedIndex = sourceMediaSelectionIndex[source.presentationIdentity]
        let sample = selectedIndex.flatMap { samples.indices.contains($0) ? samples[$0] : nil }
        let identity = sample.map { LibrarySourceSamplePresentationIdentity(source: source.presentationIdentity, sampleID: $0.sampleID) }
        return LibrarySourceMediaDisplayPresentation(image: image, identity: identity, sample: sample, isHover: false)
    }

    func sourceMediaDisplayImage(for source: BridgeSource) -> CGImage? {
        sourceMediaDisplayPresentation(for: source)?.image
    }
    private var activeSearchSubmissionID: UUID?
    private var activeSimilarityRequestID: UUID?
    private var activeDiscoveryOperationID: UUID?

    init(
        launcherArguments: [String] = [], bridge: PythonBridge = PythonBridge(),
        makePlaybackPlayer: @escaping (URL) -> AVPlayer = { AVPlayer(url: $0) },
        seekPlaybackPlayer: @escaping @MainActor (AVPlayer, CMTime) async -> Bool = {
            player, target in
            await PlaybackController.seekWhenReady(player: player, to: target)
        },
        loadPlaybackTrackSegments: ((URL) async throws -> [PlaybackSegmentMapping])? = nil,
        workspacePreferenceDefaults: UserDefaults? = nil,
        bookmarkStore: SecurityScopedBookmarkStore? = nil,
        accessManager: SecurityScopedAccessManager = SecurityScopedAccessManager(),
        openPanelPresenter: any OpenPanelPresenting = SystemOpenPanelPresenter(),
        desktopSettingsStore: DesktopSettingsStore? = nil
    ) {
        let coreStartup = CoreBridgeStartupConfiguration.parse(arguments: launcherArguments)
        self.bridge = bridge
        let preferenceStore = WorkspacePreferenceStore(defaults: workspacePreferenceDefaults)
        self.workspacePreferenceStore = preferenceStore
        self.bookmarkStore = bookmarkStore ?? SecurityScopedBookmarkStore(defaults: workspacePreferenceDefaults)
        self.accessManager = accessManager
        self.openPanelPresenter = openPanelPresenter
        self.desktopSettingsStore = desktopSettingsStore ?? (workspacePreferenceDefaults === UserDefaults.standard
            ? (try? DesktopSettingsStore.applicationDefault()) : nil)
        self.coreStartupOverrides = coreStartup
        self.workspacePresentation = preferenceStore.load()
        self.makePlaybackPlayer = makePlaybackPlayer
        self.seekPlaybackPlayer = seekPlaybackPlayer
        self.loadPlaybackTrackSegments = loadPlaybackTrackSegments
        personalLocalLibrarySearchCapability = PersonalLocalLibrarySearchStartupConfiguration.parse(arguments: launcherArguments)
        personalLocalLibrarySearchStartupConfiguration = personalLocalLibrarySearchCapability.startupConfiguration
        mediaPresentationStartupConfiguration = MediaPresentationStartupConfiguration.parse(arguments: launcherArguments)
        if let coreStartup {
            pythonPath = coreStartup.pythonPath
            projectRoot = coreStartup.projectRoot
            manifestPath = coreStartup.manifestPath
            indexRoot = coreStartup.indexRoot
            sourceManifestPaths = coreStartup.sourceManifestPaths
            allowedInventoryRoot = coreStartup.allowedInventoryRoot
            expectedAttestationSHA256 = coreStartup.expectedAttestationSHA256
            modelProfilePath = coreStartup.modelProfilePath
            hybridConfigPath = coreStartup.hybridConfigPath
            videoConfigPath = coreStartup.videoConfigPath
            actualPilotRetrievalConfiguration = coreStartup.actualPilotRetrievalConfiguration
            personalLocalRetrievalConfiguration = coreStartup.personalLocalRetrievalConfiguration
            developmentRuntimeOverride = coreStartup.developmentRuntimeOverride
            workspaceRoot = coreStartup.workspaceRoot
            syntheticRecoveryConfigPath = coreStartup.syntheticRecoveryConfigPath
            allowHostWorkspaceFallback = coreStartup.allowHostWorkspaceFallback
            if let attributeVerifiedOccurrences = coreStartup.attributeVerifiedOccurrences {
                self.attributeVerifiedOccurrences = attributeVerifiedOccurrences
            }
            if actualPilotRetrievalConfiguration != nil || personalLocalRetrievalConfiguration != nil {
                retrievalMode = .video
            }
        }
        loadDesktopSettings(showStatus: false)
        restorePersistedSecurityScopedBookmarks()
    }

    func saveDesktopSettings() {
        guard let desktopSettingsStore else {
            settingsFileStatus = "Application settings are disabled for isolated or ephemeral preference runs."
            return
        }
        do {
            try desktopSettingsStore.save(currentDesktopSettingsDocument)
            savedDesktopPresentation = workspacePresentation
            workspacePreferenceStore.save(workspacePresentation)
            settingsFileStatus = "Saved. Restart the app to load this file automatically."
        } catch {
            settingsFileStatus = "Could not save settings: \(error.localizedDescription)"
        }
    }

    func reloadDesktopSettings() {
        loadDesktopSettings(showStatus: true)
    }

    func clearDesktopSettings() {
        guard let desktopSettingsStore else {
            settingsFileStatus = "Application settings are disabled for isolated or ephemeral preference runs."
            return
        }
        do {
            try desktopSettingsStore.clear()
            savedDesktopPresentation = nil
            workspacePreferenceStore.save(workspacePresentation)
            settingsFileStatus = "Saved settings cleared. Current values are unchanged."
        } catch {
            settingsFileStatus = "Could not clear settings: \(error.localizedDescription)"
        }
    }

    func revealDesktopSettings() {
        guard let desktopSettingsStore else {
            settingsFileStatus = "Could not locate the application settings folder."
            return
        }
        guard FileManager.default.fileExists(atPath: desktopSettingsStore.fileURL.path) else {
            settingsFileStatus = "Choose Save Settings to create the JSON file before opening it in Finder."
            return
        }
        NSWorkspace.shared.activateFileViewerSelecting([desktopSettingsStore.fileURL])
    }

    private var currentDesktopSettingsDocument: DesktopSettingsDocument {
        var document = DesktopSettingsDocument(
            manifestPath: manifestPath,
            indexRoot: indexRoot, modelProfilePath: modelProfilePath,
            sourceManifestPaths: sourceManifestPaths,
            expectedAttestationSHA256: expectedAttestationSHA256,
            allowedInventoryRoot: allowedInventoryRoot,
            attributeVerifiedOccurrences: attributeVerifiedOccurrences,
            hybridConfigPath: hybridConfigPath, videoConfigPath: videoConfigPath
        )
        document.presentation = WorkspacePreferenceRecord(workspacePresentation)
        return document
    }

    private func applySavedPresentation(_ presentation: WorkspacePresentation) {
        isApplyingSavedDesktopSettings = true
        defer { isApplyingSavedDesktopSettings = false }
        workspacePresentation = presentation
    }

    private func loadDesktopSettings(showStatus: Bool) {
        guard let desktopSettingsStore else {
            if showStatus { settingsFileStatus = "Application settings are disabled for isolated or ephemeral preference runs." }
            return
        }
        do {
            guard let settings = try desktopSettingsStore.load() else {
                savedDesktopPresentation = nil
                if showStatus { settingsFileStatus = "No saved settings file exists yet." }
                return
            }
            if let record = settings.presentation {
                savedDesktopPresentation = record.presentation
                applySavedPresentation(record.presentation)
            } else {
                savedDesktopPresentation = nil
            }
            let overrides = coreStartupOverrides
            manifestPath = overrides.flatMap { $0.manifestPath.isEmpty ? nil : $0.manifestPath } ?? settings.manifestPath
            indexRoot = overrides.flatMap { $0.indexRoot.isEmpty ? nil : $0.indexRoot } ?? settings.indexRoot
            modelProfilePath = overrides.flatMap { $0.modelProfilePath.isEmpty ? nil : $0.modelProfilePath } ?? settings.modelProfilePath
            sourceManifestPaths = overrides.flatMap { $0.sourceManifestPaths.isEmpty ? nil : $0.sourceManifestPaths } ?? settings.sourceManifestPaths
            expectedAttestationSHA256 = overrides.flatMap { $0.expectedAttestationSHA256.isEmpty ? nil : $0.expectedAttestationSHA256 } ?? settings.expectedAttestationSHA256
            allowedInventoryRoot = overrides.flatMap { $0.allowedInventoryRoot.isEmpty ? nil : $0.allowedInventoryRoot } ?? settings.allowedInventoryRoot
            attributeVerifiedOccurrences = overrides?.attributeVerifiedOccurrences ?? settings.attributeVerifiedOccurrences
            hybridConfigPath = overrides.flatMap { $0.hybridConfigPath.isEmpty ? nil : $0.hybridConfigPath } ?? settings.hybridConfigPath
            videoConfigPath = overrides.flatMap { $0.videoConfigPath.isEmpty ? nil : $0.videoConfigPath } ?? settings.videoConfigPath
            settingsFileStatus = "Loaded editable settings from the application support file. File paths do not grant access or activate model serving."
        } catch {
            settingsFileStatus = "Saved settings could not be loaded: \(error.localizedDescription)"
        }
    }

    private func restorePersistedSecurityScopedBookmarks() {
        for slot in SecurityScopedBookmarkSlot.startupSlots {
            do {
                guard let url = try bookmarkStore.resolveBookmark(for: slot) else {
                    slotStates[slot] = bookmarkStore.state(for: slot)
                    continue
                }
                resolvedBookmarkURLs[slot] = url
                slotStates[slot] = bookmarkStore.state(for: slot)
                applyResolvedBookmarkURL(url, for: slot, onlyIfEmpty: true)
            } catch {
                let state = bookmarkStore.state(for: slot)
                slotStates[slot] = state
                if case .reauthorizationRequired(let reason) = state {
                    enqueueReauthorizationPrompt(slot: slot, message: reason)
                    status = reason
                }
            }
        }
        restorePersonalLibraryBookmarks()
    }

    func restorePersonalLibraryBookmarks() {
        for libraryID in bookmarkStore.allPersonalLibraryIDs() {
            let slot = SecurityScopedBookmarkSlot.personalLibrary(libraryID)
            do {
                guard let url = try bookmarkStore.resolveBookmark(for: slot) else { continue }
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
        let path = url.path
        switch slot {
        case .workspaceRoot:
            if !onlyIfEmpty || workspaceRoot.isEmpty { workspaceRoot = path }
        case .manifestFile:
            if !onlyIfEmpty || manifestPath.isEmpty { manifestPath = path }
        case .indexRoot:
            if !onlyIfEmpty || indexRoot.isEmpty { indexRoot = path }
        case .sourceDirectory:
            if !onlyIfEmpty || allowedInventoryRoot.isEmpty { allowedInventoryRoot = path }
        case .mediaPresentationConfig:
            break
        case .pythonRuntime:
            if !onlyIfEmpty || pythonPath.isEmpty { pythonPath = path }
        case .projectRoot:
            if !onlyIfEmpty || projectRoot.isEmpty { projectRoot = path }
        case .personalLibrary:
            break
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
    private func authorizeSelectedSlotURL(_ url: URL, for slot: SecurityScopedBookmarkSlot) -> URL? {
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

    @discardableResult
    func reauthorizePersonalLibrary(
        _ id: String,
        url: URL,
        onRelinked: (@MainActor (ManagedLibraryReply) -> Void)? = nil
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

        bookmarkStore.commitStagedBookmarkData(stagedBookmarkData, for: url, slot: slot)
        resolvedBookmarkURLs[slot] = url
        slotStates[slot] = .authorized(path: url.standardizedFileURL.path)
        ensureBridgeAccessLease()
        completeReauthorizationPrompt(for: slot)

        do {
            let refreshedStatus = try await manageLibrary(.library_status, [
                "library_id": id,
            ])
            try refreshedStatus.validateStatus(for: id)
            onRelinked?(refreshedStatus)
            status = "Reauthorized \(slot.displayName): \(url.lastPathComponent)"
            return true
        } catch {
            let refreshMessage = personalLibraryErrorMessage(error)
            status = "Reauthorized and relinked \(slot.displayName), but status refresh failed: \(refreshMessage)"
            return true
        }
    }

    func reauthorizeSlot(
        _ slot: SecurityScopedBookmarkSlot,
        onPersonalLibraryRelinked: (@MainActor (String, ManagedLibraryReply) -> Void)? = nil
    ) {
        switch slot {
        case .workspaceRoot: chooseWorkspaceFolder()
        case .manifestFile: chooseManifestFile()
        case .indexRoot: chooseIndexFolder()
        case .sourceDirectory: chooseSourceDirectory()
        case .pythonRuntime: choosePythonRuntime()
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

    var discoveryOperationContextID: UUID { startupContextID }

    var personalLocalDiscoveryClient: PersonalLocalDiscoveryClient {
        ensureBridgeAccessLease()
        return PythonBridgePersonalLocalDiscoveryClient(
            bridge: bridge,
            settings: startupSettings,
            startupContextID: startupContextID,
            onSearchStarted: { [weak self] operationID, contextID, configuration in
                self?.recordPersonalLocalLibrarySearchStarted(operationID, configuration: configuration, contextID: contextID)
            },
            onSearchAccepted: { [weak self] operationID, contextID, configuration, requestID, querySHA256 in
                self?.recordPersonalLocalLibrarySearchAccepted(
                    configuration, contextID: contextID, operationID: operationID,
                    requestID: requestID, querySHA256: querySHA256
                )
            },
            onSearchUnavailable: { [weak self] operationID, contextID, configuration, reason in
                self?.recordPersonalLocalLibrarySearchUnavailable(
                    reason, configuration: configuration, contextID: contextID, operationID: operationID
                )
            }
        )
    }

    private func recordPersonalLocalLibrarySearchStarted(
        _ operationID: UUID, configuration: PersonalLocalLibrarySearchStartupConfiguration, contextID: UUID
    ) {
        guard contextID == startupContextID,
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = operationID
        personalLocalLibrarySearchCapability = .configured(configuration)
    }

    private func recordPersonalLocalLibrarySearchAccepted(
        _ configuration: PersonalLocalLibrarySearchStartupConfiguration, contextID: UUID,
        operationID: UUID, requestID: String, querySHA256: String
    ) {
        guard contextID == startupContextID,
              activePersonalLocalSearchID == operationID,
              !requestID.isEmpty,
              isValidSHA256(querySHA256),
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = nil
        personalLocalLibrarySearchCapability = .operationallyAccepted(
            configuration, requestID: requestID, startupContextID: contextID, querySHA256: querySHA256
        )
    }

    private func recordPersonalLocalLibrarySearchUnavailable(
        _ reason: String,
        configuration: PersonalLocalLibrarySearchStartupConfiguration,
        contextID: UUID,
        operationID: UUID
    ) {
        guard contextID == startupContextID,
              activePersonalLocalSearchID == operationID,
              configuration == personalLocalLibrarySearchStartupConfiguration else { return }
        activePersonalLocalSearchID = nil
        personalLocalLibrarySearchCapability = .unavailableOrError(
            reason, configuration
        )
    }

    var startupSettings: BridgeStartupSettings {
        BridgeStartupSettings(
            pythonPath: pythonPath,
            projectRoot: projectRoot,
            manifestPath: manifestPath,
            indexRoot: indexRoot,
            modelProfilePath: modelProfilePath,
            sourceManifestPaths: sourceManifestPaths,
            expectedAttestationSHA256: expectedAttestationSHA256,
            allowedInventoryRoot: allowedInventoryRoot,
            attributeVerifiedOccurrences: attributeVerifiedOccurrences,
            hybridConfigPath: hybridConfigPath,
            videoConfigPath: videoConfigPath,
            localV2Selected: localV2Selected,
            localV2ConfigPath: localV2ConfigPath,
            expectedLocalV2ConfigSHA256: expectedLocalV2ConfigSHA256,
            mediaPresentationConfigPath: mediaPresentationStartupConfiguration?.configPath ?? "",
            expectedMediaPresentationConfigSHA256: mediaPresentationStartupConfiguration?.configSHA256 ?? "",
            personalLocalLibrarySearchConfiguration: personalLocalLibrarySearchStartupConfiguration,
            actualPilotRetrievalConfiguration: actualPilotRetrievalConfiguration,
            personalLocalRetrievalConfiguration: personalLocalRetrievalConfiguration,
            developmentRuntimeOverride: developmentRuntimeOverride,
            workspaceRoot: workspaceRoot,
            syntheticRecoveryConfigPath: syntheticRecoveryConfigPath,
            allowHostWorkspaceFallback: allowHostWorkspaceFallback
        )
    }

    var configuredWorkspaceReleaseLabel: String {
        if !workspaceRoot.isEmpty {
            return "\(workspaceRoot)/runtime/current"
        }
        if let plistRoot = discoveryWorkspaceRoot, !plistRoot.isEmpty {
            return "\(plistRoot)/runtime/current"
        }
        if let envRoot = ProcessInfo.processInfo.environment["VIP_WORKSPACE"], !envRoot.isEmpty {
            return "\(envRoot)/runtime/current"
        }
        return "Unconfigured (set VIP_WORKSPACE or --workspace-root)"
    }

    private func clearPresentationAndSelection() {
        candidates = []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        acknowledgedActualPilotSnapshot = nil
        acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        hybridTerminology = nil
        hybridLexicalState = nil
        activeRepresentationKind = retrievalMode == .video ? "VIDEO_WINDOW" : "POINT"
        activeRepresentationIsExplicit = false
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        resultOrigin = nil
    }

    private func invalidateDiscoveryRequestState() {
        discoveryQueryPresentation.invalidate()
        activeSearchSubmissionID = nil
        activeSimilarityRequestID = nil
        resultOrigin = nil
    }

    private func completeDiscoveryOperation(_ operationID: UUID) {
        guard activeDiscoveryOperationID == operationID else { return }
        activeDiscoveryOperationID = nil
        if activeSearchSubmissionID == operationID { activeSearchSubmissionID = nil }
        if activeSimilarityRequestID == operationID { activeSimilarityRequestID = nil }
        isWorking = false
    }

    func handleRetrievalModeChange() {
        bridge.invalidatePresentation()
        invalidateDiscoveryRequestState()
        clearPresentationAndSelection()
        status = "Mode changed to \(retrievalMode.rawValue). Run search to query."
    }

    private func handleDiscoverSearchModeChange() {
        discoverModeContextID = UUID()
        sourceMediaRequestGeneration &+= 1
        sourceMediaLoadingMoreIdentity = nil
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        bridge.invalidatePresentation()
        invalidateDiscoveryRequestState()
        clearPresentationAndSelection()
        revokePersonalLocalPresentationAcceptance()
        livePersonalLocalMediaAcceptance = nil
        selectedPersonalLocalHit = nil
        personalLocalAcceptance = nil
        acknowledgedPersonalLocalAcceptance = nil
        clearPlayer()
        if discoverSearchMode == .workspace {
            personalLocalHits = []
        } else {
            personalLocalStatus = "Personal Local session is not connected."
        }
    }

    private func invalidatePersonalLocalResultsForQueryChange() {
        personalLocalInputGeneration &+= 1
        discoverModeContextID = UUID()
        mediaRequestGeneration &+= 1
        revokePersonalLocalPresentationAcceptance()
        livePersonalLocalMediaAcceptance = nil
        if !isWorking { personalLocalStatus = personalLocalHits.isEmpty
            ? "Run search to query the current text."
            : "Showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query") · submit to replace." }
    }

    private func revokePersonalLocalPresentationAcceptance() {
        activePersonalLocalSearchID = nil
        if let configuration = personalLocalLibrarySearchStartupConfiguration {
            personalLocalLibrarySearchCapability = .configured(configuration)
        }
    }

    private func isCurrentPersonalLocalSearch(
        presentationID: UUID, contextID: UUID, modeContextID: UUID,
        settings: BridgeStartupSettings, query: String, topK: Int
    ) -> Bool {
        !Task.isCancelled && activePersonalLocalPresentationID == presentationID &&
            startupContextID == contextID && startupSettings == settings &&
            discoverModeContextID == modeContextID && personalLocalQuery == query &&
            personalLocalTopK == topK && discoverSearchMode == .personalLocal
    }

    private func restorePersonalLocalStatusAfterInvalidatedSearch(
        presentationID: UUID, contextID: UUID, submittedQuery: String, inputGeneration: UInt64
    ) {
        guard activePersonalLocalPresentationID == presentationID,
              startupContextID == contextID, discoverSearchMode == .personalLocal else { return }
        if personalLocalHits.isEmpty {
            if Task.isCancelled {
                personalLocalStatus = "Personal Local search was cancelled."
            } else if personalLocalInputGeneration != inputGeneration {
                personalLocalStatus = "Personal Local search context changed before acceptance."
            } else {
                personalLocalStatus = "Personal Local session is not connected."
            }
        } else {
            personalLocalStatus = "Showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query") · submit to replace."
        }
    }

    func searchPersonalLocal(using suppliedClient: PersonalLocalDiscoveryClient? = nil) async {
        guard discoverSearchMode == .personalLocal, !isWorking else { return }
        guard personalLocalLibrarySearchStartupConfiguration != nil else {
            personalLocalHits = []
            personalLocalStatus = "Personal Local capability is unavailable."
            return
        }
        let submittedQuery = personalLocalQuery
        let submittedTopK = personalLocalTopK
        let submittedInputGeneration = personalLocalInputGeneration
        guard !submittedQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            personalLocalHits = []
            selectedPersonalLocalHit = nil
            personalLocalStatus = "Enter a search query."
            return
        }
        guard (1...100).contains(personalLocalTopK) else {
            personalLocalHits = []
            selectedPersonalLocalHit = nil
            personalLocalStatus = "Result limit must be between 1 and 100."
            return
        }

        let presentationID = UUID()
        let contextID = startupContextID
        let modeContextID = discoverModeContextID
        let settings = startupSettings
        activePersonalLocalPresentationID = presentationID
        personalLocalStatus = personalLocalHits.isEmpty
            ? "Searching Personal Local index…"
            : "Searching Personal Local index… · showing accepted results for: \(personalLocalAcceptance?.query ?? "previous query")"
        isWorking = true
        defer {
            if activePersonalLocalPresentationID == presentationID {
                activePersonalLocalPresentationID = nil
                isWorking = false
            }
        }

        do {
            let response = try await (suppliedClient ?? personalLocalDiscoveryClient)
                .searchPersonalLocalLibrary(query: submittedQuery, topK: submittedTopK)
            guard isCurrentPersonalLocalSearch(
                presentationID: presentationID, contextID: contextID, modeContextID: modeContextID,
                settings: settings, query: submittedQuery, topK: submittedTopK
            ) else {
                restorePersonalLocalStatusAfterInvalidatedSearch(
                    presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                    inputGeneration: submittedInputGeneration
                )
                return
            }
            var acceptedMediaSnapshot: PersonalLocalSearchAcceptance?
            if response.status == "OK" || response.status == "NO_MATCH" {
                guard let queryID = response.query_id, !queryID.isEmpty,
                      let snapshot = response.snapshot_sha256, !snapshot.isEmpty,
                      let compatibility = response.compatibility_sha256, !compatibility.isEmpty,
                      (response.query == nil || response.query == submittedQuery),
                      response.query_sha256 == querySHA256(submittedQuery) else {
                    personalLocalStatus = personalLocalHits.isEmpty
                        ? "Personal Local response did not match the submitted query or snapshot."
                        : "Showing previous accepted results. The new response did not match the submitted query or snapshot."
                    return
                }
                let requestID: String?
                if case .operationallyAccepted(_, let acceptedRequestID, let acceptedContextID, let acceptedDigest) = personalLocalLibrarySearchCapability,
                   acceptedContextID == contextID, acceptedDigest == response.query_sha256 {
                    requestID = acceptedRequestID
                } else {
                    requestID = nil
                }
                if let configuration = personalLocalLibrarySearchStartupConfiguration {
                    acceptedMediaSnapshot = PersonalLocalSearchAcceptance(
                        query: submittedQuery,
                        queryID: queryID,
                        snapshotSHA256: snapshot,
                        compatibilitySHA256: compatibility,
                        querySHA256: response.query_sha256 ?? "",
                        topK: submittedTopK,
                        hitCount: response.hits.count,
                        requestID: requestID,
                        startupContextID: contextID,
                        configuration: configuration
                    )
                }
                // Acknowledgement establishes the exact hit set used by collection saves. It is
                // independent from optional visual presentation and never implies availability.
                livePersonalLocalMediaAcceptance = nil
                acknowledgedPersonalLocalAcceptance = nil
                mediaRequestGeneration &+= 1
                if suppliedClient == nil {
                    guard let acceptedMediaSnapshot,
                          await acknowledgePersonalLocalSnapshot(acceptedMediaSnapshot, settings: settings, contextID: contextID) else {
                        guard isCurrentPersonalLocalSearch(
                            presentationID: presentationID, contextID: contextID, modeContextID: modeContextID,
                            settings: settings, query: submittedQuery, topK: submittedTopK
                        ) else {
                            restorePersonalLocalStatusAfterInvalidatedSearch(
                                presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                                inputGeneration: submittedInputGeneration
                            )
                            return
                        }
                        personalLocalStatus = "Showing previous accepted results. Search acknowledgement failed."
                        return
                    }
                    acknowledgedPersonalLocalAcceptance = acceptedMediaSnapshot
                    guard isCurrentPersonalLocalSearch(
                        presentationID: presentationID, contextID: contextID, modeContextID: modeContextID,
                        settings: settings, query: submittedQuery, topK: submittedTopK
                    ) else {
                        restorePersonalLocalStatusAfterInvalidatedSearch(
                            presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                            inputGeneration: submittedInputGeneration
                        )
                        return
                    }
                    livePersonalLocalMediaAcceptance = mediaPresentationStartupConfiguration == nil ? nil : acceptedMediaSnapshot
                }
                selectedPersonalLocalHit = nil
                clearPlayer()
                personalLocalAcceptance = acceptedMediaSnapshot
                mediaRequestGeneration &+= 1
                personalLocalCardImageIdentities = [:]
                selectedPersonalLocalImageIdentity = nil
                selectedPersonalLocalImageHitID = nil
                personalLocalMediaSamples = [:]
                personalLocalMediaSelectionIndex = [:]
            } else {
                // Keep the prior accepted search and its visuals until a complete, valid replacement arrives.
            }
            guard isCurrentPersonalLocalSearch(
                presentationID: presentationID, contextID: contextID, modeContextID: modeContextID,
                settings: settings, query: submittedQuery, topK: submittedTopK
            ) else {
                restorePersonalLocalStatusAfterInvalidatedSearch(
                    presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                    inputGeneration: submittedInputGeneration
                )
                return
            }
            switch response.status {
            case "OK":
                personalLocalHits = response.hits
                personalLocalStatus = "Found \(response.hits.count) source-attributed result(s)."
                if let acceptedMediaSnapshot, mediaPresentationStartupConfiguration != nil {
                    await requestVisibleMedia(for: response.hits, acceptance: acceptedMediaSnapshot,
                                              settings: settings, contextID: contextID)
                }
            case "NO_MATCH":
                personalLocalHits = []
                personalLocalCardImageIdentities = [:]
                selectedPersonalLocalImageIdentity = nil
                selectedPersonalLocalImageHitID = nil
                personalLocalMediaSamples = [:]
                personalLocalMediaSelectionIndex = [:]
                personalLocalMediaStatus = "No matching moments have visual samples."
                personalLocalStatus = "No matching moments were found."
            case "UNAVAILABLE", "ERROR":
                let message = response.error_code ?? "Personal Local search is unavailable."
                personalLocalStatus = personalLocalHits.isEmpty ? message : "Showing previous accepted results. \(message)"
            default:
                let message = "Unexpected Personal Local response: \(response.status)."
                personalLocalStatus = personalLocalHits.isEmpty ? message : "Showing previous accepted results. \(message)"
            }
        } catch {
            guard isCurrentPersonalLocalSearch(
                presentationID: presentationID, contextID: contextID, modeContextID: modeContextID,
                settings: settings, query: submittedQuery, topK: submittedTopK
            ) else {
                restorePersonalLocalStatusAfterInvalidatedSearch(
                    presentationID: presentationID, contextID: contextID, submittedQuery: submittedQuery,
                    inputGeneration: submittedInputGeneration
                )
                return
            }
            let message = "Personal Local search failed: \(error.localizedDescription)"
            personalLocalStatus = personalLocalHits.isEmpty ? message : "Showing previous accepted results. \(message)"
        }
    }

    func selectPersonalLocalHit(_ hit: PersonalLocalSearchHit) {
        guard let currentHit = personalLocalHits.first(where: { $0.id == hit.id }), currentHit == hit else { return }
        guard discoverSearchMode == .personalLocal,
              WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking),
              personalLocalHits.contains(currentHit) else { return }
        selectedPersonalLocalHit = currentHit
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        sourceMediaRequestGeneration &+= 1
        selectedPersonalLocalImageHitID = currentHit.id
        selectedPersonalLocalImageIdentity = nil
        mediaImageCache.select(nil)
        selectedCandidate = nil
        selectedVideoHit = nil
        clearPlayer()
        previewStatus = "Original playback not requested."
        if let acceptance = personalLocalAcceptance,
           livePersonalLocalMediaAcceptance == acceptance,
           mediaPresentationStartupConfiguration != nil {
            let sampleID = personalLocalMediaSamples[currentHit.id]?.first(where: { $0.profile == "SELECTED" })?.sampleID
            personalLocalMediaStatus = "Loading selected visual for the acknowledged result…"
            let settings = startupSettings
            let contextID = startupContextID
            Task { await requestSelectedMedia(for: currentHit, acceptance: acceptance, sampleID: sampleID,
                                               generation: generation, settings: settings, contextID: contextID) }
        } else {
            personalLocalMediaStatus = "Historical result selected; live visual access requires its current acknowledged snapshot."
        }
    }

    func selectPersonalLocalSample(_ index: Int, for hit: PersonalLocalSearchHit) {
        guard selectedPersonalLocalHit == hit,
              let samples = personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
              samples.indices.contains(index), let acceptance = personalLocalAcceptance,
              livePersonalLocalMediaAcceptance == acceptance else { return }
        guard samples[index].mediaState == .ready else {
            personalLocalMediaStatus = "Selected visual sample is unavailable; previous admitted image remains selected."
            return
        }
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        mediaImageCache.select(nil)
        let settings = startupSettings
        let contextID = startupContextID
        personalLocalMediaStatus = "Loading selected sample at PTS \(samples[index].pts)…"
        Task { await requestSelectedMedia(for: hit, acceptance: acceptance, sampleID: samples[index].sampleID,
                                           generation: generation, settings: settings, contextID: contextID,
                                           requestedIndex: index) }
    }

    private func mediaScope(for hit: PersonalLocalSearchHit, acceptance: PersonalLocalSearchAcceptance) throws -> MediaScope {
        let keyData = try JSONSerialization.data(withJSONObject: personalLocalWindowHitIdentity(hit, acceptance: acceptance), options: [.sortedKeys])
        return .window(try JSONDecoder().decode(HitKey.self, from: keyData))
    }

    private func personalLocalWindowHitIdentity(_ hit: PersonalLocalSearchHit,
                                                acceptance: PersonalLocalSearchAcceptance) -> [String: Any] {
        [
            "query_id": acceptance.queryID, "query_sha256": acceptance.querySHA256,
            "snapshot_sha256": acceptance.snapshotSHA256, "compatibility_sha256": acceptance.compatibilitySHA256,
            "generation_id": hit.generation_id, "revision_id": hit.revision_id,
            "row_id": hit.row_id, "expected_ordinal": hit.expected_ordinal,
            "window_fingerprint": hit.window_fingerprint, "occurrence_id": hit.occurrence_id,
            "source_revision_id": hit.source_revision_id, "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index, "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive, "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        ]
    }

    private func acknowledgePersonalLocalSnapshot(_ acceptance: PersonalLocalSearchAcceptance,
                                          settings: BridgeStartupSettings, contextID: UUID) async -> Bool {
        guard contextID == startupContextID, settings == startupSettings else { return false }
        do {
            let envelope = try await mediaExchange("media_accept_snapshot", arguments: [
                "query_id": acceptance.queryID, "query_sha256": acceptance.querySHA256,
                "snapshot_sha256": acceptance.snapshotSHA256,
                "compatibility_sha256": acceptance.compatibilitySHA256,
            ], settings: settings, as: MediaAckPayload.self)
            guard envelope.status == "OK", envelope.result?.status == "OK",
                  envelope.result?.query_id == acceptance.queryID,
                  let acceptedCount = envelope.result?.accepted_hit_count,
                  acceptedCount == acceptance.hitCount, acceptance.requestID?.isEmpty == false,
                  contextID == startupContextID else { return false }
            return true
        } catch { return false }
    }

    func manageLibrary(_ operation: BridgeOperation, _ arguments: [String: Any]) async throws -> ManagedLibraryReply {
        let settings = startupSettings
        guard settings.developmentRuntimeOverride || discoveryWorkspace != nil || !settings.workspaceRoot.isEmpty,
              operation.rawValue.hasPrefix("library_") else {
            throw BridgeError.unsupportedOperation
        }
        ensureBridgeAccessLease()
        let bridge = self.bridge
        let box = BridgeRequestArgumentsBox(arguments)
        let exchange = try await Task.detached {
            try await bridge.performOnIOWorker {
                try bridge.runCorrelated(settings: settings, operation: operation.rawValue, arguments: box.arguments)
            }
        }.value
        guard settings == startupSettings else { throw BridgeError.staleOperation }
        return try decodeManagedLibraryReply(exchange.data, requestID: exchange.requestID)
    }

    func fetchPersonalPreviewImage(libraryID: String, generationID: String,
                                   hit: ManagedLibraryReply.Hit, profile: String = "CARD") async -> PersonalPreviewImageResult {
        guard !Task.isCancelled, !libraryID.isEmpty, !generationID.isEmpty else { return .unavailable }
        let settings = startupSettings
        let contextID = startupContextID
        let selectionID = "personal:\(libraryID):\(generationID):\(hit.occurrence_id):\(hit.window_fingerprint)"
        let scope: [String: Any] = [
            "kind": "RETAINED_WINDOW",
            "selection_id": selectionID,
        ]
        do {
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scope, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard !Task.isCancelled, contextID == startupContextID, settings == startupSettings else { return .unavailable }
            guard manifest.status == "OK" else { return .failed("MANIFEST_\(manifest.status)") }
            guard let manifestResult = manifest.result, manifestResult.status == "OK" else {
                return .failed("MANIFEST_INVALID")
            }
            guard let sample = manifestResult.samples.first(where: { $0.profile == profile }) else {
                return .unavailable
            }
            guard sample.mediaState == .ready, let derivativeID = sample.derivativeID else {
                return .unavailable
            }
            let imageResponse = try await mediaExchange("media_image", arguments: [
                "scope": scope, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard !Task.isCancelled, contextID == startupContextID, settings == startupSettings else { return .unavailable }
            guard imageResponse.status == "OK" else { return .failed("IMAGE_\(imageResponse.status)") }
            guard let imageResult = imageResponse.result, imageResult.status == "OK",
                  imageResult.scope == .retainedWindow(selectionID),
                  imageResult.manifest_commitment_sha256 == manifestResult.manifest_commitment_sha256,
                  imageResult.sample.sampleID == sample.sampleID,
                  imageResult.sample.derivativeID == sample.derivativeID,
                  imageResult.sample.mediaState == .ready else {
                return .failed("IMAGE_IDENTITY_MISMATCH")
            }
            guard let data = Data(base64Encoded: imageResult.image_bytes_base64),
                  data.count <= 40_960,
                  let image = NSImage(data: data) else {
                return .failed("IMAGE_DECODE_FAILED")
            }
            let cost = PersonalPreviewCache.decodedCost(image)
            guard cost > 0, cost <= PersonalPreviewCache.maximumIncomingBytes else {
                return .failed("IMAGE_DECODE_LIMIT")
            }
            return .available(image)
        } catch let error as BridgeError {
            switch error {
            case .operationFailure(let code), .transportFailure(let code): return .failed(code)
            case .transportUncertain(let detail): return .failed("TRANSPORT_UNCERTAIN: \(detail)")
            default: return .failed("PREVIEW_REQUEST_FAILED")
            }
        } catch {
            return .failed("PREVIEW_REQUEST_FAILED")
        }
    }

    func createPersonalCollection(title: String) async throws -> BridgeCollection {
        let trimmed = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            let error = BridgeError.invalidArguments
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        let settings = startupSettings
        let contextID = startupContextID
        do {
            let data = try await Task.detached { [bridge] in
                try await bridge.performOnIOWorker {
                    try bridge.run(settings: settings, operation: "collection_create", arguments: ["title": trimmed])
                }
            }.value
            guard contextID == startupContextID, settings == startupSettings else {
                throw BridgeError.staleOperation
            }
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            guard envelope.status == "OK", let item = envelope.result?.collection,
                  !item.collection_id.isEmpty,
                  !item.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                if ["ERROR", "UNAVAILABLE"].contains(envelope.status) {
                    throw BridgeError.operationFailure(envelope.error_code ?? envelope.result?.error_code ?? envelope.status)
                }
                throw BridgeError.invalidPayload
            }
            personalCollectionError = nil
            if !collections.contains(where: { $0.collection_id == item.collection_id }) {
                collections.append(item)
            }
            selectedCollection = item
            return item
        } catch {
            if contextID == startupContextID, settings == startupSettings {
                personalCollectionError = personalLibraryErrorMessage(error)
            }
            throw error
        }
    }

    func savePersonalHitToCollection(collectionID: String, libraryID: String,
                                     generationID: String, hit: ManagedLibraryReply.Hit,
                                     query: String = "", rank: Int = 1,
                                     evidenceClass: String = "MATCHED") async throws -> BridgeCollection {
        let trimmedQuery = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !collectionID.isEmpty, !libraryID.isEmpty, !generationID.isEmpty,
              !trimmedQuery.isEmpty, rank > 0, AssertionEvidenceClass.isValid(evidenceClass) else {
            let error = BridgeError.invalidArguments
            personalCollectionError = personalLibraryErrorMessage(error)
            throw error
        }
        let settings = startupSettings
        let contextID = startupContextID
        let hitPayload: [String: Any] = [
            "library_id": libraryID,
            "generation": generationID,
            "occurrence_id": hit.occurrence_id,
            "window_fingerprint": hit.window_fingerprint,
            "score": hit.score,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
            "query": trimmedQuery,
            "rank": rank,
            "evidence_class": evidenceClass,
        ]
        let box = BridgeRequestArgumentsBox([
            "collection_id": collectionID,
            "hit": hitPayload,
        ])
        do {
            let data = try await Task.detached { [bridge] in
                try await bridge.performOnIOWorker {
                    try bridge.run(settings: settings, operation: BridgeOperation.collection_add_window.rawValue,
                                   arguments: box.arguments)
                }
            }.value
            guard contextID == startupContextID, settings == startupSettings else {
                throw BridgeError.staleOperation
            }
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            guard envelope.status == "OK" else {
                throw BridgeError.operationFailure(envelope.error_code ?? envelope.result?.error_code ?? envelope.status)
            }
            personalCollectionError = nil
            if let refreshedReferences = try? await fetchWindowReferences(collectionID: collectionID, settings: settings) {
                guard contextID == startupContextID, settings == startupSettings else {
                    throw BridgeError.staleOperation
                }
                savedWindowReferences = refreshedReferences
            } else if let addedReference = envelope.result?.reference,
                      addedReference.collection_id == collectionID,
                      !savedWindowReferences.contains(where: { $0.selection_id == addedReference.selection_id }) {
                savedWindowReferences.append(addedReference)
            }
            if let item = envelope.result?.collection {
                if selectedCollection == nil || selectedCollection?.collection_id == item.collection_id {
                    selectedCollection = item
                }
                return item
            }
            if let existing = collections.first(where: { $0.collection_id == collectionID }) {
                return existing
            }
            return BridgeCollection(collection_id: collectionID, title: collectionID,
                                    created_at: "", updated_at: "")
        } catch {
            if contextID == startupContextID, settings == startupSettings {
                personalCollectionError = personalLibraryErrorMessage(error)
            }
            throw error
        }
    }

    private func mediaExchange<Result: Decodable>(_ operation: String, arguments: [String: Any],
                               settings: BridgeStartupSettings, as resultType: Result.Type) async throws
        -> (status: String, requestID: String, result: Result?) {
        ensureBridgeAccessLease()
        let bridge = self.bridge
        let argumentBox = BridgeRequestArgumentsBox(arguments)
        let exchange = try await Task.detached {
            try await bridge.performOnIOWorker {
                try bridge.runCorrelated(settings: settings, operation: operation, arguments: argumentBox.arguments)
            }
        }.value
        let envelope = try JSONDecoder().decode(RawMediaEnvelope.self, from: exchange.data)
        guard envelope.protocol_version == 1, envelope.request_id == exchange.requestID,
              let requestID = envelope.request_id, !requestID.isEmpty else {
            throw BridgeError.invalidPayload
        }
        let result: Result?
        if let wireResult = envelope.result {
            let resultData = try JSONEncoder().encode(wireResult)
            result = try JSONDecoder().decode(Result.self, from: resultData)
        } else { result = nil }
        return (envelope.status, requestID, result)
    }

    private func requestVisibleMedia(for hits: [PersonalLocalSearchHit],
                                     acceptance: PersonalLocalSearchAcceptance,
                                     settings: BridgeStartupSettings, contextID: UUID) async {
        guard mediaPresentationStartupConfiguration != nil,
              livePersonalLocalMediaAcceptance == acceptance else { return }
        mediaRequestGeneration &+= 1
        let generation = mediaRequestGeneration
        let visibleHits = Array(hits.prefix(8))
        personalLocalMediaStatus = "Loading cached visuals for visible ranked results…"
        for hit in visibleHits {
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, personalLocalAcceptance == acceptance,
                  personalLocalHits.contains(where: { $0.id == hit.id }) else { return }
            await loadMedia(for: hit, acceptance: acceptance, settings: settings,
                            contextID: contextID, generation: generation, profile: "CARD")
        }
        if generation == mediaRequestGeneration {
            personalLocalMediaStatus = personalLocalCardImageIdentities.isEmpty
                ? "Ranked source-window results are preserved; cached visual media is unavailable."
                : "Cached visuals are bound to each accepted source window."
        }
    }

    private func requestSelectedMedia(for hit: PersonalLocalSearchHit,
                                      acceptance: PersonalLocalSearchAcceptance, sampleID: String? = nil,
                                      generation: UInt64, settings: BridgeStartupSettings, contextID: UUID,
                                      requestedIndex: Int? = nil) async {
        guard mediaPresentationStartupConfiguration != nil,
              livePersonalLocalMediaAcceptance == acceptance,
              generation == mediaRequestGeneration else { return }
        await loadMedia(for: hit, acceptance: acceptance, settings: settings,
                        contextID: contextID, generation: generation,
                        profile: "SELECTED", sampleID: sampleID, requestedIndex: requestedIndex)
    }

    private func loadMedia(for hit: PersonalLocalSearchHit, acceptance: PersonalLocalSearchAcceptance,
                           settings: BridgeStartupSettings, contextID: UUID, generation: UInt64,
                           profile: String, sampleID: String? = nil, requestedIndex: Int? = nil) async {
        do {
            let scope = try mediaScope(for: hit, acceptance: acceptance)
            let scopeData = try JSONEncoder().encode(scope)
            let scopeObject = try JSONSerialization.jsonObject(with: scopeData)
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scopeObject, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, personalLocalAcceptance == acceptance,
                  livePersonalLocalMediaAcceptance == acceptance,
                  (profile == "CARD" || selectedPersonalLocalHit?.id == hit.id) else { return }
            guard manifest.status == "OK", manifest.result?.status == "OK",
                  manifest.result?.scope == scope, manifest.result?.limit == 8,
                  manifest.result?.offset == 0,
                  let manifestCommitment = manifest.result?.manifest_commitment_sha256,
                  let samples = manifest.result?.samples else {
                if profile == "SELECTED" {
                    personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
                }
                return
            }
            let admittedSamples = samples.filter { $0.profile == "CARD" || $0.profile == "SELECTED" }
            for sample in admittedSamples {
                try sample.validate(for: scope)
            }
            personalLocalMediaSamples[hit.id] = admittedSamples
            guard let sample = admittedSamples.first(where: {
                $0.profile == profile && $0.mediaState == .ready && (sampleID == nil || $0.sampleID == sampleID)
            }),
                  let derivativeID = sample.derivativeID else {
                if profile == "SELECTED", generation == mediaRequestGeneration,
                   selectedPersonalLocalHit?.id == hit.id {
                    personalLocalMediaStatus = "Selected visual sample is unavailable; previous admitted image remains selected."
                }
                return
            }
            let imageResponse = try await mediaExchange("media_image", arguments: [
                "scope": scopeObject, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, personalLocalAcceptance == acceptance,
                  livePersonalLocalMediaAcceptance == acceptance,
                  (profile == "CARD" || selectedPersonalLocalHit?.id == hit.id) else { return }
            guard imageResponse.status == "OK", imageResponse.result?.status == "OK",
                  imageResponse.result?.scope == scope, imageResponse.result?.sample == sample,
                  imageResponse.result?.manifest_commitment_sha256 == manifestCommitment,
                  let encoded = imageResponse.result?.image_bytes_base64,
                  let data = Data(base64Encoded: encoded), let expectedLength = sample.byteLength,
                  Int64(data.count) == expectedLength,
                  imageResponse.result?.image_byte_length == data.count,
                  personalLocalHits.contains(where: { $0.id == hit.id }) else {
                if profile == "SELECTED" {
                    personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
                }
                return
            }
            guard case .window(let key) = scope else { return }
            let identity = MediaImageRequestIdentity(hit: key, sample: sample, generation: generation)
            mediaImageCache.select(identity)
            let decoded = await mediaImageCache.image(for: identity, descriptor: MediaImageDescriptor(sample: sample), data: data)
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, personalLocalAcceptance == acceptance,
                  livePersonalLocalMediaAcceptance == acceptance else { return }
            guard decoded != nil else {
                if profile == "SELECTED" {
                    personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
                }
                return
            }
            if generation == mediaRequestGeneration, contextID == startupContextID,
               settings == startupSettings, personalLocalAcceptance == acceptance,
               livePersonalLocalMediaAcceptance == acceptance {
                if profile == "CARD" {
                    personalLocalCardImageIdentities[hit.id] = identity
                } else {
                    selectedPersonalLocalImageHitID = hit.id
                    selectedPersonalLocalImageIdentity = identity
                    if let requestedIndex { personalLocalMediaSelectionIndex[hit.id] = requestedIndex }
                    else if let selectedSamples = personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
                            let admittedIndex = selectedSamples.firstIndex(of: sample) {
                        personalLocalMediaSelectionIndex[hit.id] = admittedIndex
                    }
                    personalLocalMediaStatus = "Admitted selected visual · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
                }
            }
        } catch {
            guard generation == mediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedPersonalLocalHit?.id == hit.id else { return }
            personalLocalMediaStatus = "Selected visual unavailable; previous admitted image remains selected."
        }
    }

    func playPersonalLocalSource(
        for hit: PersonalLocalSearchHit, using suppliedClient: PersonalLocalDiscoveryClient? = nil
    ) async {
        guard let currentHit = personalLocalHits.first(where: { $0.id == hit.id }), currentHit == hit else {
            previewStatus = "Original playback is unavailable because this result is not binding eligible or source identity/capability is unavailable."
            return
        }
        guard discoverSearchMode == .personalLocal, !isWorking,
              selectedPersonalLocalHit == currentHit,
              currentHit.binding_eligible,
              let occurrence = currentHit.uniqueOccurrenceBinding,
              personalLocalLibrarySearchStartupConfiguration != nil else {
            previewStatus = "Original playback is unavailable because this result is not binding eligible or source identity/capability is unavailable."
            return
        }
        let playbackID = UUID()
        let contextID = startupContextID
        let modeContextID = discoverModeContextID
        let settings = startupSettings
        activePersonalLocalPlaybackID = playbackID
        let owner = PlaybackPresentationOwner.candidate("personal-local:\(currentHit.id)")
        preparePlayback(for: owner)
        isWorking = true
        defer {
            if activePersonalLocalPlaybackID == playbackID {
                activePersonalLocalPlaybackID = nil
                isWorking = false
            }
        }
        do {
            let response = try await (suppliedClient ?? personalLocalDiscoveryClient).playOriginalSource(
                occurrenceID: occurrence.occurrence_id,
                sourceRevisionID: occurrence.source_revision_id
            )
            guard activePersonalLocalPlaybackID == playbackID,
                  startupContextID == contextID, startupSettings == settings,
                  discoverModeContextID == modeContextID,
                  discoverSearchMode == .personalLocal,
                  selectedPersonalLocalHit == currentHit else { return }
            guard let url = PersonalLocalDiscoveryModel.validatedPlaybackURL(
                from: response, for: occurrence.occurrence_id,
                expectedSourceRevisionID: occurrence.source_revision_id
            ) else {
                setPlaybackFailure(response.error_code ?? "Original source playback unavailable.", for: owner)
                return
            }
            let playbackLease = acquirePlaybackLease(for: url)
            bindPlayer(makePlaybackPlayer(url), to: owner, accessLease: playbackLease)
            previewStatus = "Original-source playback is inspection-only; source PTS remains the exact locator."
        } catch {
            guard activePersonalLocalPlaybackID == playbackID,
                  startupContextID == contextID, discoverModeContextID == modeContextID,
                  selectedPersonalLocalHit?.id == hit.id else { return }
            setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
        }
    }

    func handleStartupSettingsChange() {
        bridge.invalidatePresentation()
        leaseHolder.replaceBridgeLease(nil)
        startupContextID = UUID()
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        if activeCollectionOperationID != nil || activeMediaStatusRequestID != nil || activeIndexManagerRequestID != nil
            || activeLibraryCatalogRequestID != nil {
            activeCollectionOperationID = nil
            activeMediaStatusRequestID = nil
            activeIndexManagerRequestID = nil
            activeLibraryCatalogRequestID = nil
            isWorking = false
        }
        collections = []
        selectedCollection = nil
        newCollectionTitle = ""
        renameCollectionTitle = ""
        savedSelections = []
        savedWindowReferences = []
        collectionSeekStatus = [:]
        mediaStatusSummary = "Media metadata status has not been checked."
        mediaOperationEligibility = [:]
        mediaStatusPresenceCounts = [:]
        mediaStatusIndexCounts = [:]
        mediaStatusPreviewCounts = [:]
        indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
        indexSummary = "Index status not checked."
        mediaRequestGeneration &+= 1
        sourceMediaRequestGeneration &+= 1
        sourceMediaScopeKeys.removeAll()
        sourceMediaManifestCommitments.removeAll()
        sourceMediaSampleImageIdentities.removeAll()
        sourceMediaNextOffsets.removeAll()
        sourceMediaPendingSelectionIndex.removeAll()
        sourceMediaVisibleGroupIndices = [:]
        sourceMediaVisibleGroupRevisions = [:]
        hoveredSourceSampleIdentity = nil
        sourceMediaImageIdentities.removeAll()
        sourceMediaLoadingMoreIdentity = nil
        personalLocalCardImageIdentities.removeAll()
        selectedPersonalLocalImageIdentity = nil
        selectedPersonalLocalImageHitID = nil
        sourceMediaSamples.removeAll()
        sourceMediaSelectionIndex.removeAll()
        sourceMediaStatus = "Select a source to request an admitted visual."
        mediaImageCache.select(nil)
        activePersonalLocalSearchID = nil
        personalLocalHits = []
        selectedPersonalLocalHit = nil
        personalLocalAcceptance = nil
        acknowledgedPersonalLocalAcceptance = nil
        livePersonalLocalMediaAcceptance = nil
        personalLocalStatus = personalLocalLibrarySearchStartupConfiguration == nil
            ? "Personal Local capability is unavailable."
            : "Personal Local session is not connected."
        if let configuration = personalLocalLibrarySearchStartupConfiguration {
            personalLocalLibrarySearchCapability = .configured(configuration)
        }
        invalidateDiscoveryRequestState()
        activeLibraryRequestID = nil
        activeLibraryCatalogRequestID = nil
        libraryCatalogItems = []
        libraryCatalogPage = .initial
        libraryCatalogDeclaredCount = nil
        libraryCatalogFilteredCount = nil
        libraryCatalogNextOffset = nil
        libraryCatalogScope = .unobserved
        selectedLibraryCatalogKey = nil
        libraryPresentation.invalidateForContextChange()
        libraryPreviewPresentation.invalidateForStartupContextChange()
        clearPresentationAndSelection()
        status = "Startup configuration changed. Current library presentation cleared."
    }

    private enum PlaybackSeekOutcome {
        case completed
        case failed(itemFailed: Bool)
        case cancelled
    }

    private func cancelActivePlaybackSeek() {
        activePlaybackSeekTask?.cancel()
        activePlaybackSeekTask = nil
    }

    private func performSeekWhenReady(player: AVPlayer, to target: CMTime) async -> PlaybackSeekOutcome {
        cancelActivePlaybackSeek()
        let seekTask = Task { @MainActor in
            await self.seekPlaybackPlayer(player, target)
        }
        activePlaybackSeekTask = seekTask
        let completed = await withTaskCancellationHandler {
            await seekTask.value
        } onCancel: {
            seekTask.cancel()
        }
        if activePlaybackSeekTask == seekTask {
            activePlaybackSeekTask = nil
        }
        if Task.isCancelled || seekTask.isCancelled {
            return .cancelled
        }
        if !completed || player.currentItem?.status == .failed {
            return .failed(itemFailed: player.currentItem?.status == .failed)
        }
        return .completed
    }

    private static func seekFailureDiagnostic(itemFailed: Bool) -> String {
        itemFailed
            ? "Playback authorized · media item failed to load before seek."
            : "Playback authorized · source seek failed."
    }

    private func finalizePlaybackSeek(
        _ outcome: PlaybackSeekOutcome,
        player: AVPlayer,
        isCurrent: Bool,
        completedStatus: String,
        publishStatus: (String) -> Void
    ) {
        guard isCurrent else {
            player.pause()
            if let currentPlayer = self.player, currentPlayer === player { clearPlayer() }
            return
        }
        switch outcome {
        case .completed:
            publishStatus(completedStatus)
        case .cancelled:
            player.pause()
            if let currentPlayer = self.player, currentPlayer === player { clearPlayer() }
        case .failed(let itemFailed):
            player.pause()
            if let currentPlayer = self.player, currentPlayer === player { clearPlayer() }
            publishStatus(Self.seekFailureDiagnostic(itemFailed: itemFailed))
        }
    }

    func clearPlayer() {
        cancelActivePlaybackSeek()
        player?.pause()
        player = nil
        playerPresentationOwner = nil
        leaseHolder.replacePlaybackLease(nil)
    }

    private func bindPlayer(
        _ player: AVPlayer,
        to owner: PlaybackPresentationOwner,
        accessLease: SecurityScopedAccessLease? = nil
    ) {
        cancelActivePlaybackSeek()
        self.player?.pause()
        self.player = player
        playerPresentationOwner = owner
        leaseHolder.replacePlaybackLease(accessLease)
    }

    private func preparePlayback(for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
    }

    private func setPlaybackFailure(_ message: String, for owner: PlaybackPresentationOwner) {
        clearPlayer()
        playerPresentationOwner = owner
        previewStatus = message
    }

    func navigate(to destination: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        if section != destination {
            clearPlayer()
            section = destination
        }
    }

    private func acknowledgeActualPilotSnapshot(_ snapshot: BridgeMediaAcceptSnapshot,
                                                settings: BridgeStartupSettings,
                                                contextID: UUID) async -> Bool {
        guard contextID == startupContextID, settings == startupSettings else { return false }
        do {
            let envelope = try await mediaExchange("media_accept_snapshot", arguments: [
                "query_id": snapshot.query_id,
                "query_sha256": snapshot.query_sha256,
                "snapshot_sha256": snapshot.snapshot_sha256,
                "compatibility_sha256": snapshot.compatibility_sha256,
            ], settings: settings, as: MediaAckPayload.self)
            guard envelope.status == "OK",
                  envelope.result?.status == "OK",
                  envelope.result?.query_id == snapshot.query_id,
                  let acceptedCount = envelope.result?.accepted_hit_count,
                  acceptedCount >= 0,
                  contextID == startupContextID,
                  settings == startupSettings else { return false }
            return true
        } catch {
            return false
        }
    }

    func videoHitPreviewKey(for hit: BridgeVideoHit) -> String? {
        guard hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id, !occurrenceID.isEmpty,
              let sourceRevisionID = hit.source_revision_id, !sourceRevisionID.isEmpty else {
            return nil
        }
        return "\(occurrenceID)|\(sourceRevisionID)"
    }

    func videoHitPreviewImage(for hit: BridgeVideoHit) -> NSImage? {
        guard let key = videoHitPreviewKey(for: hit) else { return nil }
        return videoHitPreviews[key]
    }

    func videoHitPreviewStatus(for hit: BridgeVideoHit) -> String {
        guard let key = videoHitPreviewKey(for: hit) else {
            return "VIDEO_WINDOW preview unavailable"
        }
        return videoHitPreviewStatuses[key] ?? "VIDEO_WINDOW preview unavailable"
    }

    @discardableResult
    func applyVideoHitPreviewResponse(
        data: Data,
        for hit: BridgeVideoHit,
        requestedKind: String
    ) -> Bool {
        guard let key = videoHitPreviewKey(for: hit) else { return false }
        do {
            let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
            let result = envelope.result
            let metadata = LibraryPreviewMetadata.accepted(
                envelopeStatus: envelope.status,
                resultStatus: result?.status,
                availability: result?.availability,
                requestedKind: requestedKind,
                responseKind: result?.preview_kind,
                streamIndex: result?.stream_index,
                layout: result?.layout,
                frameCount: result?.frame_count,
                offsets: result?.requested_sample_offsets_seconds,
                timingBasis: result?.timing_basis
            )
            let revisionMatches = result?.source_revision_id == nil || result?.source_revision_id == hit.source_revision_id
            if let metadata,
               metadata.streamIndex == hit.stream_index,
               revisionMatches,
               let decodedImage = CachedPreviewByteAdmission.decodedImage(result?.preview_bytes_base64) {
                videoHitPreviews[key] = decodedImage
                videoHitPreviewStatuses[key] = "Cached \(requestedKind == "FILMSTRIP" ? "filmstrip" : "contact sheet") · six requested offsets · not native PTS."
                return true
            }
        } catch {}
        videoHitPreviews[key] = nil
        videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
        return false
    }

    func loadVideoHitPreview(for hit: BridgeVideoHit, kind: String = "CONTACT_SHEET", userInitiated: Bool = true) {
        guard let key = videoHitPreviewKey(for: hit),
              let occurrenceID = hit.occurrence_id,
              !manifestPath.isEmpty, !indexRoot.isEmpty else {
            if let key = videoHitPreviewKey(for: hit) {
                videoHitPreviews[key] = nil
                videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
            }
            return
        }
        if userInitiated && isWorking { return }
        let generation = videoHitPreviewGeneration
        let settings = startupSettings
        let contextID = startupContextID
        if userInitiated { isWorking = true }
        videoHitPreviewStatuses[key] = "Loading cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet")…"
        Task {
            defer { if userInitiated { isWorking = false } }
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID,
                            "preview_kind": kind,
                        ])
                    }
                }.value
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                _ = applyVideoHitPreviewResponse(data: data, for: hit, requestedKind: kind)
            } catch {
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                videoHitPreviews[key] = nil
                videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
            }
        }
    }

    private func loadVisibleVideoHitPreviews(
        for hits: [BridgeVideoHit],
        generation: UInt64,
        settings: BridgeStartupSettings,
        contextID: UUID
    ) async {
        guard !settings.manifestPath.isEmpty, !settings.indexRoot.isEmpty else { return }
        var seenKeys = Set<String>()
        for hit in hits {
            guard generation == videoHitPreviewGeneration,
                  contextID == startupContextID,
                  settings == startupSettings else { return }
            guard let key = videoHitPreviewKey(for: hit),
                  let occurrenceID = hit.occurrence_id,
                  seenKeys.insert(key).inserted else { continue }
            do {
                let data = try await Task.detached(priority: .utility) { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID,
                            "preview_kind": "CONTACT_SHEET",
                        ])
                    }
                }.value
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                _ = applyVideoHitPreviewResponse(data: data, for: hit, requestedKind: "CONTACT_SHEET")
            } catch {
                guard generation == videoHitPreviewGeneration,
                      contextID == startupContextID,
                      settings == startupSettings else { return }
                videoHitPreviews[key] = nil
                videoHitPreviewStatuses[key] = "VIDEO_WINDOW preview unavailable"
            }
        }
    }

    func selectVideoHit(_ hit: BridgeVideoHit) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectedVideoHit = hit
        clearPlayer()
        previewStatus = "Preview not requested."
        if videoHitPreviewImage(for: hit) == nil && hit.canRequestOriginalPlayback {
            loadVideoHitPreview(for: hit, kind: "CONTACT_SHEET", userInitiated: false)
        }
    }

    func playVideoHitOriginalSource(_ hit: BridgeVideoHit) {
        guard selectedVideoHit == hit,
              hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id,
              let sourceRevisionID = hit.source_revision_id,
              !isWorking else {
            previewStatus = "Original playback is unavailable because this result is not binding eligible or source identity is unavailable."
            return
        }
        guard let presentationTime = sourcePTSAsCMTime(
            pts: hit.start_pts,
            timebaseNumerator: hit.timebase_num,
            timebaseDenominator: hit.timebase_den
        ) else {
            previewStatus = "Original source timing could not be converted to a valid playback clock."
            return
        }
        let owner = PlaybackPresentationOwner.candidate("video-hit:\(hit.id)")
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        previewStatus = "Checking original source playback authorization…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            defer { isWorking = false }
            do {
                let exchange = try await Task.detached(priority: .userInitiated) { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.sourceIdentityPlayback(
                            occurrenceID: occurrenceID,
                            sourceRevisionID: sourceRevisionID,
                            settings: settings
                        )
                    }
                }.value
                let playback = try decodePersonalLocalPlaybackResponse(
                    from: exchange.data,
                    expectedRequestID: exchange.requestID,
                    occurrenceID: occurrenceID,
                    sourceRevisionID: sourceRevisionID
                )
                guard startupContextID == requestContextID,
                      startupSettings == settings,
                      selectedVideoHit == hit,
                      let locator = playback.source_locator else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: assetURL)
                let target: CMTime
                if let loadPlaybackTrackSegments {
                    let segments = try await loadPlaybackTrackSegments(assetURL)
                    guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                        presentationTime, segments: segments
                    ) else {
                        throw BridgeError.invalidPayload
                    }
                    target = mapped
                } else {
                    let asset = AVURLAsset(url: assetURL)
                    guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                        throw BridgeError.invalidPayload
                    }
                    let segments = try await track.load(.segments)
                    guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                        presentationTime, trackSegments: segments
                    ) else {
                        throw BridgeError.invalidPayload
                    }
                    target = mapped
                }
                guard startupContextID == requestContextID,
                      startupSettings == settings,
                      selectedVideoHit == hit else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }
                let player = makePlaybackPlayer(assetURL)
                bindPlayer(player, to: owner, accessLease: playbackLease)
                previewStatus = SourceTimingFormatting.seekInProgress(
                    pts: hit.start_pts,
                    timebaseNumerator: hit.timebase_num,
                    timebaseDenominator: hit.timebase_den
                )
                let outcome = await performSeekWhenReady(player: player, to: target)
                let isCurrent = startupContextID == requestContextID
                    && startupSettings == settings
                    && selectedVideoHit == hit
                    && playerPresentationOwner == owner
                    && self.player === player
                finalizePlaybackSeek(
                    outcome,
                    player: player,
                    isCurrent: isCurrent,
                    completedStatus: SourceTimingFormatting.seekCompleted(
                        pts: hit.start_pts,
                        timebaseNumerator: hit.timebase_num,
                        timebaseDenominator: hit.timebase_den
                    ),
                    publishStatus: { self.previewStatus = $0 }
                )
            } catch {
                guard startupContextID == requestContextID,
                      selectedVideoHit == hit else { return }
                setPlaybackFailure("Original source playback unavailable: \(error.localizedDescription)", for: owner)
            }
        }
    }

    func ownsPlayer(for owner: PlaybackPresentationOwner) -> Bool {
        owner.owns(playerPresentationOwner)
    }

    func applySearchResponse(
        _ response: BridgeEnvelope,
        forMode mode: RetrievalMode,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) {
        guard retrievalMode == mode, startupSettings == settings else { return }
        let completedEmptyOutcome = response.status == "NO_MATCH"
            && (response.result?.status == "NO_MATCH" || response.result?.status == "ABSTAIN")
        if response.status != "OK" && !completedEmptyOutcome {
            applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                forMode: mode
            )
            return
        }
        applySuccessfulSearchResponse(
            response,
            forMode: mode,
            settings: settings,
            acknowledgedActualPilotSnapshot: acknowledgedActualPilotSnapshot
        )
    }

    private func applySuccessfulSearchResponse(
        _ response: BridgeEnvelope,
        forMode mode: RetrievalMode,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) {
        selectedCandidate = nil
        selectedVideoHit = nil
        self.acknowledgedActualPilotSnapshot = nil
        self.acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        hybridTerminology = mode == .hybrid ? response.result?.terminology : nil
        hybridLexicalState = mode == .hybrid ? response.result?.lexical_state : nil
        activeRepresentationKind = response.result?.representation_kind ?? (mode == .video ? "VIDEO_WINDOW" : "POINT")
        activeRepresentationIsExplicit = response.result?.representation_kind != nil
        if mode == .video {
            candidates = []
            let rawHits = response.result?.hits ?? []
            videoHits = rawHits.map {
                $0.withProvenanceDefaults(
                    generationID: response.result?.generation_id,
                    revisionID: response.result?.revision_id,
                    videoSpaceID: response.result?.video_space_id
                )
            }
            if let snapshot = acknowledgedActualPilotSnapshot, response.status == "OK" {
                self.acknowledgedActualPilotSnapshot = snapshot
                self.acknowledgedActualPilotContextID = startupContextID
            }
            let sessionLabel = settings.personalLocalRetrievalConfiguration != nil
                ? "personal local retrieval session"
                : (settings.actualPilotRetrievalConfiguration != nil
                ? "actual-pilot retrieval session"
                : (settings.localV2Selected ? "local V2 session" : "local synthetic runtime")
                )
            status = "\(videoHits.count) VIDEO_WINDOW hits · \(sessionLabel)"
            let generation = videoHitPreviewGeneration
            let hitsForPreview = videoHits
            let contextID = startupContextID
            if !hitsForPreview.isEmpty {
                Task {
                    await loadVisibleVideoHitPreviews(
                        for: hitsForPreview,
                        generation: generation,
                        settings: settings,
                        contextID: contextID
                    )
                }
            }
        } else {
            videoHits = []
            candidates = response.result?.candidates ?? []
            status = "\(candidates.count) results · \(mode.rawValue.lowercased()) · local synthetic runtime"
        }
    }

    @discardableResult
    func applySearchResponse(
        _ response: BridgeEnvelope,
        submission: DiscoverySubmission,
        settings: BridgeStartupSettings,
        acknowledgedActualPilotSnapshot: BridgeMediaAcceptSnapshot? = nil
    ) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              startupSettings == settings else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        let completedEmptyOutcome = response.status == "NO_MATCH"
            && (response.result?.status == "NO_MATCH" || response.result?.status == "ABSTAIN")
        guard response.status == "OK" || completedEmptyOutcome else {
            return applySearchFailure(
                message: response.result?.error_code ?? response.error_code ?? response.status,
                submission: submission
            )
        }
        guard discoveryQueryPresentation.accept(
            token: submission.id,
            mode: retrievalMode,
            contextID: startupContextID
        ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }

        applySuccessfulSearchResponse(
            response,
            forMode: submission.mode,
            settings: settings,
            acknowledgedActualPilotSnapshot: acknowledgedActualPilotSnapshot
        )
        resultOrigin = .submittedQuery(submission)
        completeDiscoveryOperation(submission.id)
        return true
    }

    func applySearchFailure(message: String, forMode mode: RetrievalMode) {
        guard retrievalMode == mode else { return }
        clearPresentationAndSelection()
        status = message
    }

    @discardableResult
    func applySearchFailure(message: String, submission: DiscoverySubmission) -> Bool {
        guard activeSearchSubmissionID == submission.id,
              retrievalMode == submission.mode,
              startupContextID == submission.contextID,
              discoveryQueryPresentation.fail(
                token: submission.id,
                mode: retrievalMode,
                contextID: startupContextID
              ) else {
            completeDiscoveryOperation(submission.id)
            return false
        }
        clearPresentationAndSelection()
        status = message
        completeDiscoveryOperation(submission.id)
        return true
    }

    func beginSimilarityOperation() -> UUID? {
        guard !isWorking, selectedCandidate?.candidate_ref != nil else { return nil }
        let requestID = UUID()
        activeDiscoveryOperationID = requestID
        activeSimilarityRequestID = requestID
        isWorking = true
        return requestID
    }

    @discardableResult
    func applySimilarityResponse(
        _ response: BridgeEnvelope,
        mode: String,
        requestID: UUID,
        contextID: UUID,
        settings: BridgeStartupSettings,
        retrievalMode: RetrievalMode
    ) -> Bool {
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = response.status == "OK" ? response.result?.candidates ?? [] : []
        activeRepresentationIsExplicit = !candidates.isEmpty && candidates.allSatisfy { $0.candidate_type == "POINT" }
        activeRepresentationKind = activeRepresentationIsExplicit ? "POINT" : "UNKNOWN"
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        acknowledgedActualPilotSnapshot = nil
        acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        hybridTerminology = nil
        hybridLexicalState = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = response.status == "OK"
            ? "\(candidates.count) similar results · \(mode.lowercased())"
            : response.result?.error_code ?? response.error_code ?? response.status
        resultOrigin = response.status == "OK" ? .similarity(mode: mode) : nil
        completeDiscoveryOperation(requestID)
        return true
    }

    @discardableResult
    func applySimilarityFailure(
        message: String,
        requestID: UUID,
        contextID: UUID,
        settings: BridgeStartupSettings,
        retrievalMode: RetrievalMode
    ) -> Bool {
        guard activeSimilarityRequestID == requestID,
              startupContextID == contextID,
              startupSettings == settings,
              self.retrievalMode == retrievalMode else {
            completeDiscoveryOperation(requestID)
            return false
        }

        discoveryQueryPresentation.invalidate()
        candidates = []
        videoHits = []
        selectedCandidate = nil
        selectedVideoHit = nil
        acknowledgedActualPilotSnapshot = nil
        acknowledgedActualPilotContextID = nil
        videoHitPreviewGeneration &+= 1
        videoHitPreviews = [:]
        videoHitPreviewStatuses = [:]
        activeRepresentationKind = "UNKNOWN"
        activeRepresentationIsExplicit = false
        resultOrigin = nil
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        status = message
        completeDiscoveryOperation(requestID)
        return true
    }

    var resultOriginLabel: String? {
        guard !candidates.isEmpty || !videoHits.isEmpty else { return nil }
        return switch resultOrigin {
        case .submittedQuery(let submission): "Submitted query: \(submission.query)"
        case .similarity(let mode): "Result origin: similar \(mode)"
        case nil: "Result origin: Not observed"
        }
    }

    func beginSearchSubmission() -> DiscoverySubmission? {
        guard !isWorking else { return nil }
        guard let submission = discoveryQueryPresentation.begin(
            query: query,
            mode: retrievalMode,
            contextID: startupContextID
        ) else { return nil }
        activeDiscoveryOperationID = submission.id
        activeSearchSubmissionID = submission.id
        activeSimilarityRequestID = nil
        isWorking = true
        status = "Searching the local index…"
        return submission
    }

    func search() {
        guard !query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty, !isWorking else { return }
        ensureBridgeAccessLease()
        let settings = startupSettings
        guard let submission = beginSearchSubmission() else { return }
        clearPlayer()
        previewStatus = "Preview not requested."
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        selectedCandidate = nil
        selectedVideoHit = nil
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        switch submission.mode {
                        case .dense:
                            return try bridge.run(settings: settings, operation: "search", arguments: ["query": submission.query, "top_k": 20])
                        case .hybrid:
                            return try bridge.run(settings: settings, operation: "search_hybrid", arguments: [
                                "query": submission.query, "top_k": 20, "per_query_top_k": 10,
                            ])
                        case .video:
                            if settings.actualPilotRetrievalConfiguration != nil
                                || settings.personalLocalRetrievalConfiguration != nil {
                                return try bridge.run(settings: settings, operation: "search_actual_pilot_video", arguments: ["query": submission.query, "top_k": 20])
                            }
                            if settings.localV2Selected {
                                return try bridge.run(settings: settings, operation: "search_video_v2", arguments: ["query": submission.query, "top_k": 20])
                            }
                            return try bridge.run(settings: settings, operation: "search_video", arguments: ["query": submission.query, "top_k": 20])
                        }
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                var acknowledgedSnapshot: BridgeMediaAcceptSnapshot? = nil
                if submission.mode == .video,
                   settings.actualPilotRetrievalConfiguration != nil,
                   response.status == "OK",
                   let snapshot = response.result?.resolvedMediaAcceptSnapshot {
                    if await acknowledgeActualPilotSnapshot(
                        snapshot,
                        settings: settings,
                        contextID: submission.contextID
                    ) {
                        acknowledgedSnapshot = snapshot
                    }
                }
                _ = applySearchResponse(
                    response,
                    submission: submission,
                    settings: settings,
                    acknowledgedActualPilotSnapshot: acknowledgedSnapshot
                )
            } catch {
                _ = applySearchFailure(message: error.localizedDescription, submission: submission)
            }
        }
    }

    func select(_ candidate: BridgeCandidate) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard let ref = candidate.candidate_ref, !ref.isEmpty else {
            clearPlayer()
            if candidate.hasVerifiedSourceIdentity {
                previewStatus = "Preview not requested."
                cachedPreviewStatus = "Cached contact sheet not requested."
            } else {
                previewStatus = "Unavailable without session candidate reference."
                cachedPreviewStatus = "Cached contact sheet unavailable for hybrid point results."
            }
            cachedPreviewImage = nil
            selectedCandidate = candidate
            return
        }
        guard !manifestPath.isEmpty, !indexRoot.isEmpty else { return }
        ensureBridgeAccessLease()
        isWorking = true
        cachedPreviewImage = nil
        cachedPreviewStatus = "Cached contact sheet not requested."
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "candidate_detail", arguments: ["candidate_ref": ref])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                clearPlayer()
                previewStatus = "Preview not requested."
                selectedCandidate = response.result?.candidate?.mergingHybridMetadata(from: candidate)
                if selectedCandidate == nil { status = response.result?.error_code ?? "Candidate detail unavailable." }
            } catch { status = error.localizedDescription }
            isWorking = false
        }
    }

    func playPreview() {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        let hasVerifiedIdentity = candidate.hasVerifiedSourceIdentity
        guard ref != nil || hasVerifiedIdentity else { return }
        let owner = PlaybackPresentationOwner.candidate(candidate.playbackOwnerID)
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        cachedPreviewImage = nil
        previewStatus = "Checking the local source…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            defer { isWorking = false }
            do {
                let locator: String
                if let ref {
                    let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                        return try await bridge.performOnIOWorker {
                            try bridge.run(settings: settings, operation: "source_playback", arguments: ["candidate_ref": ref])
                        }
                    }.value
                    let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                    guard startupContextID == requestContextID,
                          selectedCandidate?.id == candidate.id,
                          selectedCandidate?.candidate_ref == ref else {
                        return
                    }
                    guard let resolvedLocator = response.result?.source_locator,
                          response.result?.availability == "AVAILABLE",
                          response.result?.source_verification_state == "VERIFIED_AT_ADMISSION",
                          response.result?.playback_identity_continuity == "NOT_ESTABLISHED" else {
                        setPlaybackFailure(response.result?.error_code ?? "Original source playback unavailable.", for: owner)
                        return
                    }
                    locator = resolvedLocator
                } else if let occurrenceID = candidate.occurrence_id,
                          let sourceRevisionID = candidate.source_revision_id,
                          hasVerifiedIdentity {
                    let exchange = try await Task.detached(priority: .userInitiated) { [bridge] in
                        return try await bridge.performOnIOWorker {
                            try bridge.sourceIdentityPlayback(
                                occurrenceID: occurrenceID,
                                sourceRevisionID: sourceRevisionID,
                                settings: settings
                            )
                        }
                    }.value
                    let playback = try decodePersonalLocalPlaybackResponse(
                        from: exchange.data,
                        expectedRequestID: exchange.requestID,
                        occurrenceID: occurrenceID,
                        sourceRevisionID: sourceRevisionID
                    )
                    guard startupContextID == requestContextID,
                          selectedCandidate?.id == candidate.id,
                          let resolvedLocator = playback.source_locator else {
                        setPlaybackFailure("Original source playback unavailable.", for: owner)
                        return
                    }
                    locator = resolvedLocator
                } else {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                    return
                }

                let url = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: url)
                if candidate.hasVerifiedNativeSeekTiming,
                   let pts = candidate.source_sample_pts,
                   let num = candidate.source_timebase_num,
                   let den = candidate.source_timebase_den,
                   let presentationTime = sourcePTSAsCMTime(pts: pts, timebaseNumerator: num, timebaseDenominator: den) {
                    let target: CMTime
                    if let loadPlaybackTrackSegments {
                        let segments = try await loadPlaybackTrackSegments(url)
                        guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                            presentationTime, segments: segments
                        ) else {
                            setPlaybackFailure("Original source timing unavailable for verified seek.", for: owner)
                            return
                        }
                        target = mapped
                    } else {
                        let asset = AVURLAsset(url: url)
                        guard try await asset.load(.isPlayable),
                              let track = try await asset.loadTracks(withMediaType: .video).first else {
                            setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
                            return
                        }
                        let segments = try await track.load(.segments)
                        guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                            presentationTime, trackSegments: segments
                        ) else {
                            setPlaybackFailure("Original source timing unavailable for verified seek.", for: owner)
                            return
                        }
                        target = mapped
                    }
                    guard startupContextID == requestContextID,
                          selectedCandidate?.id == candidate.id else {
                        setPlaybackFailure("Original source playback unavailable.", for: owner)
                        return
                    }
                    let player = makePlaybackPlayer(url)
                    bindPlayer(player, to: owner, accessLease: playbackLease)
                    previewStatus = SourceTimingFormatting.seekInProgress(
                        pts: pts, timebaseNumerator: num, timebaseDenominator: den
                    )
                    let outcome = await performSeekWhenReady(player: player, to: target)
                    let isCurrent = startupContextID == requestContextID
                        && startupSettings == settings
                        && selectedCandidate?.id == candidate.id
                        && playerPresentationOwner == owner
                        && self.player === player
                    finalizePlaybackSeek(
                        outcome,
                        player: player,
                        isCurrent: isCurrent,
                        completedStatus: SourceTimingFormatting.seekCompleted(
                            pts: pts, timebaseNumerator: num, timebaseDenominator: den
                        ),
                        publishStatus: { self.previewStatus = $0 }
                    )
                } else {
                    let asset = AVURLAsset(url: url)
                    guard try await asset.load(.isPlayable) else {
                        setPlaybackFailure("Source is verified at admission, but AVKit cannot play this format.", for: owner)
                        return
                    }
                    guard startupContextID == requestContextID,
                          selectedCandidate?.id == candidate.id else {
                        return
                    }
                    bindPlayer(makePlaybackPlayer(url), to: owner, accessLease: playbackLease)
                    previewStatus = "Original source playback requested. Verified at admission only; player byte identity is not established. Playback time is inspection-only, with no PTS mapping."
                }
            } catch {
                if startupContextID == requestContextID, selectedCandidate?.id == candidate.id {
                    setPlaybackFailure("Original source playback unavailable.", for: owner)
                }
            }
        }
    }

    func loadCachedPreview(kind: String) {
        guard let candidate = selectedCandidate, !isWorking else { return }
        let ref = candidate.candidate_ref.flatMap { $0.isEmpty ? nil : $0 }
        let occurrenceID = candidate.occurrence_id
        guard ref != nil || (candidate.hasVerifiedSourceIdentity && occurrenceID != nil && !manifestPath.isEmpty && !indexRoot.isEmpty) else {
            return
        }
        isWorking = true
        cachedPreviewStatus = "Loading the cached \(kind.lowercased().replacingOccurrences(of: "_", with: " "))…"
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        if let ref {
                            return try bridge.run(settings: settings, operation: "cached_preview", arguments: [
                                "candidate_ref": ref, "preview_kind": kind,
                            ])
                        }
                        return try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID ?? "", "preview_kind": kind,
                        ])
                    }
                }.value
                guard startupContextID == requestContextID,
                      selectedCandidate?.id == candidate.id else {
                    isWorking = false
                    return
                }
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let image = CachedPreviewByteAdmission.decodedImage(response.result?.preview_bytes_base64),
                   response.result?.availability == "AVAILABLE",
                   response.result?.preview_kind == kind,
                   response.result?.timing_basis == "REQUESTED_OFFSETS_NOT_NATIVE_PTS" {
                    cachedPreviewImage = image
                    let offsets = response.result?.requested_sample_offsets_seconds ?? []
                    cachedPreviewStatus = "Cached \(kind.lowercased().replacingOccurrences(of: "_", with: " ")) · requested offsets: \(offsets.map { String($0) }.joined(separator: ", ")) s · not native PTS."
                } else {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            } catch {
                if startupContextID == requestContextID, selectedCandidate?.id == candidate.id {
                    cachedPreviewImage = nil
                    cachedPreviewStatus = "Cached contact sheet unavailable."
                }
            }
            isWorking = false
        }
    }

    func similar(mode: String) {
        guard let ref = selectedCandidate?.candidate_ref, !ref.isEmpty,
              !manifestPath.isEmpty, !indexRoot.isEmpty,
              let requestID = beginSimilarityOperation() else { return }
        ensureBridgeAccessLease()
        let settings = startupSettings
        let contextID = startupContextID
        let retrievalMode = self.retrievalMode
        Task {
            do {
                let data = try await Task.detached(priority: .userInitiated) { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "similarity", arguments: [
                            "candidate_ref": ref, "mode": mode, "top_k": 20,
                        ])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                _ = applySimilarityResponse(
                    response, mode: mode, requestID: requestID, contextID: contextID,
                    settings: settings, retrievalMode: retrievalMode
                )
            } catch {
                _ = applySimilarityFailure(
                    message: error.localizedDescription, requestID: requestID,
                    contextID: contextID, settings: settings, retrievalMode: retrievalMode
                )
            }
        }
    }

    func loadLibrary(direction: LibraryPageDirection = .first) {
        guard !isWorking else { return }
        guard let offset = libraryPage.requestedOffset(direction) else {
            status = "No additional library page is available."
            return
        }
        let requestID = UUID()
        activeLibraryRequestID = requestID
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer {
                if activeLibraryRequestID == requestID { activeLibraryRequestID = nil }
                isWorking = false
            }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "library", arguments: ["limit": 50, "offset": offset])
                    }
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard activeLibraryRequestID == requestID else { return }
                guard let result = envelope.result, let responseSources = result.sources else {
                    status = envelope.error_code ?? "Library response was incomplete; previous page retained."
                    return
                }
                guard libraryPresentation.applyResponse(
                    requestID: requestID.uuidString,
                    activeRequestID: activeLibraryRequestID?.uuidString ?? "",
                    envelopeStatus: envelope.status,
                    resultStatus: result.status ?? "",
                    requestedOffset: offset,
                    returnedOffset: result.offset,
                    total: result.total,
                    scope: result.scope,
                    items: responseSources
                ) else {
                    status = result.error_code ?? "Library page or scope response rejected; previous page and scope retained."
                    return
                }
                libraryPreviewPresentation.select(nil)
                status = "Page total \(libraryPage.total.map(String.init) ?? "unknown") · \(librarySnapshot.scope.disclosure) · browse does not run semantic search"
            } catch {
                if activeLibraryRequestID == requestID { status = error.localizedDescription }
            }
        }
    }

    func loadLibraryCatalog(filter requestedFilter: LibraryPageFilter? = nil,
                            direction requestedDirection: LibraryPageDirection = .first) {
        if isWorking && activeLibraryCatalogRequestID == nil { return }
        let filter = requestedFilter ?? libraryCatalogFilter
        let direction: LibraryPageDirection = filter == libraryCatalogFilter ? requestedDirection : .first
        guard let offset = libraryCatalogPage.requestedOffset(direction) else {
            status = "No additional filtered catalog page is available."
            return
        }
        let requestID = UUID()
        activeLibraryCatalogRequestID = requestID
        isWorking = true
        if filter != libraryCatalogFilter {
            status = "Catalog filter update pending; the previously accepted page remains visible."
        }
        let contextID = startupContextID
        let settings = startupSettings
        var catalogFilter: [String: Any] = [:]
        let text = filter.text.trimmingCharacters(in: .whitespacesAndNewlines)
        if !text.isEmpty { catalogFilter["text"] = text }
        if let presence = filter.sourceAvailability { catalogFilter["presence"] = presence }
        if let index = filter.indexEvidenceState { catalogFilter["index_state"] = index }
        if let preview = filter.contactSheetAvailability { catalogFilter["preview_state"] = preview }

        Task {
            defer {
                if activeLibraryCatalogRequestID == requestID, startupContextID == contextID {
                    activeLibraryCatalogRequestID = nil
                    isWorking = false
                }
            }
            do {
                let response = try await mediaExchange("media_catalog", arguments: [
                    "filter": catalogFilter, "limit": 50, "offset": offset,
                ], settings: settings, as: LibraryCatalogPayload.self)
#if DEBUG
                await libraryCatalogResponseBarrierForTesting?()
#endif
                guard activeLibraryCatalogRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                guard response.status == "OK", response.result?.status == "OK",
                      let result = response.result, result.offset == offset, result.limit == 50,
                      result.declared_count >= 0, result.filtered_count >= 0,
                      result.filtered_count <= result.declared_count,
                      result.scope.basis == "CURRENT_MANIFEST",
                      result.scope.declared_entry_count == result.declared_count,
                      result.scope.archive_coverage_state == "NOT_OBSERVED",
                      let acceptedPage = libraryCatalogPage.accepting(
                        requestedOffset: offset, returnedOffset: result.offset, total: result.filtered_count,
                        count: result.items.count
                      ),
                      result.next_offset == (offset + result.items.count < result.filtered_count
                                             ? offset + result.items.count : nil) else {
                    status = "Media catalog page or CURRENT_MANIFEST scope was invalid; previous catalog page retained."
                    return
                }
                libraryCatalogItems = result.items.enumerated().map { index, row in
                    row.assignedRowID(offset + index)
                }
                libraryCatalogFilter = filter
                libraryCatalogPage = acceptedPage
                libraryCatalogDeclaredCount = result.declared_count
                libraryCatalogFilteredCount = result.filtered_count
                libraryCatalogNextOffset = result.next_offset
                libraryCatalogScope = .currentManifest(knownEntryCount: result.scope.declared_entry_count)
                selectedLibraryCatalogKey = nil
                selectedSource = nil
                libraryPreviewPresentation.select(nil)
                status = "Media catalog · \(acceptedPage.rangeLabel) filtered · \(result.declared_count) CURRENT_MANIFEST entries · archive coverage NOT_OBSERVED · metadata only"
            } catch {
                guard activeLibraryCatalogRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                status = "Media catalog unavailable; legacy library fallback is disabled: \(error.localizedDescription)"
            }
        }
    }

    func selectLibraryCatalogRow(_ row: LibraryCatalogRow) {
        guard row.isActionable, let key = row.source_key else { return }
        selectedLibraryCatalogKey = key
    }

    func loadCollections() {
        guard !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_list", arguments: ["limit": 100, "offset": 0])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK",
                      let result = envelope.result,
                      result.status == "OK",
                      let responseCollections = result.collections else {
                    status = envelope.error_code ?? envelope.result?.error_code
                        ?? "Collections response was incomplete; current list retained."
                    return
                }
                collections = responseCollections
                let noun = collections.count == 1 ? "collection" : "collections"
                status = "Showing \(collections.count) \(noun) on this bounded page · total coverage not reported"
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = error.localizedDescription
            }
        }
    }

    func loadMediaStatus() {
        guard !isWorking else { return }
        let requestID = UUID()
        let contextID = startupContextID
        let settings = startupSettings
        activeMediaStatusRequestID = requestID
        isWorking = true
        mediaStatusSummary = "Checking metadata-only media status…"
        mediaOperationEligibility = [:]
        mediaStatusPresenceCounts = [:]
        mediaStatusIndexCounts = [:]
        mediaStatusPreviewCounts = [:]
        Task {
            defer {
                if activeMediaStatusRequestID == requestID {
                    activeMediaStatusRequestID = nil
                    isWorking = false
                }
            }
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "media_status", arguments: [:])
                    }
                }.value
#if DEBUG
                await mediaStatusResponseBarrierForTesting?()
#endif
                guard activeMediaStatusRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                let envelope = try JSONDecoder().decode(MediaStatusBridgeEnvelope.self, from: data)
                if envelope.status == "OK", let result = envelope.result, result.status == "OK",
                   let declared = result.declared_count, let scope = result.scope,
                   scope.basis == "CURRENT_MANIFEST", scope.declared_entry_count == declared,
                   scope.archive_coverage_state == "NOT_OBSERVED",
                   let presence = Self.validatedStatusCounts(result.presence_counts, declared: declared,
                                                              allowed: ["PRESENT", "MISSING", "UNKNOWN"]),
                   let index = Self.validatedStatusCounts(result.index_counts, declared: declared,
                                                           allowed: ["INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN"]),
                   let preview = Self.validatedStatusCounts(result.preview_counts, declared: declared,
                                                              allowed: ["READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"]),
                   let eligibility = result.operation_eligibility {
                    mediaStatusSummary = "Media status AVAILABLE · current manifest: \(declared) declared source entries · archive coverage NOT_OBSERVED."
                    mediaOperationEligibility = eligibility
                    mediaStatusPresenceCounts = presence
                    mediaStatusIndexCounts = index
                    mediaStatusPreviewCounts = preview
                } else {
                    let status = envelope.result?.status ?? envelope.status
                    let code = envelope.result?.error_code ?? envelope.error_code ?? "MEDIA_STATUS_INVALID"
                    mediaStatusSummary = "Media status \(status) · \(code)."
                    mediaOperationEligibility = [:]
                    mediaStatusPresenceCounts = [:]
                    mediaStatusIndexCounts = [:]
                    mediaStatusPreviewCounts = [:]
                }
            } catch {
                guard activeMediaStatusRequestID == requestID,
                      startupContextID == contextID, startupSettings == settings else { return }
                mediaStatusSummary = "Media status ERROR · response rejected or unavailable (\(error.localizedDescription))."
                mediaOperationEligibility = [:]
                mediaStatusPresenceCounts = [:]
                mediaStatusIndexCounts = [:]
                mediaStatusPreviewCounts = [:]
            }
        }
    }

    private static func validatedStatusCounts(_ counts: [String: Int]?, declared: Int, allowed: Set<String>) -> [String: Int]? {
        guard let counts, declared >= 0, counts.keys.allSatisfy(allowed.contains),
              counts.values.allSatisfy({ $0 >= 0 }) else { return nil }
        var total = 0
        for count in counts.values {
            let (next, overflow) = total.addingReportingOverflow(count)
            guard !overflow else { return nil }
            total = next
        }
        return total == declared ? counts : nil
    }

    func openCollection(_ collection: BridgeCollection) {
        guard !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let detailData = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_detail", arguments: ["collection_id": collection.collection_id])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let detail = try JSONDecoder().decode(BridgeEnvelope.self, from: detailData)
                guard detail.status == "OK", let result = detail.result,
                      result.status == "OK",
                      let returnedCollection = result.collection,
                      returnedCollection.collection_id == collection.collection_id,
                      let pointSelections = result.selections,
                      pointSelections.allSatisfy({ $0.collection_id == collection.collection_id }) else {
                    throw BridgeError.invalidPayload
                }
                let windowReferences = try await fetchWindowReferences(collectionID: collection.collection_id, settings: settings)
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                selectedCollection = returnedCollection
                renameCollectionTitle = returnedCollection.title
                savedSelections = pointSelections
                savedWindowReferences = windowReferences
                status = "Saved evidence reopened · historical records · bounded reference page; total coverage not reported."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = error.localizedDescription
            }
        }
    }

    private func ownsCollectionOperation(_ operationID: UUID, contextID: UUID,
                                         settings: BridgeStartupSettings) -> Bool {
        activeCollectionOperationID == operationID && startupContextID == contextID && startupSettings == settings
    }

    private func beginCollectionOperation() -> (operationID: UUID, contextID: UUID, settings: BridgeStartupSettings)? {
        guard !isWorking else { return nil }
        let operationID = UUID()
        let contextID = startupContextID
        let settings = startupSettings
        activeCollectionOperationID = operationID
        isWorking = true
        return (operationID, contextID, settings)
    }

    private func finishCollectionOperation(_ operationID: UUID) {
        guard activeCollectionOperationID == operationID else { return }
        activeCollectionOperationID = nil
        isWorking = false
    }

    private func pauseCollectionResponseForTesting() async {
#if DEBUG
        await collectionResponseBarrierForTesting?()
#endif
    }

    private func fetchWindowReferences(collectionID: String,
                                       settings: BridgeStartupSettings) async throws -> [BridgeSavedWindowReference] {
        let bridge = self.bridge
        let data = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.collectionListReferences(settings: settings, collectionID: collectionID,
                                                    limit: 50, offset: 0)
            }
        }.value
        let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard envelope.status == "OK", let result = envelope.result,
              result.status == "OK", let references = result.references,
              references.allSatisfy({ $0.collection_id == collectionID }) else {
            throw BridgeError.invalidPayload
        }
        return references
    }

    private func refreshCollections(operationID: UUID, contextID: UUID, settings: BridgeStartupSettings,
                                    requiring requiredCollection: BridgeCollection? = nil) async throws -> Bool {
        let bridge = self.bridge
        let data = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "collection_list", arguments: ["limit": 100, "offset": 0])
            }
        }.value
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
        guard envelope.status == "OK", let result = envelope.result,
              result.status == "OK", let responseCollections = result.collections else {
            throw BridgeError.invalidPayload
        }
        if let requiredCollection {
            guard let listed = responseCollections.first(where: { $0.collection_id == requiredCollection.collection_id }),
                  listed.title == requiredCollection.title else { throw BridgeError.invalidPayload }
        }
        collections = responseCollections
        return true
    }

    private func refreshSelectedCollectionEvidence(_ collection: BridgeCollection,
                                                  operationID: UUID,
                                                  contextID: UUID,
                                                  settings: BridgeStartupSettings,
                                                  requiringSelectionID: String? = nil,
                                                  requiringWindowReferenceID: String? = nil,
                                                  excludingSelectionID: String? = nil) async throws -> Bool {
        let bridge = self.bridge
        let detailData = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.run(settings: settings, operation: "collection_detail",
                               arguments: ["collection_id": collection.collection_id])
            }
        }.value
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        let detail = try JSONDecoder().decode(BridgeEnvelope.self, from: detailData)
        guard detail.status == "OK", let result = detail.result, result.status == "OK",
              let returnedCollection = result.collection,
              returnedCollection.collection_id == collection.collection_id,
              let pointSelections = result.selections,
              pointSelections.allSatisfy({ $0.collection_id == collection.collection_id }),
              requiringSelectionID.map({ id in pointSelections.contains(where: { $0.selection_id == id }) }) ?? true,
              excludingSelectionID.map({ id in !pointSelections.contains(where: { $0.selection_id == id }) }) ?? true else {
            throw BridgeError.invalidPayload
        }
        let windowReferences = try await fetchWindowReferences(collectionID: collection.collection_id, settings: settings)
        await pauseCollectionResponseForTesting()
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return false }
        guard windowReferences.allSatisfy({ $0.collection_id == collection.collection_id }) else {
            throw BridgeError.invalidPayload
        }
        guard requiringWindowReferenceID.map({ id in windowReferences.contains(where: { $0.selection_id == id }) }) ?? true else {
            throw BridgeError.invalidPayload
        }
        selectedCollection = returnedCollection
        renameCollectionTitle = returnedCollection.title
        savedSelections = pointSelections
        savedWindowReferences = windowReferences
        return true
    }

    func createCollection() {
        guard let operation = beginCollectionOperation() else { return }
        let title = newCollectionTitle
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_create", arguments: ["title": title])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let item = envelope.result?.collection,
                      !item.collection_id.isEmpty,
                      !item.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                selectedCollection = item
                newCollectionTitle = ""
                renameCollectionTitle = item.title
                savedSelections = []
                savedWindowReferences = []
                guard try await refreshCollections(operationID: operationID, contextID: contextID,
                                                   settings: settings, requiring: item) else { return }
                status = "Collection created; collection list refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Collection created; mutation accepted, refresh unsuccessful."
                    : "Collection could not be created: \(error.localizedDescription)"
            }
        }
    }

    func renameCollection() {
        guard let selectedCollection, !isWorking else { return }
        let title = renameCollectionTitle
        guard let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        let collectionID = selectedCollection.collection_id
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_rename", arguments: [
                            "collection_id": collectionID, "title": title,
                        ])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let returned = envelope.result?.collection,
                      returned.collection_id == collectionID,
                      !returned.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                self.selectedCollection = returned
                self.renameCollectionTitle = returned.title
                guard try await refreshCollections(operationID: operationID, contextID: contextID,
                                                   settings: settings, requiring: returned) else { return }
                status = "Collection renamed; collection list refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Collection renamed; mutation accepted, refresh unsuccessful."
                    : "Collection rename failed: \(error.localizedDescription)"
            }
        }
    }

    func canSaveCurrentCandidate(_ candidate: BridgeCandidate) -> Bool {
        let isPointCandidate = candidate.candidate_type == "POINT"
            || (retrievalMode == .hybrid && candidate.location_kind == "POINT")
        guard isPointCandidate,
              activeRepresentationKind == "POINT",
              resultOrigin != nil,
              let candidateRef = candidate.candidate_ref,
              !candidateRef.isEmpty,
              selectedCandidate?.id == candidate.id else { return false }
        if activeRepresentationIsExplicit && activeRepresentationKind != "POINT" { return false }
        return true
    }

    func actualPilotWindowHitIdentity(_ hit: BridgeVideoHit,
                                      snapshot: BridgeMediaAcceptSnapshot) -> [String: Any]? {
        guard hit.canRequestOriginalPlayback,
              let occurrenceID = hit.occurrence_id, !occurrenceID.isEmpty,
              let sourceRevisionID = hit.source_revision_id, !sourceRevisionID.isEmpty,
              !snapshot.query_id.isEmpty,
              isValidSHA256(snapshot.query_sha256),
              isValidSHA256(snapshot.snapshot_sha256),
              isValidSHA256(snapshot.compatibility_sha256),
              !hit.generation_id.isEmpty, !hit.revision_id.isEmpty,
              isValidSHA256(hit.window_fingerprint),
              isValidSHA256(hit.source_sha256),
              hit.vector_row_id >= 0, hit.expected_ordinal >= 0,
              hit.stream_index >= 0,
              hit.start_pts < hit.end_pts_exclusive,
              hit.timebase_num > 0, hit.timebase_den > 0 else {
            return nil
        }
        return [
            "query_id": snapshot.query_id,
            "query_sha256": snapshot.query_sha256,
            "snapshot_sha256": snapshot.snapshot_sha256,
            "compatibility_sha256": snapshot.compatibility_sha256,
            "generation_id": hit.generation_id,
            "revision_id": hit.revision_id,
            "row_id": hit.vector_row_id,
            "expected_ordinal": hit.expected_ordinal,
            "window_fingerprint": hit.window_fingerprint,
            "occurrence_id": occurrenceID,
            "source_revision_id": sourceRevisionID,
            "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index,
            "start_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        ]
    }

    func canSaveActualPilotVideoHit(_ hit: BridgeVideoHit) -> Bool {
        guard selectedCollection != nil,
              let snapshot = acknowledgedActualPilotSnapshot,
              acknowledgedActualPilotContextID == startupContextID,
              videoHits.contains(hit),
              actualPilotWindowHitIdentity(hit, snapshot: snapshot) != nil,
              !isWorking else { return false }
        return true
    }

    func saveActualPilotVideoHit(_ hit: BridgeVideoHit) {
        guard let collection = selectedCollection,
              canSaveActualPilotVideoHit(hit),
              let snapshot = acknowledgedActualPilotSnapshot,
              let hitIdentity = actualPilotWindowHitIdentity(hit, snapshot: snapshot),
              let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        let hitBox = BridgeRequestArgumentsBox(hitIdentity)
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionAddWindowReference(
                            settings: settings,
                            collectionID: collection.collection_id,
                            hit: hitBox.arguments
                        )
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      acknowledgedActualPilotSnapshot == snapshot,
                      videoHits.contains(hit) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let reference = envelope.result?.reference,
                      reference.collection_id == collection.collection_id,
                      reference.hit_key.queryID == snapshot.query_id,
                      reference.hit_key.querySHA256 == snapshot.query_sha256,
                      reference.hit_key.snapshotSHA256 == snapshot.snapshot_sha256,
                      reference.hit_key.compatibilitySHA256 == snapshot.compatibility_sha256,
                      reference.hit_key.occurrenceID == hit.occurrence_id,
                      reference.hit_key.sourceRevisionID == hit.source_revision_id,
                      reference.hit_key.streamIndex == Int64(hit.stream_index),
                      reference.hit_key.startPTS == Int64(hit.start_pts),
                      reference.hit_key.endPTSExclusive == Int64(hit.end_pts_exclusive),
                      reference.hit_key.timebaseNum == Int64(hit.timebase_num),
                      reference.hit_key.timebaseDen == Int64(hit.timebase_den) else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                guard try await refreshSelectedCollectionEvidence(
                    collection, operationID: operationID, contextID: contextID, settings: settings,
                    requiringWindowReferenceID: reference.selection_id
                ) else { return }
                status = "VIDEO_WINDOW saved; collection evidence refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "VIDEO_WINDOW saved; mutation accepted, collection refresh unsuccessful."
                    : "VIDEO_WINDOW could not be saved: \(error.localizedDescription)"
            }
        }
    }

    func canSavePersonalLocalWindow(_ hit: PersonalLocalSearchHit) -> Bool {
        guard selectedCollection != nil,
              acknowledgedPersonalLocalAcceptance == personalLocalAcceptance,
              let acceptance = acknowledgedPersonalLocalAcceptance,
              acceptance.startupContextID == startupContextID,
              personalLocalHits.contains(hit), !isWorking else { return false }
        return (try? mediaScope(for: hit, acceptance: acceptance)) != nil
    }

    func savePersonalLocalWindow(_ hit: PersonalLocalSearchHit) {
        guard let collection = selectedCollection,
              canSavePersonalLocalWindow(hit),
              let acceptance = acknowledgedPersonalLocalAcceptance,
              let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        let hitBox = BridgeRequestArgumentsBox(personalLocalWindowHitIdentity(hit, acceptance: acceptance))
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionAddWindowReference(settings: settings,
                                                                collectionID: collection.collection_id,
                                                                hit: hitBox.arguments)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      acknowledgedPersonalLocalAcceptance == acceptance,
                      personalLocalHits.contains(hit) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let reference = envelope.result?.reference,
                      reference.collection_id == collection.collection_id,
                      reference.hit_key.queryID == acceptance.queryID,
                      reference.hit_key.querySHA256 == acceptance.querySHA256,
                      reference.hit_key.snapshotSHA256 == acceptance.snapshotSHA256,
                      reference.hit_key.compatibilitySHA256 == acceptance.compatibilitySHA256,
                      reference.hit_key.occurrenceID == hit.occurrence_id,
                      reference.hit_key.sourceRevisionID == hit.source_revision_id,
                      reference.hit_key.startPTS == Int64(hit.start_pts),
                      reference.hit_key.endPTSExclusive == Int64(hit.end_pts_exclusive) else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                guard try await refreshSelectedCollectionEvidence(
                    collection, operationID: operationID, contextID: contextID, settings: settings,
                    requiringWindowReferenceID: reference.selection_id
                ) else { return }
                status = "VIDEO_WINDOW saved; collection evidence refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "VIDEO_WINDOW saved; mutation accepted, collection refresh unsuccessful."
                    : "VIDEO_WINDOW could not be saved: \(error.localizedDescription)"
            }
        }
    }

    func saveCurrentCandidate() {
        guard let collection = selectedCollection,
              let candidate = selectedCandidate,
              canSaveCurrentCandidate(candidate),
              let ref = candidate.candidate_ref,
              !isWorking else { return }
        guard let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_add_candidate", arguments: [
                            "collection_id": collection.collection_id, "candidate_ref": ref,
                        ])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", let selection = envelope.result?.selection,
                      selection.collection_id == collection.collection_id else { throw BridgeError.invalidPayload }
                mutationAccepted = true
                guard try await refreshSelectedCollectionEvidence(collection, operationID: operationID,
                                                                   contextID: contextID, settings: settings,
                                                                   requiringSelectionID: selection.selection_id) else { return }
                status = "Native source timing saved to collection."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Selection saved; mutation accepted, refresh unsuccessful."
                    : "Selection could not be saved: \(error.localizedDescription)"
            }
        }
    }

    static func collectionSeekResolutionError(from envelope: BridgeEnvelope) -> String? {
        if envelope.status == "UNAVAILABLE" || envelope.result?.status == "UNAVAILABLE" {
            let code = envelope.result?.error_code ?? envelope.error_code ?? "SOURCE_SEEK_UNAVAILABLE"
            if code == "SOURCE_SEEK_UNAVAILABLE" || code == "SOURCE_UNAVAILABLE" {
                return "Source is unavailable or could not be verified (\(code))."
            }
            return "Source seek unavailable (\(code))."
        }
        if envelope.status == "ERROR" || envelope.result?.status == "ERROR" {
            if let code = envelope.result?.error_code ?? envelope.error_code, !code.isEmpty {
                return "Bridge error (\(code))."
            }
            return "Bridge error (ERROR)."
        }
        if let code = envelope.error_code, !code.isEmpty {
            return "Bridge error (\(code))."
        }
        return nil
    }

    func resolveSeek(_ selection: BridgeSavedSelection) {
        guard let collection = selectedCollection, collection.collection_id == selection.collection_id,
              savedSelections.contains(where: { $0.selection_id == selection.selection_id }), !isWorking else { return }
        let operationID = UUID(), contextID = startupContextID, settings = startupSettings
        activeCollectionOperationID = operationID; isWorking = true
        clearPlayer()
        collectionSeekStatus[selection.selection_id] = "Resolving saved source timing…"
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionSeekRequest(settings: settings, collectionID: collection.collection_id, selectionID: selection.selection_id)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      selectedCollection?.collection_id == collection.collection_id,
                      savedSelections.contains(where: { $0.selection_id == selection.selection_id && $0.collection_id == collection.collection_id }) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let reason = Self.collectionSeekResolutionError(from: envelope) {
                    clearPlayer()
                    collectionSeekStatus[selection.selection_id] = "Saved source timing could not be resolved: \(reason)"
                    return
                }
                guard envelope.status == "OK", let result = envelope.result, result.status == "OK",
                      result.resolution_state == "AUTHORIZED_AT_RESOLUTION_TIME", let seek = result.seek_request,
                      seek.occurrence_id == selection.occurrence_id, seek.source_revision_id == selection.revision_id,
                      seek.source_sha256 == selection.source_sha256, seek.stream_index == selection.stream_index,
                      seek.selection_kind == "POINT", seek.target_pts == selection.pts,
                      seek.timebase_num == selection.timebase_num, seek.timebase_den == selection.timebase_den,
                      result.source_locator == nil else { throw BridgeError.invalidPayload }
                collectionSeekStatus[selection.selection_id] = "Timing resolved · validating source clock…"
                try await performCollectionSeekPlayback(
                    selectionID: selection.selection_id, collectionID: collection.collection_id,
                    occurrenceID: seek.occurrence_id, sourceRevisionID: seek.source_revision_id,
                    pts: seek.target_pts, timebaseNumerator: seek.timebase_num,
                    timebaseDenominator: seek.timebase_den, operationID: operationID,
                    contextID: contextID, settings: settings
                )
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                clearPlayer()
                let status = collectionSeekStatus[selection.selection_id] ?? ""
                collectionSeekStatus[selection.selection_id] = status.contains("requesting fresh playback authorization")
                    ? "Fresh playback authorization refused: \(error.localizedDescription)"
                    : "Saved source timing could not be resolved: \(error.localizedDescription)"
            }
        }
    }

    func resolveSavedSeekAction(_ selection: BridgeSavedSelection) -> () -> Void {
        { [weak self] in self?.resolveSeek(selection) }
    }

    func resolveSavedSeekAction(_ reference: BridgeSavedWindowReference) -> () -> Void {
        { [weak self] in self?.resolveSeek(reference) }
    }

    func resolveSeek(_ reference: BridgeSavedWindowReference) {
        guard let collection = selectedCollection, collection.collection_id == reference.collection_id,
              savedWindowReferences.contains(where: { $0.selection_id == reference.selection_id }), !isWorking else { return }
        let operationID = UUID(), contextID = startupContextID, settings = startupSettings
        activeCollectionOperationID = operationID; isWorking = true
        clearPlayer()
        collectionSeekStatus[reference.selection_id] = "Resolving saved WINDOW timing…"
        Task {
            defer { finishCollectionOperation(operationID) }
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker { try bridge.collectionSeekRequest(settings: settings, collectionID: collection.collection_id, selectionID: reference.selection_id) }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
                      selectedCollection?.collection_id == collection.collection_id,
                      savedWindowReferences.contains(where: { $0.selection_id == reference.selection_id && $0.collection_id == collection.collection_id }) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                if let reason = Self.collectionSeekResolutionError(from: envelope) {
                    clearPlayer()
                    collectionSeekStatus[reference.selection_id] = "Saved WINDOW timing could not be resolved: \(reason)"
                    return
                }
                guard envelope.status == "OK", let result = envelope.result, result.status == "OK",
                      result.resolution_state == "AUTHORIZED_AT_RESOLUTION_TIME", let seek = result.seek_request,
                      seek.selection_kind == "WINDOW", seek.occurrence_id == reference.hit_key.occurrenceID,
                      seek.source_revision_id == reference.hit_key.sourceRevisionID, seek.source_sha256 == reference.hit_key.sourceSHA256,
                      seek.stream_index == reference.hit_key.streamIndex, seek.target_pts == reference.hit_key.startPTS,
                      let endPTS = seek.end_pts_exclusive, Int64(endPTS) == reference.hit_key.endPTSExclusive,
                      seek.timebase_num == reference.hit_key.timebaseNum, seek.timebase_den == reference.hit_key.timebaseDen,
                      result.source_locator == nil else { throw BridgeError.invalidPayload }
                collectionSeekStatus[reference.selection_id] = "WINDOW timing resolved · validating source clock…"
                try await performCollectionSeekPlayback(
                    selectionID: reference.selection_id, collectionID: collection.collection_id,
                    occurrenceID: seek.occurrence_id, sourceRevisionID: seek.source_revision_id,
                    pts: seek.target_pts, timebaseNumerator: seek.timebase_num,
                    timebaseDenominator: seek.timebase_den, operationID: operationID,
                    contextID: contextID, settings: settings
                )
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                clearPlayer()
                let status = collectionSeekStatus[reference.selection_id] ?? ""
                collectionSeekStatus[reference.selection_id] = status.contains("requesting fresh playback authorization")
                    ? "Fresh playback authorization refused: \(error.localizedDescription)"
                    : "Saved WINDOW timing could not be resolved: \(error.localizedDescription)"
            }
        }
    }

    @MainActor
    private func performCollectionSeekPlayback(
        selectionID: String, collectionID: String, occurrenceID: String, sourceRevisionID: String,
        pts: Int, timebaseNumerator: Int, timebaseDenominator: Int,
        operationID: UUID, contextID: UUID, settings: BridgeStartupSettings
    ) async throws {
        guard let presentationTime = sourcePTSAsCMTime(pts: pts, timebaseNumerator: timebaseNumerator,
                                                      timebaseDenominator: timebaseDenominator) else {
            throw BridgeError.invalidPayload
        }
        collectionSeekStatus[selectionID] = "Source timing validated · requesting fresh playback authorization…"
        let exchange = try await Task.detached { [bridge] in
            try await bridge.performOnIOWorker {
                try bridge.sourceIdentityPlayback(occurrenceID: occurrenceID,
                                                  sourceRevisionID: sourceRevisionID,
                                                  settings: settings)
            }
        }.value
        let playback = try decodePersonalLocalPlaybackResponse(
            from: exchange.data, expectedRequestID: exchange.requestID,
            occurrenceID: occurrenceID, sourceRevisionID: sourceRevisionID
        )
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
              selectedCollection?.collection_id == collectionID,
              savedSelections.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID })
                || savedWindowReferences.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID }),
              let locator = playback.source_locator else { throw BridgeError.operationFailure("PLAYBACK_REFUSED") }

        collectionSeekStatus[selectionID] = "Playback authorized · validating source track segments…"
        let assetURL = URL(fileURLWithPath: locator)
        let playbackLease = acquirePlaybackLease(for: assetURL)
        let target: CMTime
        if let loadPlaybackTrackSegments {
            let segments = try await loadPlaybackTrackSegments(assetURL)
            guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                presentationTime, segments: segments
            ) else {
                throw BridgeError.invalidPayload
            }
            target = mapped
        } else {
            let asset = AVURLAsset(url: assetURL)
            guard let track = try await asset.loadTracks(withMediaType: .video).first else {
                throw BridgeError.invalidPayload
            }
            let segments = try await track.load(.segments)
            guard let mapped = PlaybackController.mapPresentationTimeToTarget(
                presentationTime, trackSegments: segments
            ) else {
                throw BridgeError.invalidPayload
            }
            target = mapped
        }
        guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings),
              selectedCollection?.collection_id == collectionID,
              savedSelections.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID })
                || savedWindowReferences.contains(where: { $0.selection_id == selectionID && $0.collection_id == collectionID }) else { return }

        let player = makePlaybackPlayer(assetURL)
        let owner = PlaybackPresentationOwner.candidate("collection:\(collectionID):\(selectionID)")
        bindPlayer(player, to: owner, accessLease: playbackLease)
        collectionSeekStatus[selectionID] = SourceTimingFormatting.seekInProgress(
            pts: pts, timebaseNumerator: timebaseNumerator, timebaseDenominator: timebaseDenominator
        )
        let outcome = await performSeekWhenReady(player: player, to: target)
        let isCurrent = ownsCollectionOperation(operationID, contextID: contextID, settings: settings)
            && selectedCollection?.collection_id == collectionID
            && playerPresentationOwner == owner
            && self.player === player
        finalizePlaybackSeek(
            outcome,
            player: player,
            isCurrent: isCurrent,
            completedStatus: SourceTimingFormatting.seekCompleted(
                pts: pts, timebaseNumerator: timebaseNumerator, timebaseDenominator: timebaseDenominator
            ),
            publishStatus: { self.collectionSeekStatus[selectionID] = $0 }
        )
    }

    func removeSelection(_ selection: BridgeSavedSelection) {
        guard let collection = selectedCollection, !isWorking,
              selection.collection_id == collection.collection_id,
              savedSelections.contains(where: {
                  $0.selection_id == selection.selection_id && $0.collection_id == collection.collection_id
              }) else { return }
        guard let operation = beginCollectionOperation() else { return }
        let (operationID, contextID, settings) = operation
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "collection_remove_selection", arguments: [
                            "collection_id": collection.collection_id, "selection_id": selection.selection_id,
                        ])
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", envelope.result?.status == "OK" else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                savedSelections.removeAll { $0.selection_id == selection.selection_id && $0.collection_id == collection.collection_id }
                guard try await refreshSelectedCollectionEvidence(collection, operationID: operationID,
                                                                   contextID: contextID, settings: settings,
                                                                   excludingSelectionID: selection.selection_id) else { return }
                status = "Point selection removed; collection evidence refreshed."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "Point selection removed; mutation accepted, refresh unsuccessful."
                    : "Point selection removal failed: \(error.localizedDescription)"
            }
        }
    }

    func removeWindowReference(_ reference: BridgeSavedWindowReference) {
        guard let collection = selectedCollection,
              reference.collection_id == collection.collection_id,
              savedWindowReferences.contains(where: {
                  $0.selection_id == reference.selection_id && $0.collection_id == collection.collection_id
              }),
              !isWorking else { return }
        let operationID = UUID()
        let contextID = startupContextID
        activeCollectionOperationID = operationID
        isWorking = true
        let settings = startupSettings
        Task {
            defer { finishCollectionOperation(operationID) }
            var mutationAccepted = false
            do {
                let data = try await Task.detached { [bridge] in
                    try await bridge.performOnIOWorker {
                        try bridge.collectionRemoveWindow(settings: settings,
                                                         collectionID: collection.collection_id,
                                                         selectionID: reference.selection_id)
                    }
                }.value
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard envelope.status == "OK", envelope.result?.status == "OK" else {
                    throw BridgeError.invalidPayload
                }
                mutationAccepted = true
                savedWindowReferences.removeAll {
                    $0.selection_id == reference.selection_id && $0.collection_id == collection.collection_id
                }
                status = "Saved WINDOW reference removed; refreshing collection evidence…"
                let refreshedReferences = try await fetchWindowReferences(
                    collectionID: collection.collection_id, settings: settings
                )
                await pauseCollectionResponseForTesting()
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                guard !refreshedReferences.contains(where: { $0.selection_id == reference.selection_id }) else {
                    throw BridgeError.invalidPayload
                }
                savedWindowReferences = refreshedReferences
                status = "Historical saved WINDOW reference removed · bounded reference page; total coverage not reported."
            } catch {
                guard ownsCollectionOperation(operationID, contextID: contextID, settings: settings) else { return }
                status = mutationAccepted
                    ? "WINDOW reference removed; mutation accepted, refresh unsuccessful."
                    : "WINDOW reference removal failed: \(error.localizedDescription)"
            }
        }
    }

    func loadIndexManager() {
        guard !isWorking else { return }
        let requestID = UUID()
        let contextID = startupContextID
        activeIndexManagerRequestID = requestID
        indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
        indexSummary = "Checking index status…"
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        Task {
            defer {
                if activeIndexManagerRequestID == requestID {
                    activeIndexManagerRequestID = nil
                    isWorking = false
                }
            }
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "index_manager", arguments: [:])
                    }
                }.value
                #if DEBUG
                await indexManagerResponseBarrierForTesting?()
                #endif
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                guard activeIndexManagerRequestID == requestID,
                      contextID == startupContextID, settings == startupSettings else { return }
                guard envelope.status == "OK", let result = envelope.result, result.status == "OK",
                      let evidenceState = result.index_evidence_state, !evidenceState.isEmpty,
                      let sourceCount = result.source_count, sourceCount >= 0,
                      let activationState = result.activation_state, !activationState.isEmpty,
                      let capability = result.mutation_capability,
                      ["AUTHORIZED_SYNTHETIC_RECOVERY", "UNAVAILABLE", "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"].contains(capability),
                      let preview = result.reconciliation_preview else {
                    throw BridgeError.invalidPayload
                }
                indexMutationCapability = capability
                indexSummary = "Index \(evidenceState) · \(sourceCount) sources · activation \(activationState) · mutations \(capability)"
                status = "Read-only reconciliation preview: \(preview.count) operations."
            } catch {
                guard activeIndexManagerRequestID == requestID,
                      contextID == startupContextID, settings == startupSettings else { return }
                indexMutationCapability = "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
                indexSummary = "Index status unavailable or invalid: \(error.localizedDescription)"
                status = "Index status failed or unavailable; prior reconciliation preview is no longer current."
            }
        }
    }

    func reconcileIndex() {
        guard indexReconciliationAuthorizedAtStartup,
              indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY", !isWorking else { return }
        isWorking = true
        let settings = startupSettings
        Task {
            var shouldRefresh = false
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "index_manager_reconcile", arguments: [:])
                    }
                }.value
                let response = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                status = response.status == "OK" ? "Authorized synthetic reconciliation completed." : (response.result?.error_code ?? response.error_code ?? "Synthetic reconciliation unavailable.")
                shouldRefresh = response.status == "OK"
            } catch { status = error.localizedDescription }
            isWorking = false
            if shouldRefresh { loadIndexManager() }
        }
    }

    func playLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        selectLibrarySource(source)
        let identity = source.presentationIdentity
        let owner = PlaybackPresentationOwner.library(identity)
        guard let occurrenceID = source.occurrence_id,
              !occurrenceID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              source.occurrence_identity_state == "VERIFIED" else {
            setPlaybackFailure("A verified occurrence identity is required for source playback.", for: owner)
            return
        }
        guard !source.revision_id.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            setPlaybackFailure("A verified source revision identity is required for source playback.", for: owner)
            return
        }
        let sourceRevisionID = source.revision_id
        preparePlayback(for: owner)
        ensureBridgeAccessLease()
        isWorking = true
        let settings = startupSettings
        let requestContextID = startupContextID
        Task {
            do {
                let exchange = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.sourceIdentityPlayback(
                            occurrenceID: occurrenceID,
                            sourceRevisionID: sourceRevisionID,
                            settings: settings
                        )
                    }
                }.value
                let response = try decodePersonalLocalPlaybackResponse(
                    from: exchange.data,
                    expectedRequestID: exchange.requestID,
                    occurrenceID: occurrenceID,
                    sourceRevisionID: sourceRevisionID
                )
                guard startupContextID == requestContextID,
                      selectedSource?.presentationIdentity == identity else {
                    isWorking = false
                    return
                }
                guard let locator = response.source_locator else {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                    isWorking = false
                    return
                }
                let assetURL = URL(fileURLWithPath: locator)
                let playbackLease = acquirePlaybackLease(for: assetURL)
                bindPlayer(AVPlayer(url: assetURL), to: owner, accessLease: playbackLease)
                previewStatus = "Source playback is inspection-only; no exact PTS seek is asserted."
            } catch {
                if startupContextID == requestContextID, selectedSource?.presentationIdentity == identity {
                    setPlaybackFailure("Source unavailable or playback policy refused.", for: owner)
                }
            }
            isWorking = false
        }
    }

    func selectLibrarySource(_ source: BridgeSource) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard selectedSource?.presentationIdentity != source.presentationIdentity else { return }
        mediaRequestGeneration &+= 1
        sourceMediaRequestGeneration &+= 1
        sourceMediaLoadingMoreIdentity = nil
        sourceMediaInteractionRevision &+= 1
        hoveredSourceSampleIdentity = nil
        mediaImageCache.select(nil)
        selectedSource = source
        let presentationIdentity = source.presentationIdentity
        if let samples = sourceMediaSamples[presentationIdentity],
           let priorIndex = sourceMediaSelectionIndex[presentationIdentity], samples.indices.contains(priorIndex),
           let identity = sourceMediaSampleImageIdentities[presentationIdentity]?[samples[priorIndex].sampleID],
           mediaImageCache.cachedImage(for: identity) != nil {
            mediaImageCache.select(identity)
            sourceMediaImageIdentities[presentationIdentity] = identity
            sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(samples[priorIndex].pts) · timebase \(samples[priorIndex].timebaseNum)/\(samples[priorIndex].timebaseDen)"
            return
        }
        mediaImageCache.select(sourceMediaImageIdentities[presentationIdentity])
        let priorIndex = sourceMediaSelectionIndex[presentationIdentity] ?? 0
        sourceMediaPendingSelectionIndex[presentationIdentity] = priorIndex
        sourceMediaStatus = "Requesting admitted source visual…"
        if let samples = sourceMediaSamples[presentationIdentity], samples.indices.contains(priorIndex),
           let key = sourceMediaScopeKeys[presentationIdentity],
           let commitment = sourceMediaManifestCommitments[presentationIdentity],
           mediaPresentationStartupConfiguration != nil {
            let generation = sourceMediaRequestGeneration
            let contextID = startupContextID
            let settings = startupSettings
            sourceMediaStatus = "Loading source sample at PTS \(samples[priorIndex].pts)…"
            Task {
                await loadSourceMediaImage(source: source, sample: samples[priorIndex], sampleIndex: priorIndex,
                                           scope: key, manifestCommitment: commitment,
                                           generation: generation, contextID: contextID, settings: settings)
            }
        } else if mediaPresentationStartupConfiguration != nil {
            Task { await requestSourceMedia(for: source) }
        }
    }

    func selectSourceMediaSample(_ index: Int, for source: BridgeSource) {
        guard selectedSource?.presentationIdentity == source.presentationIdentity,
              let samples = sourceMediaSamples[source.presentationIdentity], samples.indices.contains(index) else {
            sourceMediaStatus = "Selected source sample is unavailable; previous admitted image remains selected."
            return
        }
        guard samples[index].mediaState == .ready else {
            sourceMediaStatus = "Selected source sample is unavailable; previous admitted image remains selected."
            return
        }
        hoveredSourceSampleIdentity = nil
        setSourceMediaVisibleGroup(index / LibrarySourceSampleGroups.maximumVisibleSamples, for: source.presentationIdentity)
        sourceMediaLoadingMoreIdentity = nil
        let presentationIdentity = source.presentationIdentity
        if let identity = sourceMediaSampleImageIdentities[presentationIdentity]?[samples[index].sampleID],
           mediaImageCache.cachedImage(for: identity) != nil {
            sourceMediaRequestGeneration &+= 1
            mediaImageCache.select(identity)
            sourceMediaImageIdentities[presentationIdentity] = identity
            sourceMediaSelectionIndex[presentationIdentity] = index
            sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(samples[index].pts) · timebase \(samples[index].timebaseNum)/\(samples[index].timebaseDen)"
            return
        }
        sourceMediaRequestGeneration &+= 1
        let generation = sourceMediaRequestGeneration
        mediaImageCache.select(nil)
        let contextID = startupContextID
        let settings = startupSettings
        sourceMediaPendingSelectionIndex[presentationIdentity] = index
        sourceMediaStatus = "Loading source sample at PTS \(samples[index].pts)…"
        Task { await loadSourceMediaImage(source: source, sample: samples[index], sampleIndex: index,
                                           scope: sourceMediaScopeKeys[presentationIdentity],
                                           manifestCommitment: sourceMediaManifestCommitments[presentationIdentity],
                                           generation: generation, contextID: contextID, settings: settings) }
    }

    func loadMoreSourceMediaSamples(for source: BridgeSource) {
        let presentationIdentity = source.presentationIdentity
        guard selectedSource?.presentationIdentity == presentationIdentity,
              let offset = sourceMediaNextOffsets[presentationIdentity],
              let key = sourceMediaScopeKeys[presentationIdentity],
              let commitment = sourceMediaManifestCommitments[presentationIdentity],
              sourceMediaLoadingMoreIdentity == nil, !isWorking else { return }
        sourceMediaLoadingMoreIdentity = presentationIdentity
        sourceMediaRequestGeneration &+= 1
        let generation = sourceMediaRequestGeneration
        let contextID = startupContextID
        let settings = startupSettings
        Task {
            defer {
                if generation == sourceMediaRequestGeneration, contextID == startupContextID,
                   sourceMediaLoadingMoreIdentity == presentationIdentity {
                    sourceMediaLoadingMoreIdentity = nil
                }
            }
            do {
                let scope = MediaScope.source(key)
                let page = try await mediaExchange("media_manifest", arguments: [
                    "scope": try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope)),
                    "limit": 8, "offset": offset,
                ], settings: settings, as: MediaManifestPayload.self)
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
                guard let records = page.result?.samples else {
                    sourceMediaStatus = "Next SOURCE manifest page unavailable or invalid; current samples remain selected."
                    return
                }
                let (minimumNextOffset, overflow) = offset.addingReportingOverflow(records.count)
                guard page.status == "OK", page.result?.status == "OK", page.result?.scope == scope,
                      page.result?.limit == 8, page.result?.offset == offset,
                      page.result?.manifest_commitment_sha256 == commitment,
                      records.count <= 8, !overflow,
                      page.result?.next_offset.map({ $0 > offset && $0 >= minimumNextOffset }) ?? true else {
                    sourceMediaStatus = "Next SOURCE manifest page unavailable or invalid; current samples remain selected."
                    return
                }
                let selected = records.filter { $0.profile == "SELECTED" }
                let current = sourceMediaSamples[presentationIdentity] ?? []
                guard selected.allSatisfy({ $0.parentCommitmentSHA256 == commitment }),
                      Set((current + selected).map(\.sampleID)).count == current.count + selected.count,
                      selected.first.map({ first in current.last.map { $0.pts <= first.pts } ?? true }) ?? true,
                      zip(selected, selected.dropFirst()).allSatisfy({ pair in pair.0.pts <= pair.1.pts }) else {
                    sourceMediaStatus = "Next SOURCE manifest page did not continue verified order."
                    return
                }
                for sample in selected { try sample.validate(for: scope) }
                sourceMediaSamples[presentationIdentity] = current + selected
                sourceMediaNextOffsets[presentationIdentity] = page.result?.next_offset
                for (index, sample) in selected.enumerated() {
                    await loadSourceMediaImage(source: source, sample: sample,
                                              sampleIndex: current.count + index, scope: key,
                                              manifestCommitment: commitment, generation: generation,
                                              contextID: contextID, settings: settings, publishStatus: false)
                }
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity,
                      sourceMediaLoadingMoreIdentity == presentationIdentity else { return }
                sourceMediaStatus = "Loaded \(selected.count) more admitted SOURCE samples · source-native PTS order."
            } catch {
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
                sourceMediaStatus = "Next SOURCE manifest page unavailable: \(error.localizedDescription)"
            }
        }
    }

    private func requestSourceMedia(for source: BridgeSource) async {
        guard mediaPresentationStartupConfiguration != nil,
              source.occurrence_identity_state == "VERIFIED",
              selectedSource?.presentationIdentity == source.presentationIdentity else { return }
        let generation = sourceMediaRequestGeneration
        let contextID = startupContextID
        let settings = startupSettings
        do {
            var matchingKey: SourceKey?
            var offset = 0
            repeat {
                let page = try await mediaExchange("media_catalog", arguments: [
                    "filter": [:], "limit": 50, "offset": offset,
                ], settings: settings, as: MediaCatalogPayload.self)
                guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                      settings == startupSettings,
                      selectedSource?.presentationIdentity == source.presentationIdentity else { return }
                guard page.status == "OK", page.result?.status == "OK", let result = page.result else {
                    sourceMediaStatus = "No verified SOURCE identity was available for this source."
                    return
                }
                guard result.offset == offset, result.items.count <= 50 else {
                    sourceMediaStatus = "SOURCE catalog page identity was invalid."
                    return
                }
                matchingKey = result.items.compactMap(\.source_key).first(where: {
                    $0.occurrenceID == source.occurrence_id &&
                    $0.sourceRevisionID == source.revision_id &&
                    $0.sourceSHA256 == source.source_sha256 &&
                    $0.streamIndex == Int64(source.stream_index)
                })
                guard matchingKey == nil, let next = result.next_offset else { break }
                guard next > offset else {
                    sourceMediaStatus = "SOURCE catalog pagination did not make forward progress."
                    return
                }
                offset = next
            } while offset < 1_000_000
            guard let key = matchingKey else {
                sourceMediaStatus = "No verified SOURCE identity was available for this source."
                return
            }
            let presentationIdentity = source.presentationIdentity
            sourceMediaScopeKeys[presentationIdentity] = key
            let scope = MediaScope.source(key)
            let scopeObject = try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope))
            let manifest = try await mediaExchange("media_manifest", arguments: [
                "scope": scopeObject, "limit": 8, "offset": 0,
            ], settings: settings, as: MediaManifestPayload.self)
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard manifest.status == "OK", manifest.result?.status == "OK",
                  manifest.result?.scope == scope, manifest.result?.limit == 8,
                  manifest.result?.offset == 0,
                  let manifestCommitment = manifest.result?.manifest_commitment_sha256,
                  let samples = manifest.result?.samples, samples.count <= 8,
                  manifest.result?.next_offset.map({ $0 > 0 && $0 >= samples.count }) ?? true else {
                sourceMediaStatus = "No selected source samples are available."
                return
            }
            guard isValidSHA256(manifestCommitment),
                  samples.allSatisfy({ $0.parentCommitmentSHA256 == manifestCommitment }) else {
                sourceMediaStatus = "Source manifest commitment was invalid."
                return
            }
            sourceMediaManifestCommitments[presentationIdentity] = manifestCommitment
            sourceMediaNextOffsets[presentationIdentity] = manifest.result?.next_offset
            let ordered = samples.filter { $0.profile == "SELECTED" }
            guard ordered.count <= 8,
                  Set(ordered.map(\.sampleID)).count == ordered.count,
                  zip(ordered, ordered.dropFirst()).allSatisfy({ $0.pts <= $1.pts }) else {
                sourceMediaStatus = "Source manifest order or sample identity was invalid."
                return
            }
            for sample in ordered { try sample.validate(for: scope) }
            sourceMediaSamples[presentationIdentity] = ordered
            guard !ordered.isEmpty else {
                sourceMediaStatus = "No selected source samples are available."
                return
            }
            sourceMediaPendingSelectionIndex[presentationIdentity] = 0
            sourceMediaStatus = "Loading admitted SOURCE filmstrip…"
            for (index, sample) in ordered.enumerated() {
                await loadSourceMediaImage(source: source, sample: sample, sampleIndex: index,
                                           scope: key, manifestCommitment: manifestCommitment,
                                           generation: generation, contextID: contextID, settings: settings,
                                           publishStatus: false)
            }
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == presentationIdentity else { return }
            mediaImageCache.select(sourceMediaImageIdentities[presentationIdentity])
            if sourceMediaImageIdentity != nil, sourceMediaSelectionIndex[presentationIdentity] == 0 {
                let sample = ordered[0]
                sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
            } else {
                sourceMediaStatus = "Admitted SOURCE image unavailable at the first sample; select an available sample to retry."
            }
            if sourceMediaNextOffsets[presentationIdentity] != nil {
                sourceMediaStatus += " · first \(ordered.count) ordered SOURCE samples shown; more are available on request."
            }
        } catch {
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID else { return }
            sourceMediaStatus = "Admitted source visual unavailable: \(error.localizedDescription)"
        }
    }

    private func loadSourceMediaImage(source: BridgeSource, sample: MediaSample, sampleIndex: Int,
                                      scope key: SourceKey?,
                                      manifestCommitment: String?,
                                      generation: UInt64, contextID: UUID, settings: BridgeStartupSettings,
                                      publishStatus: Bool = true) async {
        guard let key, generation == sourceMediaRequestGeneration,
              selectedSource?.presentationIdentity == source.presentationIdentity,
              sample.mediaState == .ready, let derivativeID = sample.derivativeID else { return }
        do {
            let scope = MediaScope.source(key)
            let scopeObject = try JSONSerialization.jsonObject(with: JSONEncoder().encode(scope))
            let response = try await mediaExchange("media_image", arguments: [
                "scope": scopeObject, "derivative_id": derivativeID,
            ], settings: settings, as: MediaImagePayload.self)
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard response.status == "OK", response.result?.status == "OK",
                  response.result?.scope == scope, response.result?.sample == sample,
                  let manifestCommitment,
                  response.result?.manifest_commitment_sha256 == manifestCommitment,
                  let encoded = response.result?.image_bytes_base64,
                  let bytes = Data(base64Encoded: encoded), let length = sample.byteLength,
                  Int64(bytes.count) == length, response.result?.image_byte_length == bytes.count else {
                sourceMediaStatus = "Admitted source image unavailable; previous admitted image remains selected."
                return
            }
            let identity = MediaImageRequestIdentity(source: key, sample: sample, generation: generation)
            mediaImageCache.select(identity)
            let decoded = await mediaImageCache.image(
                for: identity, descriptor: MediaImageDescriptor(sample: sample), data: bytes
            )
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            guard decoded != nil else {
                if publishStatus, sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
                    sourceMediaStatus = "Admitted SOURCE image unavailable at PTS \(sample.pts); previous admitted image remains selected."
                }
                return
            }
            sourceMediaSampleImageIdentities[source.presentationIdentity, default: [:]][sample.sampleID] = identity
            if sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
                mediaImageCache.select(identity)
                sourceMediaImageIdentities[source.presentationIdentity] = identity
                sourceMediaSelectionIndex[source.presentationIdentity] = sampleIndex
                sourceMediaPendingSelectionIndex[source.presentationIdentity] = nil
                if publishStatus {
                    sourceMediaStatus = "Admitted source visual · SOURCE_NATIVE_PTS · PTS \(sample.pts) · timebase \(sample.timebaseNum)/\(sample.timebaseDen)"
                }
            }
        } catch {
            guard generation == sourceMediaRequestGeneration, contextID == startupContextID,
                  settings == startupSettings, selectedSource?.presentationIdentity == source.presentationIdentity else { return }
            if publishStatus, sourceMediaPendingSelectionIndex[source.presentationIdentity] == sampleIndex {
                sourceMediaStatus = "Admitted SOURCE image unavailable at PTS \(sample.pts): \(error.localizedDescription)"
            }
        }
    }

    func beginLibraryPreviewRequest(for source: BridgeSource, kind: String = "CONTACT_SHEET") -> LibraryPreviewRequest? {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return nil }
        selectLibrarySource(source)
        return libraryPreviewPresentation.beginRequest(
            for: source.presentationIdentity, startupContextID: startupContextID, kind: kind
        )
    }

    @discardableResult
    func applyLibraryPreviewResponse(
        _ request: LibraryPreviewRequest,
        responseKind: String? = nil,
        responseStreamIndex: Int?,
        metadata: LibraryPreviewMetadata? = nil,
        preview: NSImage?,
        status: String
    ) -> Bool {
        libraryPreviewPresentation.applyResponse(
            request, selectedIdentity: selectedSource?.presentationIdentity,
            startupContextID: startupContextID, responseKind: responseKind,
            responseStreamIndex: responseStreamIndex,
            metadata: metadata, preview: preview, status: status
        )
    }

    func loadLibraryPreview(_ source: BridgeSource, kind: String = "CONTACT_SHEET") {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: isWorking) else { return }
        guard let occurrenceID = source.occurrence_id, source.occurrence_identity_state == "VERIFIED" else {
            selectLibrarySource(source)
            libraryPreviewImage = nil
            libraryPreviewStatus = "A verified occurrence identity is required for this preview."
            return
        }
        guard let request = beginLibraryPreviewRequest(for: source, kind: kind) else { return }
        libraryPreviewPresentation.markLoading(kind: kind)
        isWorking = true
        let settings = startupSettings
        Task {
            do {
                let data = try await Task.detached { [bridge] in
                    return try await bridge.performOnIOWorker {
                        try bridge.run(settings: settings, operation: "cached_preview_identity", arguments: [
                            "occurrence_id": occurrenceID, "preview_kind": kind,
                        ])
                    }
                }.value
                let envelope = try JSONDecoder().decode(BridgeEnvelope.self, from: data)
                let result = envelope.result
                let previewStatus: String
                let metadata = LibraryPreviewMetadata.accepted(
                    envelopeStatus: envelope.status, resultStatus: result?.status,
                    availability: result?.availability, requestedKind: kind,
                    responseKind: result?.preview_kind, streamIndex: result?.stream_index, layout: result?.layout,
                    frameCount: result?.frame_count, offsets: result?.requested_sample_offsets_seconds,
                    timingBasis: result?.timing_basis
                )
                if let metadata,
                   let decodedImage = CachedPreviewByteAdmission.decodedImage(result?.preview_bytes_base64) {
                    previewStatus = "Cached \(kind == "FILMSTRIP" ? "filmstrip" : "contact sheet") · six requested offsets · not native PTS."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: metadata, preview: decodedImage, status: previewStatus
                    )
                } else {
                    previewStatus = "Cached preview unavailable for this revision."
                    applyLibraryPreviewResponse(
                        request, responseKind: result?.preview_kind, responseStreamIndex: result?.stream_index,
                        metadata: nil, preview: nil, status: previewStatus
                    )
                }
            } catch {
                applyLibraryPreviewResponse(
                    request, responseKind: nil, responseStreamIndex: nil,
                    metadata: nil, preview: nil, status: "Cached preview unavailable for this revision."
                )
            }
            isWorking = false
        }
    }

    func stopBridge() {
        clearPlayer()
        leaseHolder.releaseAll()
        accessManager.releaseAll()
        _ = bridge.stop()
    }

    deinit {
        leaseHolder.releaseAll()
        accessManager.releaseAll()
        _ = bridge.stop()
    }
}

@MainActor
private final class VIPAppDelegate: NSObject, NSApplicationDelegate {
    var onTerminate: (() -> Void)?

    func applicationWillTerminate(_ notification: Notification) {
        onTerminate?()
    }
}

@main
struct VIPDesktopApp: App {
    @NSApplicationDelegateAdaptor(VIPAppDelegate.self) private var appDelegate
    @StateObject private var model: DiscoveryModel

    init() {
        let defaults = resolveWorkspacePreferenceDefaults(
            arguments: CommandLine.arguments,
            environment: ProcessInfo.processInfo.environment
        )
        let model = DiscoveryModel(launcherArguments: CommandLine.arguments,
                                   workspacePreferenceDefaults: defaults)
        _model = StateObject(wrappedValue: model)
        appDelegate.onTerminate = { [weak model] in
            model?.stopBridge()
        }
    }

    var body: some Scene {
        WindowGroup("VIP Discovery") {
            if discoveryWorkspace != nil,
               model.startupSettings.workspaceRoot.isEmpty,
               !model.startupSettings.developmentRuntimeOverride {
                PersonalLibraryManagementView(model: model)
            } else {
                DiscoveryView(model: model)
                    .frame(minWidth: WorkspacePresentation.minimumWindowWidth,
                           minHeight: WorkspacePresentation.minimumWindowHeight)
            }
        }
    }
}

struct DiscoveryView: View {
    @ObservedObject var model: DiscoveryModel
    @State private var researchFocusPresentation = ResearchFocusPresentation()
    @State private var shellSession = VIPShellSessionState()

    private var activeSelectionSummary: String {
        if let hit = model.selectedPersonalLocalHit {
            return "VIDEO_WINDOW #\(hit.rank) · \(hit.source_revision_id)"
        }
        if let hit = model.selectedVideoHit {
            return "VIDEO_WINDOW #\(hit.rank) · \(hit.revision_id)"
        }
        if let candidate = model.selectedCandidate {
            return candidate.source_revision_ref ?? candidate.candidate_ref ?? "Selected candidate"
        }
        return "No active selection"
    }

    var body: some View {
        GeometryReader { proxy in
            let widthClass = VIPShellWidthClass.classify(width: Double(proxy.size.width))
            let hasBlockedPrompt = model.reauthorizationPrompt != nil
            let headerConfig = VIPShellHeaderConfiguration(
                widthClass: widthClass,
                statusLabel: hasBlockedPrompt ? "ACCESS BLOCKED" : "LOCAL · EXPORT LOCKED",
                statusTone: hasBlockedPrompt ? .warning : .info,
                isEvidenceOpen: shellSession.evidenceDrawerOpen
            )
            let footerState = shellSession.footerState(
                environmentProvenance: "LOCAL · \(model.section.navigationTitle.uppercased())",
                processStatus: model.status
            )
            VStack(spacing: 0) {
                VIPShellHeaderBar(
                    configuration: headerConfig,
                    onToggleEvidence: { shellSession.toggleEvidenceDrawer() },
                    tabs: {
                        ForEach(WorkspaceSection.allCases) { section in
                            VIPNavigationTab(
                                title: section.navigationTitle,
                                isActive: model.section == section,
                                isDisabled: !WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking),
                                action: { model.navigate(to: section) }
                            )
                        }
                    },
                    contextMeta: {
                        if widthClass == .wide {
                            Text(activeSelectionSummary)
                                .font(VIPTypographyScale.cardMetadata.font)
                                .foregroundStyle(VIPThemeColors.secondaryText.color)
                                .lineLimit(1)
                        }
                    }
                )
                Divider()
                if let prompt = model.reauthorizationPrompt {
                    reauthorizationBanner(prompt)
                    Divider()
                }
                VIPEvidenceDrawerOverlay(
                    isOpen: shellSession.evidenceDrawerOpen,
                    onDismiss: { shellSession.evidenceDrawerOpen = false },
                    content: {
                        sectionContent
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                    },
                    drawer: {
                        VIPEvidenceDrawerPanel(
                            environmentLabel: model.configuredWorkspaceReleaseLabel,
                            statusSummary: model.status,
                            activeSelectionLabel: activeSelectionSummary,
                            onClose: { shellSession.evidenceDrawerOpen = false }
                        )
                    }
                )
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .safeAreaInset(edge: .bottom) {
                    VIPShellStatusFooter(
                        widthClass: widthClass,
                        footer: footerState,
                        isWorking: model.isWorking
                    )
                }
            }
        }
        .onChange(of: model.section) { _, section in
            enter(section)
        }
        .preferredColorScheme(model.workspacePresentation.appearance.colorScheme)
    }

    private func reauthorizationBanner(_ prompt: ReauthorizationPrompt) -> some View {
        HStack(spacing: 12) {
            VIPStatusPill(label: "SOURCE ACCESS BLOCKED", tone: .warning)
            Text(prompt.message)
                .font(VIPTypographyScale.cardMetadata.font)
                .foregroundStyle(VIPThemeColors.primaryText.color)
            Spacer()
            Button("Reauthorize…") {
                model.reauthorizeSlot(prompt.slot)
            }
            .controlSize(.small)
            .disabled(model.isReauthorizing)
            .accessibilityLabel("Reauthorize \(prompt.slot.displayName)")
            .accessibilityHint("Opens a folder picker to restore access.")
            Button("Dismiss") {
                model.dismissCurrentReauthorizationPrompt()
            }
            .controlSize(.small)
            .disabled(model.isReauthorizing)
            .accessibilityLabel("Dismiss reauthorization prompt for \(prompt.slot.displayName)")
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 8)
        .background(VIPThemeColors.warningSurface.color)
    }

    @ViewBuilder
    private var sectionContent: some View {
        switch model.section {
        case .search: searchWorkspace
        case .library: LibraryWorkspaceView(model: model)
        case .collections: CollectionsWorkspaceView(model: model)
        case .indexManager: IndexManagerWorkspaceView(model: model)
        case .settings:
            ScrollView {
                settingsForm
                    .frame(maxWidth: 760, alignment: .leading)
                    .padding(24)
            }
        }
    }

    private func enter(_ section: WorkspaceSection) {
        guard WorkspaceInteractionPolicy.canChangeIdentity(isWorking: model.isWorking) else { return }
        model.clearPlayer()
        switch section.entryAction {
        case .none: break
        case .loadLibrary: model.loadLibraryCatalog()
        case .loadCollections: model.loadCollections()
        case .loadIndexStatus: model.loadIndexManager()
        }
    }

    private var settingsForm: some View {
        VStack(alignment: .leading, spacing: 10) {
            Divider()
            Text("Trusted local configuration").font(.caption.weight(.semibold))
            LabeledContent("Runtime release", value: model.configuredWorkspaceReleaseLabel)
            HStack(spacing: 8) {
                Button("Choose Workspace Folder…") { model.chooseWorkspaceFolder() }
                Button("Choose Manifest File…") { model.chooseManifestFile() }
                Button("Choose Index Folder…") { model.chooseIndexFolder() }
                Button("Grant Source Media Folder…") { model.chooseSourceDirectory() }
                Button("Choose Python Environment…") { model.choosePythonRuntime() }
            }
            .controlSize(.small)
            Text("The active release and existing local Python environment are checked before each bridge launch.")
                .font(.caption2).foregroundStyle(.secondary)
            TextField("Manifest path", text: $model.manifestPath).textFieldStyle(.roundedBorder)
            TextField("Index root", text: $model.indexRoot).textFieldStyle(.roundedBorder)
            TextField("Synthetic profile (optional)", text: $model.modelProfilePath).textFieldStyle(.roundedBorder)
            TextField(
                "Source manifests (comma-separated, optional)",
                text: Binding(
                    get: { model.sourceManifestPaths.joined(separator: ", ") },
                    set: { raw in
                        model.sourceManifestPaths = raw
                            .split(separator: ",")
                            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
                            .filter { !$0.isEmpty }
                    }
                )
            ).textFieldStyle(.roundedBorder)
            TextField("Expected attestation SHA-256 (optional)", text: $model.expectedAttestationSHA256).textFieldStyle(.roundedBorder)
            TextField("Allowed inventory root (optional)", text: $model.allowedInventoryRoot).textFieldStyle(.roundedBorder)
            Toggle("Attribute verified occurrences", isOn: $model.attributeVerifiedOccurrences)
                .font(.caption)
            TextField("Hybrid trust config (optional)", text: $model.hybridConfigPath).textFieldStyle(.roundedBorder)
            TextField("Video config (optional)", text: $model.videoConfigPath).textFieldStyle(.roundedBorder)
            Toggle("Select supervised local V2 serving", isOn: $model.localV2Selected)
                .font(.caption)
            TextField("Local V2 startup config path", text: $model.localV2ConfigPath).textFieldStyle(.roundedBorder)
            TextField("Expected local V2 config SHA-256", text: $model.expectedLocalV2ConfigSHA256).textFieldStyle(.roundedBorder)
            Text("Requests cannot replace these startup paths.")
                .font(.caption2).foregroundStyle(.secondary)
            DesktopSettingsFileControls(model: model)
        }
        .disabled(model.isWorking)
    }

    private var searchWorkspace: some View {
        VStack(spacing: 0) {
            HStack(spacing: 12) {
                Picker("Discover mode", selection: $model.discoverSearchMode) {
                    ForEach(DiscoverSearchMode.allCases) { mode in
                        Text(mode.rawValue).tag(mode)
                    }
                }
                .pickerStyle(.segmented)
                .frame(maxWidth: 270)
                .disabled(model.isWorking)
                if model.discoverSearchMode == .workspace {
                    Picker("Retrieval mode", selection: $model.retrievalMode) {
                        ForEach(RetrievalMode.allCases) { mode in
                            Text(mode.rawValue).tag(mode)
                        }
                    }
                    .pickerStyle(.segmented)
                    .frame(maxWidth: 240)
                    .disabled(model.isWorking)
                    TextField("Search synthetic archive", text: $model.query)
                        .textFieldStyle(.roundedBorder).onSubmit(model.search)
                    Button("Search", systemImage: "magnifyingglass", action: model.search)
                        .disabled(model.isWorking || model.query.isEmpty)
                } else {
                    TextField("Describe a moment", text: $model.personalLocalQuery)
                        .textFieldStyle(.roundedBorder)
                        .onSubmit { Task { await model.searchPersonalLocal() } }
                        .disabled(model.isWorking)
                    Stepper("Top \(model.personalLocalTopK)", value: $model.personalLocalTopK, in: 1...100)
                        .fixedSize()
                        .disabled(model.isWorking)
                    Button("Search", systemImage: "magnifyingglass") {
                        Task { await model.searchPersonalLocal() }
                    }
                    .disabled(model.isWorking || model.personalLocalQuery.isEmpty)
                }
            }
            .padding(18)
            if model.discoverSearchMode == .workspace {
                HybridMetadataBanner(
                    representationKind: model.activeRepresentationKind,
                    lexicalState: model.retrievalMode == .hybrid ? model.hybridLexicalState : nil,
                    terminology: model.retrievalMode == .hybrid ? model.hybridTerminology : nil
                )
                if let resultOriginLabel = model.resultOriginLabel {
                    Text(resultOriginLabel)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal, 18)
                        .accessibilityLabel(resultOriginLabel)
                }
            } else {
                Text(model.personalLocalStatus)
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 18)
            }
            HStack {
                WorkspacePresentationControls(presentation: $model.workspacePresentation)
                if model.workspacePresentation.layout == .research {
                    ResearchFocusControl(isRequested: $researchFocusPresentation.isRequested)
                        .padding(.trailing, 18)
                }
            }
            Divider()
            ResearchFocusContainer(
                content: researchFocusPresentation.content(
                    section: model.section,
                    layout: model.workspacePresentation.layout,
                    hasSelection: model.discoverSearchMode == .personalLocal
                        ? model.selectedPersonalLocalHit != nil
                        : model.retrievalMode == .video
                            ? model.selectedVideoHit != nil
                            : model.selectedCandidate != nil
                ),
                standard: {
                    AdaptiveWorkspaceSplit(presentation: model.workspacePresentation) {
                        if model.discoverSearchMode == .personalLocal {
                            WorkspaceItems(
                                items: model.personalLocalHits,
                                display: model.workspacePresentation.display,
                                card: { personalLocalHitPresentation($0) },
                                row: { personalLocalHitPresentation($0) }
                            )
                        } else if model.retrievalMode == .video {
                            WorkspaceItems(
                                items: model.videoHits,
                                display: model.workspacePresentation.display,
                                card: { hitPresentation($0) },
                                row: { hitPresentation($0) }
                            )
                        } else {
                            WorkspaceItems(
                                items: model.candidates,
                                display: model.workspacePresentation.display,
                                card: { candidatePresentation($0) },
                                row: { candidatePresentation($0) }
                            )
                        }
                    } inspection: {
                        if model.discoverSearchMode == .personalLocal {
                            if let hit = model.selectedPersonalLocalHit {
                                personalLocalDetailPanel(hit)
                            } else {
                                ContentUnavailableView("Select a Personal Local result", systemImage: "film", description: Text("Source-attributed VIDEO_WINDOW evidence appears here."))
                            }
                        } else if model.retrievalMode == .video {
                            if let hit = model.selectedVideoHit {
                                VideoHitDetailPanel(
                                    hit: hit,
                                    previewImage: model.videoHitPreviewImage(for: hit),
                                    previewStatusText: model.videoHitPreviewStatus(for: hit),
                                    playbackStatus: model.previewStatus,
                                    player: model.player,
                                    playerIsOwned: model.ownsPlayer(for: .candidate("video-hit:\(hit.id)")),
                                    isWorking: model.isWorking,
                                    hasSelectedCollection: model.selectedCollection != nil,
                                    canSaveWindow: model.canSaveActualPilotVideoHit(hit),
                                    onLoadPreview: { kind in model.loadVideoHitPreview(for: hit, kind: kind, userInitiated: true) },
                                    onSaveWindow: { model.saveActualPilotVideoHit(hit) },
                                    onPlay: { model.playVideoHitOriginalSource(hit) }
                                )
                            } else {
                                ContentUnavailableView("Select a VIDEO_WINDOW hit", systemImage: "film", description: Text("Ordered-video hits are matched candidate windows."))
                            }
                        } else {
                            detailPanel
                        }
                    }
                    },
                detail: {
                    if model.discoverSearchMode == .personalLocal {
                        if let hit = model.selectedPersonalLocalHit {
                            personalLocalDetailPanel(hit, focusControls: true)
                        } else {
                            ContentUnavailableView("No selection", systemImage: "scope", description: Text("Select a Personal Local result to inspect source evidence."))
                        }
                    } else if model.retrievalMode == .video {
                        if let hit = model.selectedVideoHit {
                            VideoHitDetailPanel(
                                hit: hit,
                                previewImage: model.videoHitPreviewImage(for: hit),
                                previewStatusText: model.videoHitPreviewStatus(for: hit),
                                playbackStatus: model.previewStatus,
                                player: model.player,
                                playerIsOwned: model.ownsPlayer(for: .candidate("video-hit:\(hit.id)")),
                                isWorking: model.isWorking,
                                hasSelectedCollection: model.selectedCollection != nil,
                                canSaveWindow: model.canSaveActualPilotVideoHit(hit),
                                onLoadPreview: { kind in model.loadVideoHitPreview(for: hit, kind: kind, userInitiated: true) },
                                onSaveWindow: { model.saveActualPilotVideoHit(hit) },
                                onPlay: { model.playVideoHitOriginalSource(hit) }
                            )
                        } else {
                            ContentUnavailableView("No selection", systemImage: "scope", description: Text("Select a VIDEO_WINDOW hit to focus its details."))
                        }
                    } else {
                        detailPanel
                    }
                }
            )
            .onExitCommand {
                if researchFocusPresentation.isRequested { researchFocusPresentation.isRequested = false }
            }
        }
    }

    private func personalLocalHitPresentation(_ hit: PersonalLocalSearchHit) -> PersonalLocalHitPresentation {
        PersonalLocalHitPresentation(
            hit: hit,
            display: model.workspacePresentation.display,
            image: model.personalLocalCardImage(for: hit),
            isSelected: model.selectedPersonalLocalHit?.id == hit.id,
            isWorking: model.isWorking,
            onSelect: { model.selectPersonalLocalHit(hit) }
        )
    }

    @ViewBuilder private func personalLocalDetailPanel(_ hit: PersonalLocalSearchHit, focusControls: Bool = false) -> some View {
        PersonalLocalHitDetailPanel(
            hit: hit,
            selectedImage: model.selectedPersonalLocalImage(for: hit),
            samples: model.personalLocalMediaSamples[hit.id]?.filter { $0.profile == "SELECTED" } ?? [],
            selectedSampleIndex: model.personalLocalMediaSelectionIndex[hit.id] ?? 0,
            onSelectSample: { model.selectPersonalLocalSample($0, for: hit) },
            playbackStatus: model.previewStatus,
            player: model.player,
            playerIsOwned: model.ownsPlayer(for: .candidate("personal-local:\(hit.id)")),
            isWorking: model.isWorking,
            hasSelectedCollection: model.selectedCollection != nil,
            canSaveWindow: model.canSavePersonalLocalWindow(hit),
            onSaveWindow: { model.savePersonalLocalWindow(hit) },
            onPlay: { Task { await model.playPersonalLocalSource(for: hit) } }
        )
        .onMoveCommand { direction in
            guard focusControls, !model.isWorking,
                  let samples = model.personalLocalMediaSamples[hit.id]?.filter({ $0.profile == "SELECTED" }),
                  !samples.isEmpty else { return }
            let current = model.personalLocalMediaSelectionIndex[hit.id] ?? 0
            switch direction {
            case .left:
                if let next = ResearchFocusPresentation.steppedSampleIndex(current: current, delta: -1, count: samples.count) {
                    model.selectPersonalLocalSample(next, for: hit)
                }
            case .right:
                if let next = ResearchFocusPresentation.steppedSampleIndex(current: current, delta: 1, count: samples.count) {
                    model.selectPersonalLocalSample(next, for: hit)
                }
            default: break
            }
        }
    }

    private func candidatePresentation(_ item: BridgeCandidate) -> CandidatePresentation {
        CandidatePresentation(
            candidate: item,
            isSelected: model.selectedCandidate?.id == item.id,
            display: model.workspacePresentation.display,
            isWorking: model.isWorking,
            onSelect: { model.select(item) }
        )
    }

    private func hitPresentation(_ hit: BridgeVideoHit) -> VideoHitPresentation {
        VideoHitPresentation(
            hit: hit,
            isSelected: model.selectedVideoHit?.id == hit.id,
            isWorking: model.isWorking,
            preview: model.videoHitPreviewImage(for: hit),
            onSelect: { model.selectVideoHit(hit) }
        )
    }

    @ViewBuilder private var detailPanel: some View {
        if let item = model.selectedCandidate {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    Label(item.candidate_type ?? "POINT", systemImage: "viewfinder")
                        .font(.title3.weight(.semibold))
                if let image = model.cachedPreviewImage {
                    Image(nsImage: image)
                        .resizable()
                        .scaledToFit()
                        .frame(maxWidth: 480, maxHeight: 240)
                        .accessibilityLabel("Cached visual preview; requested visual offsets are not native media timing")
                }
                    LabeledContent("Match score", value: item.score.map { String(format: "%.3f", $0) } ?? "Not observed")
                    if let channel = item.channelSummary {
                        LabeledContent("Channel evidence", value: channel)
                    }
                    if let exact = item.exact_term_matches, !exact.isEmpty {
                        LabeledContent("Exact terms", value: exact.joined(separator: ", "))
                    }
                    LabeledContent("Source timing", value: timing(item))
                    LabeledContent("Stream", value: item.selected_stream_index.map(String.init) ?? "Unverified")
                    LabeledContent("Occurrence", value: item.occurrence_identity_state ?? "Not observed")
                    LabeledContent("Indexed thumbnail", value: item.preview_availability ?? "Not observed")
                    if item.interval_availability == "AVAILABLE" {
                        LabeledContent("Interval", value: interval(item))
                        LabeledContent("Interval evidence", value: item.interval_provenance ?? "Not observed")
                    } else {
                        Label("Interval evidence unavailable", systemImage: "clock.badge.questionmark")
                            .foregroundStyle(.secondary)
                    }
                    let canInspectByRef = !(item.candidate_ref ?? "").isEmpty
                    let canInspectByIdentity = item.hasVerifiedSourceIdentity
                    let canPlayOrPreview = canInspectByRef || canInspectByIdentity
                    Button("Play original source", action: model.playPreview)
                        .disabled(model.isWorking || !canPlayOrPreview)
                    if model.selectedCollection != nil {
                        Button("Save to \(model.selectedCollection!.title)", systemImage: "bookmark") {
                            model.saveCurrentCandidate()
                        }
                        .disabled(model.isWorking || !model.canSaveCurrentCandidate(item))
                    }
                    Button("Load cached contact sheet") { model.loadCachedPreview(kind: "CONTACT_SHEET") }
                        .disabled(model.isWorking || !canPlayOrPreview)
                    Button("Load cached filmstrip") { model.loadCachedPreview(kind: "FILMSTRIP") }
                        .disabled(model.isWorking || !canPlayOrPreview)
                    Text(model.cachedPreviewStatus)
                        .font(.caption).foregroundStyle(.secondary)
                    if model.ownsPlayer(for: .candidate(item.playbackOwnerID)) {
                        if let player = model.player {
                            NativePlayerView(player: player).frame(minHeight: 220)
                        }
                        Text(model.previewStatus).font(.caption).foregroundStyle(.secondary)
                    } else if canPlayOrPreview {
                        Text(model.previewStatus == "Preview not requested." ? "Playback not requested for this result." : model.previewStatus)
                            .font(.caption).foregroundStyle(.secondary)
                    } else {
                        Text("Playback not requested for this result.")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    HStack {
                        Button("Similar moments") { model.similar(mode: "moment") }
                        Button("Similar videos") { model.similar(mode: "video") }
                    }
                    .disabled(model.isWorking || !canInspectByRef)
                    if !canInspectByRef && canInspectByIdentity {
                        Text("Collection save and similarity require a session candidate reference.")
                            .font(.caption2).foregroundStyle(.secondary)
                    }
                }
                .padding(24)
            }
        } else {
            ContentUnavailableView("Select a search result", systemImage: "rectangle.stack", description: Text("Candidate details stay in the live local bridge context."))
        }
    }

    private func timing(_ item: BridgeCandidate) -> String {
        guard let pts = item.source_sample_pts,
              let n = item.source_timebase_num, let d = item.source_timebase_den else { return "Unavailable" }
        return "PTS \(pts) · \(n)/\(d) s"
    }

    private func interval(_ item: BridgeCandidate) -> String {
        guard let start = item.interval_start_pts, let end = item.interval_end_pts_exclusive,
              let n = item.interval_timebase_num, let d = item.interval_timebase_den else { return "Unavailable" }
        return "\(start)–\(end) PTS · \(n)/\(d) s"
    }
}

struct CandidateRow: View {
    let candidate: BridgeCandidate
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(candidate.candidate_type ?? "POINT").font(.caption.weight(.semibold))
                Spacer()
                Text(candidate.score.map { String(format: "%.3f", $0) } ?? "")
                    .monospacedDigit().foregroundStyle(.secondary)
            }
            Text("Revision \(candidate.source_revision_ref ?? "unavailable")")
                .font(.subheadline)
            Text("PTS \(candidate.source_sample_pts.map(String.init) ?? "—") · \(candidate.preview_availability ?? "preview not observed")")
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(.vertical, 5)
        .accessibilityElement(children: .combine)
    }
}


struct NativePlayerView: NSViewRepresentable {
    let player: AVPlayer

    func makeNSView(context: Context) -> AVPlayerView {
        let view = AVPlayerView()
        view.controlsStyle = .inline
        view.player = player
        return view
    }

    func updateNSView(_ view: AVPlayerView, context: Context) {
        if view.player !== player { view.player = player }
    }
}

struct DesktopSettingsFileControls: View {
    @ObservedObject var model: DiscoveryModel

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                Button("Save Settings") { model.saveDesktopSettings() }
                Button("Open Settings File in Finder") { model.revealDesktopSettings() }
                Button("Reload File") { model.reloadDesktopSettings() }
                Button("Clear Saved File") { model.clearDesktopSettings() }
            }
            .controlSize(.small)
            .disabled(model.isWorking)
            if model.hasUnsavedPresentationChanges {
                Text("Unsaved appearance or layout changes differ from settings.json. Choose Save Settings to persist them, or Reload File to restore the saved file.")
                    .font(.caption2).foregroundStyle(.orange)
            }
            Text("Save to keep this appearance and any configured paths in JSON. The saved file takes precedence on restart or Reload. Folder access stays separate.")
                .font(.caption2).foregroundStyle(.secondary)
            Text(model.settingsFileStatus)
                .font(.caption2).foregroundStyle(.secondary)
        }
    }
}
