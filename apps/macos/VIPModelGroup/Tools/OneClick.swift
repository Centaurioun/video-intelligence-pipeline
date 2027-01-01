import AppKit
import Darwin
import Foundation

// MARK: - Centralized Localization-Ready Copy

private enum LauncherStrings {
    static let missingMediaTitle = NSLocalizedString(
        "FFmpeg or FFprobe Not Found",
        comment: "Alert title when ffmpeg or ffprobe is missing"
    )
    static let missingMediaMessage = NSLocalizedString(
        "VIP Discovery requires FFmpeg and FFprobe. Install them now using Homebrew? An internet connection is required.",
        comment: "Alert body asking whether to install FFmpeg and FFprobe via Homebrew"
    )
    static let installButton = NSLocalizedString(
        "Install",
        comment: "Primary button to start Homebrew installation"
    )
    static let cancelButton = NSLocalizedString(
        "Cancel",
        comment: "Secondary button to cancel installation or exit launcher"
    )
    static let closeButton = NSLocalizedString(
        "Close",
        comment: "Dismiss button on error alerts"
    )
    static let revealLogButton = NSLocalizedString(
        "Reveal Log",
        comment: "Button to open Finder and select the relevant log file"
    )

    static let progressWindowTitle = NSLocalizedString(
        "Installing Media Tools",
        comment: "Window title for the FFmpeg Homebrew install progress panel"
    )
    static let progressInitialStatus = NSLocalizedString(
        "Installing FFmpeg and FFprobe with Homebrew...",
        comment: "Initial status text shown while dependencies.sh --media-install runs"
    )
    static let progressCancellingStatus = NSLocalizedString(
        "Cancelling installation...",
        comment: "Status text shown after the user clicks Cancel"
    )

    static let installFailedTitle = NSLocalizedString(
        "FFmpeg Installation Failed",
        comment: "Alert title when dependencies.sh --media-install fails"
    )
    static func installFailedMessage(reason: String, excerpt: String, logPath: String) -> String {
        let header = NSLocalizedString(
            "Could not install FFmpeg and FFprobe with Homebrew. Check that Homebrew is installed and your internet connection is active, then reopen VIP Discovery.",
            comment: "Guidance shown when FFmpeg installation fails"
        )
        let reasonLabel = NSLocalizedString("Reason:", comment: "Label for failure reason")
        let outputLabel = NSLocalizedString("Recent output:", comment: "Label for recent install output")
        let logLabel = NSLocalizedString("Install log:", comment: "Label for install log file path")

        var parts = [header, "\(reasonLabel) \(reason)"]
        if !excerpt.isEmpty {
            parts.append("\(outputLabel)\n\(excerpt)")
        }
        parts.append("\(logLabel)\n\(logPath)")
        return parts.joined(separator: "\n\n")
    }

    static let configErrorTitle = NSLocalizedString(
        "VIP Discovery Configuration Error",
        comment: "Alert title when bundle Info.plist keys or required launcher files are missing"
    )
    static func missingInfoKey(_ key: String) -> String {
        let format = NSLocalizedString(
            "The launcher bundle is missing a valid '%@' entry in Info.plist. Reinstall VIP Discovery Local and try again.",
            comment: "Error message for missing or empty Info.plist key"
        )
        return String(format: format, key)
    }
    static func missingSupportDirectory(_ path: String) -> String {
        let format = NSLocalizedString(
            "The configured support directory does not exist:\n%@\n\nReinstall VIP Discovery Local and try again.",
            comment: "Error message when VIPSupport directory does not exist"
        )
        return String(format: format, path)
    }
    static func missingFile(label: String, path: String) -> String {
        let format = NSLocalizedString(
            "Required launcher file (%@) was not found or is not executable:\n%@\n\nReinstall VIP Discovery Local and try again.",
            comment: "Error message when a required launcher script or interpreter is missing"
        )
        return String(format: format, label, path)
    }
    static let missingDependenciesScript = NSLocalizedString(
        "The bundled dependencies.sh script could not be found in the launcher application resources. Reinstall VIP Discovery Local and try again.",
        comment: "Error message when dependencies.sh is missing from app bundle"
    )

