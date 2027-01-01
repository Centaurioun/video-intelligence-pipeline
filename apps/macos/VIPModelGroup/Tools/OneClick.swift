import AppKit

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
