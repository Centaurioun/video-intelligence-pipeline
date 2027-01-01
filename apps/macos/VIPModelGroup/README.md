# VIP model App Group for local macOS development

Run the generated **VIP Discovery Sandbox.command**. It verifies both signatures, starts the offline model endpoint, launches SwiftUI and releases the endpoint on exit. The development bundle alone does not start the endpoint. Keep the existing VIP Discovery personal model service running. This launcher does not replace or stop that shared owner.

## Boundary

The signed desktop and its signed model endpoint share only the team-prefixed `.vip.local.model` App Group. The desktop still uses the repository App Sandbox profile and security-scoped folder access. Python, FFmpeg and ffprobe inherit confinement. The model endpoint runs on the model-service side with the local offline profile, separately from the sandboxed app. The shared directory holds a mode 0600 UNIX socket. No broad socket, network, file access or temporary exception entitlement is required.

The endpoint authenticates the connecting helper by kernel audit token and Apple signing requirement. It only accepts version 2 VIP health, text and video embedding, and cancellation requests. It namespaces client IDs, sends requests to the fixed private same-user model service and returns its bounded responses. The model service and client retain release, deadline, request ID and cancellation checks. Each side accepts up to the existing four concurrent connections. Stale or occupied endpoints fail closed. Do not unlink an active endpoint.

See Apple's [App Groups entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.application-groups) and [macOS team identifier rules](https://developer.apple.com/documentation/xcode/accessing-app-group-containers).

## Assembly

Use a private local staging directory outside Git. Prepare a copy of the trusted development bundle named `VIP Discovery Sandbox.app` with the current VIPDesktop executable, packaged application under Contents/Resources/application, embedded Python under Contents/Resources/venv/bin/python3 and both media helpers under Contents/Helpers. Preserve the existing framework and dependency layout. Verify release and model pins before assembly. Never put media or weights into the bundle.

From this package run the following with the approved Apple Development identity, offline profile denying Internet connections and source/model writes, scoped library and absolute interpreter path. The helper and desktop use the same team. Use the same staging path after signing because workspace and group paths are bound at assembly.

```sh
xcrun swift test --scratch-path "$BUILD"
"$PYTHON" -IB Tools/assemble.py --base "$STAGE" --host "$BUILD/debug/VIPModelGroup" \
    --identity "$SIGNING_ID" --python "$PYTHON" --offline "$PROFILE" --source "$LIBRARY"
"$STAGE/VIP Discovery Sandbox.command"
```

Grant only the configured folder through the system picker. The configuration limits scope and cannot confer permission. Verify kernel sandbox state, denied unrelated reads, index publication, search, original playback and saved seek after restart. Recheck the host and group socket lifecycle on exit. This is local development packaging. Distribution, notarization and model service installation are separate.