    static let launchFailedTitle = NSLocalizedString(
        "VIP Discovery Could Not Start",
        comment: "Alert title when launch.py fails to start or exits non-zero"
    )
    static func launchFailedMessage(reason: String, excerpt: String, sessionLogPath: String) -> String {
        let header = NSLocalizedString(
            "Check the installed runtime and model service. Close any other VIP Discovery window and try again.",
            comment: "Guidance shown when launch.py exits with an error"
        )
        let reasonLabel = NSLocalizedString("Reason:", comment: "Label for launch failure reason")
        let stderrLabel = NSLocalizedString("Error details:", comment: "Label for captured stderr excerpt")
        let logLabel = NSLocalizedString("Session log:", comment: "Label for session.log path")

        var parts = [header, "\(reasonLabel) \(reason)"]
        if !excerpt.isEmpty {
            parts.append("\(stderrLabel)\n\(excerpt)")
        }
        parts.append("\(logLabel)\n\(sessionLogPath)")
        return parts.joined(separator: "\n\n")
    }

    static func exitStatusReason(_ status: Int32) -> String {
        let format = NSLocalizedString(
            "Process exited with status %d.",
            comment: "Reason text for non-zero process exit code"
        )
        return String(format: format, status)
    }
    static func launchErrorReason(_ description: String) -> String {
        let format = NSLocalizedString(
            "Failed to start process: %@",
            comment: "Reason text when Process.run() throws an error"
        )
        return String(format: format, description)
    }
    static let truncatedNotice = NSLocalizedString(
        "... (earlier output truncated; see full log file) ...",
        comment: "Prefix shown in bounded live output view when earlier lines were dropped"
    )
}

// MARK: - Safe Configuration Resolution

private struct LauncherConfig {
    let supportDirectoryURL: URL
    let interpreterURL: URL
    let launchScriptURL: URL
    let dependenciesScriptURL: URL

    var sessionLogURL: URL {
        supportDirectoryURL.appendingPathComponent("session.log")
    }

    var installLogURL: URL {
        supportDirectoryURL.appendingPathComponent("media-install.log")
    }

    static func load(bundle: Bundle = .main, fileManager: FileManager = .default) -> Result<LauncherConfig, ConfigError> {
        guard let rawSupport = bundle.object(forInfoDictionaryKey: "VIPSupport") as? String else {
            return .failure(.missingInfoKey("VIPSupport"))
        }
        let supportPath = rawSupport.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !supportPath.isEmpty else {
            return .failure(.missingInfoKey("VIPSupport"))
        }

        var isDir: ObjCBool = false
        guard fileManager.fileExists(atPath: supportPath, isDirectory: &isDir), isDir.boolValue else {
            return .failure(.missingSupportDirectory(supportPath))
        }
        let supportURL = URL(fileURLWithPath: supportPath, isDirectory: true)

        guard let rawInterpreter = bundle.object(forInfoDictionaryKey: "VIPInterpreter") as? String else {
            return .failure(.missingInfoKey("VIPInterpreter"))
        }
        let interpreterPath = rawInterpreter.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !interpreterPath.isEmpty else {
            return .failure(.missingInfoKey("VIPInterpreter"))
        }
        guard fileManager.fileExists(atPath: interpreterPath), fileManager.isExecutableFile(atPath: interpreterPath) else {
            return .failure(.missingFile(label: "VIPInterpreter", path: interpreterPath))
        }
        let interpreterURL = URL(fileURLWithPath: interpreterPath)

        let launchScriptURL = supportURL.appendingPathComponent("launch.py")
        guard fileManager.fileExists(atPath: launchScriptURL.path) else {
            return .failure(.missingFile(label: "launch.py", path: launchScriptURL.path))
        }

        guard let dependenciesScriptURL = bundle.url(forResource: "dependencies", withExtension: "sh"),
              fileManager.fileExists(atPath: dependenciesScriptURL.path) else {
            return .failure(.missingDependenciesScript)
        }

        return .success(
            LauncherConfig(
                supportDirectoryURL: supportURL,
                interpreterURL: interpreterURL,
                launchScriptURL: launchScriptURL,
                dependenciesScriptURL: dependenciesScriptURL
            )
        )
    }
}

