import AppKit

let app = NSApplication.shared
app.setActivationPolicy(.accessory)

let toolEnvironment: [String: String] = [
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
    "HOME": NSHomeDirectory(),
    "USER": NSUserName(),
]

func activateApp() {
    NSApp.activate(ignoringOtherApps: true)
}

func infoString(_ key: String) -> String? {
    guard let value = Bundle.main.object(forInfoDictionaryKey: key) as? String else {
        return nil
    }
    let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
    return trimmed.isEmpty ? nil : trimmed
}

func revealLog(at logURL: URL) {
    let target = FileManager.default.fileExists(atPath: logURL.path)
        ? logURL
        : logURL.deletingLastPathComponent()
    NSWorkspace.shared.activateFileViewerSelecting([target])
}

func showFailureAlert(title: String, detail: String, logURL: URL?) {
    activateApp()
    let alert = NSAlert()
    alert.alertStyle = .critical
    alert.messageText = title
    if let logURL {
        alert.informativeText = "\(detail)\n\nLog file:\n\(logURL.path)"
        alert.addButton(withTitle: "OK")
        alert.addButton(withTitle: "Reveal Log")
    } else {
        alert.informativeText = detail
        alert.addButton(withTitle: "OK")
    }
    if alert.runModal() == .alertSecondButtonReturn, let logURL {
        revealLog(at: logURL)
    }
}

func hasMediaTools() -> Bool {
    guard let script = Bundle.main.url(forResource: "dependencies", withExtension: "sh") else {
        return false
    }
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/bin/bash")
    process.arguments = [script.path, "--media-check"]
    process.environment = toolEnvironment
    process.standardInput = FileHandle.nullDevice
    process.standardOutput = FileHandle.nullDevice
    process.standardError = FileHandle.nullDevice
    do {
        try process.run()
    } catch {
        return false
    }
    process.waitUntilExit()
    return process.terminationStatus == 0
}

func openInstallLog(supportDirectory: URL?) -> (URL, FileHandle?) {
    var candidates: [URL] = []
    if let supportDirectory {
        try? FileManager.default.createDirectory(at: supportDirectory, withIntermediateDirectories: true)
        candidates.append(supportDirectory.appendingPathComponent("media-install.log"))
    }
    candidates.append(FileManager.default.temporaryDirectory.appendingPathComponent("vip-media-install.log"))

    for url in candidates {
        if FileManager.default.createFile(atPath: url.path, contents: nil, attributes: [.posixPermissions: 0o600]),
           let handle = try? FileHandle(forWritingTo: url) {
            return (url, handle)
        }
    }
    return (candidates[0], nil)
}

func makeProgressPanel(logFileName: String) -> (NSPanel, NSProgressIndicator) {
    let panel = NSPanel(
        contentRect: NSRect(x: 0, y: 0, width: 390, height: 112),
        styleMask: [.titled],
        backing: .buffered,
        defer: false
    )
    panel.title = "VIP Discovery"
    panel.isFloatingPanel = true
    panel.level = .floating
    panel.hidesOnDeactivate = false
    panel.isReleasedWhenClosed = false

    let indicator = NSProgressIndicator()
    indicator.style = .spinning
    indicator.isIndeterminate = true
    indicator.controlSize = .regular
    indicator.translatesAutoresizingMaskIntoConstraints = false

    let titleLabel = NSTextField(labelWithString: "Installing FFmpeg and FFprobe via Homebrew...")
    titleLabel.font = NSFont.systemFont(ofSize: NSFont.systemFontSize, weight: .semibold)
    titleLabel.lineBreakMode = .byWordWrapping
    titleLabel.maximumNumberOfLines = 2
    titleLabel.translatesAutoresizingMaskIntoConstraints = false

    let detailLabel = NSTextField(labelWithString: "This may take a few minutes. Output is saved to \(logFileName).")
    detailLabel.font = NSFont.systemFont(ofSize: NSFont.smallSystemFontSize)
    detailLabel.textColor = .secondaryLabelColor
    detailLabel.lineBreakMode = .byWordWrapping
    detailLabel.maximumNumberOfLines = 2
    detailLabel.translatesAutoresizingMaskIntoConstraints = false

    if let contentView = panel.contentView {
        contentView.addSubview(indicator)
        contentView.addSubview(titleLabel)
        contentView.addSubview(detailLabel)

        NSLayoutConstraint.activate([
            indicator.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 20),
            indicator.centerYAnchor.constraint(equalTo: contentView.centerYAnchor),
            indicator.widthAnchor.constraint(equalToConstant: 32),
            indicator.heightAnchor.constraint(equalToConstant: 32),

            titleLabel.leadingAnchor.constraint(equalTo: indicator.trailingAnchor, constant: 14),
            titleLabel.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -20),
            titleLabel.topAnchor.constraint(equalTo: contentView.topAnchor, constant: 24),

            detailLabel.leadingAnchor.constraint(equalTo: titleLabel.leadingAnchor),
            detailLabel.trailingAnchor.constraint(equalTo: titleLabel.trailingAnchor),
            detailLabel.topAnchor.constraint(equalTo: titleLabel.bottomAnchor, constant: 6),
        ])
    }

    panel.center()
    return (panel, indicator)
}

