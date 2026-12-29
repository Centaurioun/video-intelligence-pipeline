# Explicit local playback

From the repository root on macOS, build into a private directory.

```sh
/usr/bin/xcrun swiftc -D VIP_MOMENT_HELPER -parse-as-library \
  apps/macos/VIPDesktop/Sources/PlaybackController.swift \
  apps/macos/VIPMomentPlayer/MomentPlayer.swift -o "$PRIVATE_DIR/VIPMomentPlayer"
python3 apps/macos/VIPMomentPlayer/check.py "$PRIVATE_DIR/VIPMomentPlayer"
```

The check uses the existing VIP_RC03_EDIT_LIST_FIXTURE_PATH,
VIP_RC03_NONZERO_STREAM_FIXTURE_PATH and VIP_RC03_VFR_FIXTURE_PATH fixtures.
It never opens a window. Include the executable in the trusted install manifest.
In the private macOS launcher, pass a vip_fvs.personal_moment.MomentOpener
with the settings and helper paths as moment_opener to personal_delivery.run_surface.
Set playback_library_ids to an explicit JSON array of authorized library IDs.
An empty array revokes subsequent opens. Restart the MCP server to refresh its tool list.
Omitting the opener preserves read-only discovery.

For an explicit user request only, pass library_id, the search generation,
and a hit's occurrence_id and window_fingerprint to library_open_moment.
The client is responsible for recognizing explicit intent. The player stays
paused and muted initially. Close it before requesting another hit. Search,
ranking, preview inspection and shortlisting never need the player.
The receipt concerns the start of the indexed window and a decoded sample.
It cannot establish the exact start of a movement or visible screen presentation.

For the standard personal MCP entry point, package the executable at
`application/bin/VIPMomentPlayer` before sealing the release. Use
`config/playback.json` in the private workspace for the library array, e.g.
`{"playback_library_ids":["<authorized-library-id>"]}`. No launcher code
changes are needed there. Never modify a sealed release in place.

### Reproduce the timing checks without a media library

On macOS with Xcode and FFmpeg (libx264), run
`python3 apps/macos/VIPMomentPlayer/check_synthetic.py` from the repository root.
It generates an edit list, a five-second stream offset with four identifiable
colors, and variable presentation intervals in a private temporary directory.
It builds a temporary helper, checks hidden seeks and stale identity rejection,
and runs the desktop playback and saved-window timing tests. It leaves the
installed helper, personal library and playback permissions untouched.