private enum ConfigError: Error {
    case missingInfoKey(String)
    case missingSupportDirectory(String)
    case missingFile(label: String, path: String)
    case missingDependenciesScript

    var userMessage: String {
        switch self {
        case .missingInfoKey(let key):
            return LauncherStrings.missingInfoKey(key)
        case .missingSupportDirectory(let path):
            return LauncherStrings.missingSupportDirectory(path)
        case .missingFile(let label, let path):
            return LauncherStrings.missingFile(label: label, path: path)
        case .missingDependenciesScript:
            return LauncherStrings.missingDependenciesScript
        }
    }
}

// MARK: - Thread-Safe Bounded Output Buffer

private final class BoundedOutputBuffer {
    private let lock = NSLock()
    private let maxBytes: Int
    private let maxLines: Int
    private var lines: [String] = []
    private var totalBytes: Int = 0
    private var pendingLine: String = ""
    private var didTruncate: Bool = false

    init(maxBytes: Int, maxLines: Int) {
        self.maxBytes = maxBytes
        self.maxLines = maxLines
    }

    func append(_ data: Data) {
        guard !data.isEmpty else { return }
        let decoded = String(decoding: data, as: UTF8.self)
            .replacingOccurrences(of: "\r\n", with: "\n")
            .replacingOccurrences(of: "\r", with: "\n")

        lock.lock()
        defer { lock.unlock() }

        let combined = pendingLine + decoded
        let segments = combined.split(separator: "\n", omittingEmptySubsequences: false)
        if segments.count > 1 {
            for idx in 0..<(segments.count - 1) {
                appendLineLocked(String(segments[idx]))
            }
            pendingLine = String(segments[segments.count - 1])
        } else {
            pendingLine = combined
        }

        if pendingLine.utf8.count > maxBytes {
            pendingLine = String(decoding: Array(pendingLine.utf8.suffix(maxBytes / 2)), as: UTF8.self)
            didTruncate = true
        }
    }

    private func appendLineLocked(_ line: String) {
        lines.append(line)
        totalBytes += line.utf8.count + 1
        while lines.count > maxLines || totalBytes > maxBytes {
            guard !lines.isEmpty else { break }
            let removed = lines.removeFirst()
            totalBytes = max(0, totalBytes - (removed.utf8.count + 1))
            didTruncate = true
        }
    }

    func displayText() -> String {
        lock.lock()
        defer { lock.unlock() }

        var allLines = lines
        if !pendingLine.isEmpty {
            allLines.append(pendingLine)
        }
        let body = allLines.joined(separator: "\n")
        if didTruncate && !body.isEmpty {
            return "\(LauncherStrings.truncatedNotice)\n\(body)"
        }
        return body
    }

    func tailExcerpt(maxLines excerptLines: Int = 10, maxChars: Int = 600) -> String {
        lock.lock()
        defer { lock.unlock() }

        var allLines = lines
        if !pendingLine.isEmpty {
            allLines.append(pendingLine)
        }
        let nonEmpty = allLines
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
        guard !nonEmpty.isEmpty else { return "" }

        let slice = nonEmpty.suffix(excerptLines).joined(separator: "\n")
        if slice.count > maxChars {
            return "..." + String(slice.suffix(maxChars))
        }
        return slice
    }
}

// MARK: - Progress Window Controller

private final class InstallProgressWindowController: NSWindowController, NSWindowDelegate {
    private let statusLabel = NSTextField(labelWithString: LauncherStrings.progressInitialStatus)
    private let spinner = NSProgressIndicator()
    private let textView = NSTextView()
    private let scrollView = NSScrollView()
    private let cancelButton = NSButton(title: LauncherStrings.cancelButton, target: nil, action: nil)
    private var onCancel: (() -> Void)?
    private var isCancelling = false