enum InstallResult {
    case succeeded
    case missingScript
    case launchError(String, URL)
    case failed(Int32, URL)
}

func runMediaInstall(supportDirectory: URL?) -> InstallResult {
    guard let script = Bundle.main.url(forResource: "dependencies", withExtension: "sh") else {
        return .missingScript
    }

    let (logURL, logHandle) = openInstallLog(supportDirectory: supportDirectory)
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/bin/bash")
    process.arguments = [script.path, "--media-install"]
    process.environment = toolEnvironment
    process.standardInput = FileHandle.nullDevice
    if let logHandle {
        process.standardOutput = logHandle
        process.standardError = logHandle
    } else {
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
    }

    let (panel, indicator) = makeProgressPanel(logFileName: logURL.lastPathComponent)
    process.terminationHandler = { finishedProcess in
        let status = Int(finishedProcess.terminationStatus)
        DispatchQueue.main.async {
            NSApp.stopModal(withCode: NSApplication.ModalResponse(rawValue: status))
            if let wakeEvent = NSEvent.otherEvent(
                with: .applicationDefined,
                location: .zero,
                modifierFlags: [],
                timestamp: 0,
                windowNumber: 0,
                context: nil,
                subtype: 0,
                data1: 0,
                data2: 0
            ) {
                NSApp.postEvent(wakeEvent, atStart: true)
            }
        }
    }

    activateApp()
    indicator.startAnimation(nil)

    do {
        try process.run()
    } catch {
        indicator.stopAnimation(nil)
        panel.close()
        try? logHandle?.close()
        return .launchError(error.localizedDescription, logURL)
    }

    let modalResponse = NSApp.runModal(for: panel)
    indicator.stopAnimation(nil)
    panel.orderOut(nil)
    panel.close()
    try? logHandle?.close()

    let exitStatus = Int32(modalResponse.rawValue)
    return exitStatus == 0 ? .succeeded : .failed(exitStatus, logURL)
}

let supportDirectory = infoString("VIPSupport").map { URL(fileURLWithPath: $0, isDirectory: true) }

if !hasMediaTools() {
    activateApp()
    let confirm = NSAlert()
    confirm.alertStyle = .informational
    confirm.messageText = "FFmpeg or FFprobe Not Found"
    confirm.informativeText = "VIP Discovery requires FFmpeg and FFprobe. Download and install them with Homebrew? This requires an internet connection."
    confirm.addButton(withTitle: "Install")
    confirm.addButton(withTitle: "Cancel")
    guard confirm.runModal() == .alertFirstButtonReturn else { exit(0) }

    switch runMediaInstall(supportDirectory: supportDirectory) {
    case .succeeded:
        break
    case .missingScript:
        showFailureAlert(
            title: "FFmpeg Installation Failed",
            detail: "The bundled dependencies.sh script is missing. Reinstall VIP Discovery using install-local.sh.",
            logURL: nil
        )
        exit(1)
    case .launchError(let message, let logURL):
        showFailureAlert(
            title: "FFmpeg Installation Failed",
            detail: "Could not start the FFmpeg installer (\(message)). Check Homebrew and your internet connection, then try again.",
            logURL: logURL
        )
        exit(1)
    case .failed(let status, let logURL):
        showFailureAlert(
            title: "FFmpeg Installation Failed",
            detail: "The installer exited with status \(status). Check Homebrew and your internet connection, then reopen VIP Discovery.",
            logURL: logURL
        )
        exit(1)
    }
}

let missingKeys = ["VIPSupport", "VIPInterpreter"].filter { infoString($0) == nil }
guard let supportPath = infoString("VIPSupport"),
      let interpreterPath = infoString("VIPInterpreter"),
      missingKeys.isEmpty else {
    showFailureAlert(
        title: "VIP Discovery Configuration Error",
        detail: "The launcher bundle is missing required Info.plist keys (\(missingKeys.joined(separator: ", "))). Reinstall VIP Discovery using install-local.sh.",
        logURL: nil
    )
    exit(1)
}

let root = URL(fileURLWithPath: supportPath, isDirectory: true)
let sessionLogURL = root.appendingPathComponent("session.log")
let task = Process()
task.executableURL = URL(fileURLWithPath: interpreterPath)
task.arguments = ["-IB", root.appendingPathComponent("launch.py").path]

do {
    try task.run()
    task.waitUntilExit()
    if task.terminationStatus != 0 {
        showFailureAlert(
            title: "VIP Discovery Could Not Start",
            detail: "The launcher exited with status \(task.terminationStatus). Check the installed runtime and model service, close any other Discovery Sandbox window, and try again.",
            logURL: sessionLogURL
        )
        exit(1)
    }
} catch {
    showFailureAlert(
        title: "VIP Discovery Could Not Start",
        detail: "Could not start the VIP Discovery runtime (\(error.localizedDescription)). Check the installed runtime and model service, close any other Discovery Sandbox window, and try again.",
        logURL: sessionLogURL
    )
    exit(1)
}
