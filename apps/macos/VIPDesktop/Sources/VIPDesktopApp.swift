import SwiftUI
import AVKit
import AppKit
import Foundation
import CryptoKit
import CoreFoundation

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