    init(onCancel: @escaping () -> Void) {
        self.onCancel = onCancel
        let panel = NSPanel(
            contentRect: NSRect(x: 0, y: 0, width: 560, height: 340),
            styleMask: [.titled, .closable, .resizable],
            backing: .buffered,
            defer: false
        )
        panel.title = LauncherStrings.progressWindowTitle
        panel.isFloatingPanel = false
        panel.level = .normal
        panel.minSize = NSSize(width: 440, height: 260)
        panel.isReleasedWhenClosed = false
        super.init(window: panel)
        panel.delegate = self
        configureUI(in: panel)
        panel.center()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) {
        fatalError("init(coder:) is not supported")
    }

    private func configureUI(in panel: NSPanel) {
        guard let contentView = panel.contentView else { return }

        spinner.style = .spinning
        spinner.controlSize = .small
        spinner.isIndeterminate = true
        spinner.translatesAutoresizingMaskIntoConstraints = false

        statusLabel.font = NSFont.systemFont(ofSize: 13, weight: .medium)
        statusLabel.lineBreakMode = .byTruncatingTail
        statusLabel.translatesAutoresizingMaskIntoConstraints = false

        scrollView.hasVerticalScroller = true
        scrollView.hasHorizontalScroller = false
        scrollView.borderType = .bezelBorder
        scrollView.translatesAutoresizingMaskIntoConstraints = false

        textView.isEditable = false
        textView.isSelectable = true
        textView.isRichText = false
        textView.font = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        textView.backgroundColor = NSColor.textBackgroundColor
        textView.textColor = NSColor.textColor
        textView.isVerticallyResizable = true
        textView.isHorizontallyResizable = false
        textView.autoresizingMask = [.width]
        textView.textContainerInset = NSSize(width: 6, height: 6)
        textView.textContainer?.widthTracksTextView = true
        textView.textContainer?.containerSize = NSSize(width: 520, height: CGFloat.greatestFiniteMagnitude)
        scrollView.documentView = textView

        cancelButton.bezelStyle = .rounded
        cancelButton.target = self
        cancelButton.action = #selector(cancelClicked(_:))
        cancelButton.keyEquivalent = "\u{1b}"
        cancelButton.translatesAutoresizingMaskIntoConstraints = false

        contentView.addSubview(spinner)
        contentView.addSubview(statusLabel)
        contentView.addSubview(scrollView)
        contentView.addSubview(cancelButton)

        NSLayoutConstraint.activate([
            spinner.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 16),
            spinner.topAnchor.constraint(equalTo: contentView.topAnchor, constant: 16),
            spinner.widthAnchor.constraint(equalToConstant: 16),
            spinner.heightAnchor.constraint(equalToConstant: 16),

            statusLabel.leadingAnchor.constraint(equalTo: spinner.trailingAnchor, constant: 10),
            statusLabel.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -16),
            statusLabel.centerYAnchor.constraint(equalTo: spinner.centerYAnchor),

            scrollView.topAnchor.constraint(equalTo: spinner.bottomAnchor, constant: 12),
            scrollView.leadingAnchor.constraint(equalTo: contentView.leadingAnchor, constant: 16),
            scrollView.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -16),
            scrollView.bottomAnchor.constraint(equalTo: cancelButton.topAnchor, constant: -12),

            cancelButton.trailingAnchor.constraint(equalTo: contentView.trailingAnchor, constant: -16),
            cancelButton.bottomAnchor.constraint(equalTo: contentView.bottomAnchor, constant: -14),
            cancelButton.widthAnchor.constraint(greaterThanOrEqualToConstant: 90)
        ])
    }

    func present() {
        NSApp.activate(ignoringOtherApps: true)
        spinner.startAnimation(nil)
        window?.makeKeyAndOrderFront(nil)
    }

    func updateLogText(_ text: String) {
        textView.string = text
        textView.scrollToEndOfDocument(nil)
    }

    func markCancelling() {
        isCancelling = true
        statusLabel.stringValue = LauncherStrings.progressCancellingStatus
        cancelButton.isEnabled = false
    }

    func dismiss() {
        onCancel = nil
        spinner.stopAnimation(nil)
        window?.orderOut(nil)
        window?.close()
    }

    @objc private func cancelClicked(_ sender: Any?) {
        guard !isCancelling else { return }
        markCancelling()
        onCancel?()
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool {
        if !isCancelling {
            cancelClicked(sender)
        }
        return false
    }
}

