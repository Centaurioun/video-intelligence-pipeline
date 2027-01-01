import AppKit
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let home = FileManager.default.homeDirectoryForCurrentUser
let base = Bundle.main.resourceURL!
func folder(_ key:String, _ title:String, _ fallback:String? = nil) -> String {
    let prefs = UserDefaults.standard
    if let value = prefs.string(forKey:key) ?? fallback, FileManager.default.fileExists(atPath:value) {
        return URL(fileURLWithPath:value).resolvingSymlinksInPath().path
    }
    let panel = NSOpenPanel()
    panel.message = title
    panel.canChooseFiles = false
    panel.canChooseDirectories = true
    app.activate(ignoringOtherApps:true)
    guard panel.runModal() == .OK, let value = panel.url?.resolvingSymlinksInPath().path else { exit(0) }
    prefs.set(value, forKey:key)
    return value
}
let model = folder("LocalModel","Select the verified EmbeddingGemma 2 safetensors folder",home.appendingPathComponent("VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors").path)
let source = folder("LibraryFolder","Choose the personal library folder for VIP Discovery")
let proc = Process()
proc.executableURL = base.appendingPathComponent("runtime/bin/python3.13")
proc.arguments = ["-IB",base.appendingPathComponent("launch.py").path]
proc.environment = ["PATH":"/usr/bin:/bin","HOME":home.path,"VIP_SELECTED_FOLDER":source,"VIP_LOCAL_MODEL":model]
do {
    try proc.run()
    proc.waitUntilExit()
    if proc.terminationStatus == 0 {exit(0)}
} catch {}
let alert = NSAlert()
alert.messageText = "VIP Discovery could not start"
alert.informativeText = "Close other VIP desktop sessions and check the local model. See ~/VIP-Discovery/personal/standalone.log."
alert.runModal()
