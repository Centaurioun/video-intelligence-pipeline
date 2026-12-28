import AVKit
import AppKit

private struct Request: Decodable {
    let source_path: String
    let source_pts, end_pts_exclusive, timebase_num: Int64
    let timebase_den: Int32
    let hidden: Bool
    let file_identity: [UInt64]

    func matchesSource() -> Bool {
        var info = stat()
        guard lstat(source_path, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_mtimespec.tv_sec >= 0 else { return false }
        let ns = UInt64(info.st_mtimespec.tv_sec) * 1_000_000_000 + UInt64(info.st_mtimespec.tv_nsec)
        return file_identity == [UInt64(UInt32(bitPattern: info.st_dev)), info.st_ino, UInt64(info.st_size), ns]
    }
}

@MainActor
private final class Session: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private var window: NSWindow?
    private var player: AVPlayer?
    private var verified = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        Task {
            do {
                let request = try JSONDecoder().decode(Request.self, from: FileHandle.standardInput.readDataToEndOfFile())
                try await open(request)
            } catch { exit(1) }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 18) { [weak self] in
            if self?.verified != true { exit(2) }
        }
    }

    func windowWillClose(_ notification: Notification) {
        player?.pause()
        NSApp.terminate(nil)
    }

    private func open(_ request: Request) async throws {
        let (value, overflow) = request.source_pts.multipliedReportingOverflow(by: request.timebase_num)
        guard request.matchesSource(), request.source_path.hasPrefix("/"), !overflow, request.timebase_den > 0,
              request.timebase_num > 0, request.end_pts_exclusive > request.source_pts else { exit(3) }
        let asset = AVURLAsset(url: URL(fileURLWithPath: request.source_path))
        let tracks = try await asset.loadTracks(withMediaType: .video)
        guard tracks.count == 1, let track = tracks.first else { exit(4) }
        let segments = try await track.load(.segments)
        let pts = CMTime(value: value, timescale: request.timebase_den)
        guard let target = PlaybackController.mapPresentationTimeToTarget(pts, trackSegments: segments) else { exit(5) }
        let item = AVPlayerItem(asset: asset)
        let output = AVPlayerItemVideoOutput(pixelBufferAttributes: nil)
        item.add(output)
        let player = AVPlayer(playerItem: item)
        self.player = player
        player.isMuted = true
        player.pause()
        guard await PlaybackController.seekWhenReady(player: player, to: target) else { exit(6) }
        let actual = player.currentTime()
        guard abs(actual.seconds - target.seconds) <= 0.001 else { exit(7) }
        var sample = CMTime.invalid
        for _ in 0..<150 {
            if output.copyPixelBuffer(forItemTime: actual, itemTimeForDisplay: &sample) != nil { break }
            try await Task.sleep(nanoseconds: 20_000_000)
        }
        let end = Double(request.end_pts_exclusive) * Double(request.timebase_num) / Double(request.timebase_den)
        guard request.matchesSource(), sample.isNumeric, sample.seconds >= pts.seconds - 0.001, sample.seconds < end,
              player.currentItem === item, player.rate == 0, player.isMuted else { exit(8) }
        let receipt = try JSONEncoder().encode(["target_seconds": target.seconds,
                                                "actual_seconds": actual.seconds,
                                                "sample_seconds": sample.seconds])
        verified = true
        if !request.hidden {
            let view = AVPlayerView()
            view.player = player
            view.controlsStyle = .floating
            let panel = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 800, height: 500),
                                 styleMask: [.titled, .closable, .resizable, .miniaturizable],
                                 backing: .buffered, defer: false)
            panel.isReleasedWhenClosed = false
            panel.title = "VIP · Moment"
            panel.contentView = view
            panel.delegate = self
            window = panel
            NSApp.setActivationPolicy(.regular)
            panel.center()
            panel.makeKeyAndOrderFront(nil)
            NSApp.activate(ignoringOtherApps: true)
        }
        FileHandle.standardOutput.write(receipt)
        if request.hidden { exit(0) }
    }
}

@main
struct MomentPlayer {
    @MainActor static func main() {
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        let session = Session()
        app.delegate = session
        withExtendedLifetime(session) { app.run() }
    }
}
