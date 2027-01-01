import AppKit

func mediaTools(_ action: String) -> Bool {
    guard let script = Bundle.main.url(forResource: "dependencies", withExtension: "sh") else { return false }
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/bin/bash")
    process.arguments = [script.path, action]
    process.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
                           "HOME": NSHomeDirectory(), "USER": NSUserName()]
    process.standardInput = FileHandle.nullDevice
    do { try process.run() } catch { return false }
    process.waitUntilExit()
    return process.terminationStatus == 0
}

if !mediaTools("--media-check") {
    let alert = NSAlert()
    alert.messageText = "FFmpeg veya FFprobe bulunamadı"
    alert.informativeText = "Homebrew ile FFmpeg ve FFprobe indirilip kurulsun mu? Bu işlem internet bağlantısı gerektirir."
    alert.addButton(withTitle: "Kur")
    alert.addButton(withTitle: "Vazgeç")
    guard alert.runModal() == .alertFirstButtonReturn else { exit(0) }
    guard mediaTools("--media-install") else {
        let error = NSAlert()
        error.messageText = "Kurulum tamamlanamadı"
        error.informativeText = "Homebrew ve internet bağlantısını kontrol edin. FFmpeg ile FFprobe kurulduktan sonra VIP’yi yeniden açın."
        error.runModal()
        exit(1)
    }
}

let root = URL(fileURLWithPath: Bundle.main.object(forInfoDictionaryKey: "VIPSupport") as! String)
let task = Process()
task.executableURL = URL(fileURLWithPath: Bundle.main.object(forInfoDictionaryKey: "VIPInterpreter") as! String)
task.arguments = ["-IB", root.appendingPathComponent("launch.py").path]
do {
    try task.run()
    task.waitUntilExit()
    if task.terminationStatus != 0 { throw CocoaError(.executableRuntimeMismatch) }
} catch {
    let alert = NSAlert()
    alert.messageText = "VIP Discovery could not start"
    alert.informativeText = "Check the installed runtime and model service. Close any other Discovery Sandbox window and try again."
    alert.runModal()
    exit(1)
}
