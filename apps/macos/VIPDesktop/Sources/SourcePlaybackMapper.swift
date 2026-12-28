import AVFoundation

@MainActor
struct SourcePlaybackMapper {
    enum Failure: Error { case unsupported, unmapped }

    let loadSegments: ((URL) async throws -> [PlaybackSegmentMapping])?

    func target(_ time: CMTime, url: URL, requirePlayable: Bool) async throws -> CMTime {
        let mapped = try await resolve(time, url: url, requirePlayable: requirePlayable)
        guard let mapped else {
            if requirePlayable { throw Failure.unmapped }
            throw BridgeError.invalidPayload
        }
        return mapped
    }

    private func resolve(_ time: CMTime, url: URL, requirePlayable: Bool) async throws -> CMTime? {
        if let loadSegments {
            let segments = try await loadSegments(url)
            return PlaybackController.mapPresentationTimeToTarget(time, segments: segments)
        }
        let asset = AVURLAsset(url: url)
        if requirePlayable, try await !asset.load(.isPlayable) { throw Failure.unsupported }
        guard let track = try await asset.loadTracks(withMediaType: .video).first else {
            if requirePlayable { throw Failure.unsupported }
            throw BridgeError.invalidPayload
        }
        let segments = try await track.load(.segments)
        return PlaybackController.mapPresentationTimeToTarget(time, trackSegments: segments)
    }
}
