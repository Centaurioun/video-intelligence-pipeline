import Foundation

extension DiscoveryModel {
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
                    proof: (requestID, querySHA256)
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
        operationID: UUID, proof: (requestID: String, querySHA256: String)
    ) {
        let (requestID, querySHA256) = proof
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
}
