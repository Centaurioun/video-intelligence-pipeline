import Foundation
import AppKit

extension DiscoveryModel {
    func saveDesktopSettings() {
        updateDesktopSettings(saving: true)
    }

    func reloadDesktopSettings() {
        loadDesktopSettings(showStatus: true)
    }

    func clearDesktopSettings() {
        updateDesktopSettings(saving: false)
    }

    private func updateDesktopSettings(saving: Bool) {
        guard let desktopSettingsStore else {
            settingsFileStatus = "Application settings are disabled for isolated or ephemeral preference runs."
            return
        }
        do {
            if saving {
                try desktopSettingsStore.save(currentDesktopSettingsDocument)
                savedDesktopPresentation = workspacePresentation
            } else {
                try desktopSettingsStore.clear()
                savedDesktopPresentation = nil
            }
            workspacePreferenceStore.save(workspacePresentation)
            settingsFileStatus = saving
                ? "Saved. Restart the app to load this file automatically."
                : "Saved settings cleared. Current values are unchanged."
        } catch {
            let action = saving ? "save" : "clear"
            settingsFileStatus = "Could not \(action) settings: \(error.localizedDescription)"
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

    private func applyStartupPaths(_ settings: DesktopSettingsDocument) {
        func preferred<Value: Collection>(_ override: Value?, fallback: Value) -> Value {
            guard let override, !override.isEmpty else { return fallback }
            return override
        }
        let overrides = coreStartupOverrides
        manifestPath = preferred(overrides?.manifestPath, fallback: settings.manifestPath)
        indexRoot = preferred(overrides?.indexRoot, fallback: settings.indexRoot)
        modelProfilePath = preferred(overrides?.modelProfilePath, fallback: settings.modelProfilePath)
        sourceManifestPaths = preferred(overrides?.sourceManifestPaths, fallback: settings.sourceManifestPaths)
        expectedAttestationSHA256 = preferred(overrides?.expectedAttestationSHA256, fallback: settings.expectedAttestationSHA256)
        allowedInventoryRoot = preferred(overrides?.allowedInventoryRoot, fallback: settings.allowedInventoryRoot)
        attributeVerifiedOccurrences = overrides?.attributeVerifiedOccurrences ?? settings.attributeVerifiedOccurrences
        hybridConfigPath = preferred(overrides?.hybridConfigPath, fallback: settings.hybridConfigPath)
        videoConfigPath = preferred(overrides?.videoConfigPath, fallback: settings.videoConfigPath)
    }

    func loadDesktopSettings(showStatus: Bool) {
        func reportAbsence(_ message: String) {
            if showStatus { settingsFileStatus = message }
        }
        guard let desktopSettingsStore else {
            reportAbsence("Application settings are disabled for isolated or ephemeral preference runs.")
            return
        }
        do {
            guard let settings = try desktopSettingsStore.load() else {
                savedDesktopPresentation = nil
                reportAbsence("No saved settings file exists yet.")
                return
            }
            savedDesktopPresentation = settings.presentation?.presentation
            if let savedDesktopPresentation { applySavedPresentation(savedDesktopPresentation) }
            applyStartupPaths(settings)
            settingsFileStatus = "Loaded editable settings from the application support file. File paths do not grant access or activate model serving."
        } catch {
            settingsFileStatus = "Saved settings could not be loaded: \(error.localizedDescription)"
        }
    }
}