// MARK: - Process Helpers

private final class MediaInstallSession {
    private let lock = NSLock()
    private let process = Process()
    private let ioQueue = DispatchQueue(label: "local.vip.launcher.media-install.io", qos: .utility)
    private let controlQueue = DispatchQueue(label: "local.vip.launcher.media-install.control", qos: .utility)
    private let ioGroup = DispatchGroup()
    private let outputBuffer = BoundedOutputBuffer(maxBytes: 64 * 1024, maxLines: 250)
    private var logFileHandle: FileHandle?
    private var cancelled = false
    private var uiRefreshScheduled = false
    private var started = false

    let logURL: URL

    init(config: LauncherConfig) {
        self.logURL = MediaInstallSession.prepareLogURL(preferredURL: config.installLogURL)
    }

    private static func prepareLogURL(preferredURL: URL) -> URL {
        let fm = FileManager.default
        if createOrOpenLogFile(at: preferredURL, fileManager: fm) {
            return preferredURL
        }
        let fallbackURL = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true)
            .appendingPathComponent("vip-media-install.log")
        _ = createOrOpenLogFile(at: fallbackURL, fileManager: fm)
        return fallbackURL
    }

    private static func createOrOpenLogFile(at url: URL, fileManager: FileManager) -> Bool {
        if !fileManager.fileExists(atPath: url.path) {
            let attributes: [FileAttributeKey: Any] = [.posixPermissions: 0o600]
            return fileManager.createFile(atPath: url.path, contents: nil, attributes: attributes)
        }
        return fileManager.isWritableFile(atPath: url.path)
    }

    typealias CompletionHandler = (
        _ succeeded: Bool,
        _ wasCancelled: Bool,
        _ reason: String,
        _ excerpt: String,
        _ logURL: URL
    ) -> Void

    func start(
        config: LauncherConfig,
        onOutputUpdate: @escaping (String) -> Void,
        onComplete: @escaping CompletionHandler
    ) {
        let pipe = Pipe()
        configureProcess(config: config, outputPipe: pipe)
        openLogFileHeader()
        startOutputReader(readHandle: pipe.fileHandleForReading, onOutputUpdate: onOutputUpdate)
        installTerminationHandler(onComplete: onComplete)
        launchProcess(outputPipe: pipe, onComplete: onComplete)
    }

    private func configureProcess(config: LauncherConfig, outputPipe: Pipe) {
        // Use the validated Python interpreter to call setsid() and execv("/bin/bash", ...)
        // so the entire Homebrew install tree lives in its own POSIX process group (pgid == pid).
        let setsidTrampoline = """
        import os, sys
        try:
            os.setsid()
        except OSError:
            try:
                os.setpgid(0, 0)
            except OSError:
                pass
        os.execv(sys.argv[1], sys.argv[1:])
        """

        process.executableURL = config.interpreterURL
        process.arguments = [
            "-IB",
            "-c",
            setsidTrampoline,
            "/bin/bash",
            config.dependenciesScriptURL.path,
            "--media-install"
        ]
        process.environment = [
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
            "HOME": NSHomeDirectory(),
            "USER": NSUserName()
        ]
        process.standardInput = FileHandle.nullDevice
        process.standardOutput = outputPipe
        process.standardError = outputPipe
    }

    private func openLogFileHeader() {
        guard let handle = try? FileHandle(forWritingTo: logURL) else { return }
        _ = try? handle.seekToEnd()
        let header = "\n=== VIP Discovery Media Tools Install (\(ISO8601DateFormatter().string(from: Date()))) ===\n"
        if let headerData = header.data(using: .utf8) {
            try? handle.write(contentsOf: headerData)
        }
        self.logFileHandle = handle
    }

    private func startOutputReader(readHandle: FileHandle, onOutputUpdate: @escaping (String) -> Void) {
        ioGroup.enter()
        ioQueue.async { [weak self] in
            defer {
                try? readHandle.close()
                self?.ioGroup.leave()
            }
            self?.drainOutput(from: readHandle, onOutputUpdate: onOutputUpdate)
        }
    }

    private func drainOutput(from readHandle: FileHandle, onOutputUpdate: @escaping (String) -> Void) {
        var chunk = readHandle.availableData
        while !chunk.isEmpty {
            handleChunk(chunk, onOutputUpdate: onOutputUpdate)
            chunk = readHandle.availableData
        }
    }

    private func installTerminationHandler(onComplete: @escaping CompletionHandler) {
        process.terminationHandler = { [weak self] proc in
            self?.finishAfterTermination(status: proc.terminationStatus, onComplete: onComplete)
        }
    }

    private func finishAfterTermination(status: Int32, onComplete: @escaping CompletionHandler) {
        controlQueue.async {
            self.ioGroup.wait()
            self.closeLogFile()
            let wasCancelled = self.isCancelled
            let succeeded = (!wasCancelled && status == 0)
            let reason = LauncherStrings.exitStatusReason(status)
            let excerpt = self.outputBuffer.tailExcerpt()
            DispatchQueue.main.async {
                onComplete(succeeded, wasCancelled, reason, excerpt, self.logURL)
            }
        }
    }

    private func launchProcess(outputPipe: Pipe, onComplete: @escaping CompletionHandler) {
        do {
            try process.run()
            markStarted()
            try? outputPipe.fileHandleForWriting.close()
        } catch {
            try? outputPipe.fileHandleForWriting.close()
            finishAfterLaunchFailure(error: error, onComplete: onComplete)
        }
    }

    private func markStarted() {
        lock.lock()
        started = true
        lock.unlock()
    }

    private func finishAfterLaunchFailure(error: Error, onComplete: @escaping CompletionHandler) {
        controlQueue.async {
            self.ioGroup.wait()
            self.closeLogFile()
            let reason = LauncherStrings.launchErrorReason(error.localizedDescription)
            DispatchQueue.main.async {
                onComplete(false, false, reason, "", self.logURL)
            }
        }
    }

    var isCancelled: Bool {
        lock.lock()
        defer { lock.unlock() }
        return cancelled
    }

    func cancel(completion: @escaping () -> Void) {
        lock.lock()
        cancelled = true
        let hasStarted = started
        lock.unlock()

        guard hasStarted else {
            DispatchQueue.main.async { completion() }
            return
        }

        controlQueue.async { [weak self] in
            guard let self = self else { return }
            self.terminateProcessGroup(signal: SIGTERM)

            let deadline = Date().addingTimeInterval(2.0)
            while self.process.isRunning && Date() < deadline {
                Thread.sleep(forTimeInterval: 0.1)
            }

            if self.process.isRunning {
                self.terminateProcessGroup(signal: SIGKILL)
            }

            DispatchQueue.main.async {
                completion()
            }
        }
    }

    func terminateImmediatelyForExit() {
        lock.lock()
        cancelled = true
        let hasStarted = started
        lock.unlock()
        guard hasStarted, process.isRunning else { return }
        terminateProcessGroup(signal: SIGTERM)
    }

    private func terminateProcessGroup(signal: Int32) {
        let pid = process.processIdentifier
        guard pid > 0 else { return }
        let pgid = Darwin.getpgid(pid)
        if pgid == pid {
            _ = Darwin.kill(-pgid, signal)
        } else {
            if signal == SIGTERM {
                process.terminate()
            } else {
                _ = Darwin.kill(pid, signal)
            }
        }
    }

    private func handleChunk(_ chunk: Data, onOutputUpdate: @escaping (String) -> Void) {
        lock.lock()
        try? logFileHandle?.write(contentsOf: chunk)
        let shouldScheduleUI: Bool
        if !uiRefreshScheduled {
            uiRefreshScheduled = true
            shouldScheduleUI = true
        } else {
            shouldScheduleUI = false
        }
        lock.unlock()

        outputBuffer.append(chunk)

        if shouldScheduleUI {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) { [weak self] in
                guard let self = self else { return }
                self.lock.lock()
                self.uiRefreshScheduled = false
                self.lock.unlock()
                onOutputUpdate(self.outputBuffer.displayText())
            }
        }
    }

    private func closeLogFile() {
        lock.lock()
        let handle = logFileHandle
        logFileHandle = nil
        lock.unlock()
        try? handle?.close()
    }
}

// MARK: - Application Delegate

private final class LauncherAppDelegate: NSObject, NSApplicationDelegate {
    private let workerQueue = DispatchQueue(label: "local.vip.launcher.worker", qos: .userInitiated)
    private var config: LauncherConfig?
    private var progressController: InstallProgressWindowController?
    private var activeInstallSession: MediaInstallSession?

    func applicationDidFinishLaunching(_ notification: Notification) {
        switch LauncherConfig.load() {
        case .failure(let error):
            presentSimpleErrorAlert(
                title: LauncherStrings.configErrorTitle,
                message: error.userMessage
            )
            Darwin.exit(1)
        case .success(let loadedConfig):
            self.config = loadedConfig
            checkMediaTools(config: loadedConfig)
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return false
    }

    func applicationWillTerminate(_ notification: Notification) {
        activeInstallSession?.terminateImmediatelyForExit()
    }

    private func checkMediaTools(config: LauncherConfig) {
        workerQueue.async { [weak self] in
            let available = Self.runMediaCheck(scriptURL: config.dependenciesScriptURL)
            DispatchQueue.main.async {
                guard let self = self else { return }
                if available {
                    self.launchDiscovery(config: config)
                } else {
                    self.promptForMediaInstall(config: config)
                }
            }
        }
    }

    private static func runMediaCheck(scriptURL: URL) -> Bool {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/bin/bash")
        process.arguments = [scriptURL.path, "--media-check"]
        process.environment = [
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
            "HOME": NSHomeDirectory(),
            "USER": NSUserName()
        ]
        process.standardInput = FileHandle.nullDevice
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
        do {
            try process.run()
            process.waitUntilExit()
            return process.terminationStatus == 0
        } catch {
            return false
        }
    }

    private func promptForMediaInstall(config: LauncherConfig) {
        NSApp.activate(ignoringOtherApps: true)
        let alert = NSAlert()
        alert.alertStyle = .informational
        alert.messageText = LauncherStrings.missingMediaTitle
        alert.informativeText = LauncherStrings.missingMediaMessage
        alert.addButton(withTitle: LauncherStrings.installButton)
        alert.addButton(withTitle: LauncherStrings.cancelButton)

        let response = alert.runModal()
        guard response == .alertFirstButtonReturn else {
            Darwin.exit(0)
        }
        startMediaInstall(config: config)
    }

    private func startMediaInstall(config: LauncherConfig) {
        let session = MediaInstallSession(config: config)
        self.activeInstallSession = session

        let controller = InstallProgressWindowController { [weak self, weak session] in
            session?.cancel {
                self?.progressController?.dismiss()
                self?.progressController = nil
                self?.activeInstallSession = nil
                Darwin.exit(0)
            }
        }
        self.progressController = controller
        controller.present()

        session.start(
            config: config,
            onOutputUpdate: { [weak controller] text in
                controller?.updateLogText(text)
            },
            onComplete: { [weak self] succeeded, wasCancelled, reason, excerpt, logURL in
                guard let self = self else { return }
                self.progressController?.dismiss()
                self.progressController = nil
                self.activeInstallSession = nil

                if wasCancelled {
                    Darwin.exit(0)
                }

                if succeeded {
                    self.launchDiscovery(config: config)
                } else {
                    self.presentLogErrorAlert(
                        title: LauncherStrings.installFailedTitle,
                        message: LauncherStrings.installFailedMessage(
                            reason: reason,
                            excerpt: excerpt,
                            logPath: logURL.path
                        ),
                        logURL: logURL
                    )
                    Darwin.exit(1)
                }
            }
        )
    }

    private func launchDiscovery(config: LauncherConfig) {
        workerQueue.async { [weak self] in
            let process = Process()
            let stderrPipe = Pipe()
            let stderrBuffer = BoundedOutputBuffer(maxBytes: 16 * 1024, maxLines: 120)
            let ioGroup = DispatchGroup()
            let ioQueue = DispatchQueue(label: "local.vip.launcher.launch-stderr.io", qos: .utility)

            process.executableURL = config.interpreterURL
            process.arguments = ["-IB", config.launchScriptURL.path]
            process.standardInput = FileHandle.nullDevice
            process.standardError = stderrPipe

            let readHandle = stderrPipe.fileHandleForReading
            ioGroup.enter()
            ioQueue.async {
                defer {
                    try? readHandle.close()
                    ioGroup.leave()
                }
                while true {
                    let chunk = readHandle.availableData
                    if chunk.isEmpty { break }
                    stderrBuffer.append(chunk)
                }
            }

            do {
                try process.run()
                try? stderrPipe.fileHandleForWriting.close()
                process.waitUntilExit()
                ioGroup.wait()

                if process.terminationStatus == 0 {
                    DispatchQueue.main.async {
                        Darwin.exit(0)
                    }
                    return
                }

                let reason = LauncherStrings.exitStatusReason(process.terminationStatus)
                let excerpt = stderrBuffer.tailExcerpt()
                DispatchQueue.main.async {
                    self?.presentLogErrorAlert(
                        title: LauncherStrings.launchFailedTitle,
                        message: LauncherStrings.launchFailedMessage(
                            reason: reason,
                            excerpt: excerpt,
                            sessionLogPath: config.sessionLogURL.path
                        ),
                        logURL: config.sessionLogURL
                    )
                    Darwin.exit(1)
                }
            } catch {
                try? stderrPipe.fileHandleForWriting.close()
                ioGroup.wait()
                let reason = LauncherStrings.launchErrorReason(error.localizedDescription)
                let excerpt = stderrBuffer.tailExcerpt()
                DispatchQueue.main.async {
                    self?.presentLogErrorAlert(
                        title: LauncherStrings.launchFailedTitle,
                        message: LauncherStrings.launchFailedMessage(
                            reason: reason,
                            excerpt: excerpt,
                            sessionLogPath: config.sessionLogURL.path
                        ),
                        logURL: config.sessionLogURL
                    )
                    Darwin.exit(1)
                }
            }
        }
    }

    private func presentSimpleErrorAlert(title: String, message: String) {
        NSApp.activate(ignoringOtherApps: true)
        let alert = NSAlert()
        alert.alertStyle = .critical
        alert.messageText = title
        alert.informativeText = message
        alert.addButton(withTitle: LauncherStrings.closeButton)
        alert.runModal()
    }

    private func presentLogErrorAlert(title: String, message: String, logURL: URL) {
        NSApp.activate(ignoringOtherApps: true)
        let alert = NSAlert()
        alert.alertStyle = .critical
        alert.messageText = title
        alert.informativeText = message
        alert.addButton(withTitle: LauncherStrings.revealLogButton)
        alert.addButton(withTitle: LauncherStrings.closeButton)

        let response = alert.runModal()
        if response == .alertFirstButtonReturn {
            revealInFinder(logURL: logURL)
        }
    }

    private func revealInFinder(logURL: URL) {
        let fm = FileManager.default
        let targetURL: URL
        if fm.fileExists(atPath: logURL.path) {
            targetURL = logURL
        } else {
            let parentURL = logURL.deletingLastPathComponent()
            targetURL = fm.fileExists(atPath: parentURL.path) ? parentURL : logURL
        }
        NSWorkspace.shared.activateFileViewerSelecting([targetURL])
    }
}

// MARK: - Single-File Entry Point

let app = NSApplication.shared
let appDelegate = LauncherAppDelegate()
app.delegate = appDelegate
app.setActivationPolicy(.accessory)
app.run()
