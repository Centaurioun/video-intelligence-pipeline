# VIP Visual Framework Assessment (E0)

**Environment evidence:** macOS arm64; Swift 6.3.3, Xcode 27.2, Node 26.12.1, npm 11.20.0, FFmpeg and ffprobe are installed. In the existing Python 3.14.9 venv, `tkinter` is present; `PySide6`, `PyQt6`, `PyQt5`, `webview`, `mcp` and `fastmcp` are absent. No package was installed. The source snapshot has no desktop-app project or UI toolkit configuration.

## Options

| Option | Fit for this product | Current cost / risk |
|---|---|---|
| **PySide6 / Qt Widgets** | Strongest direct fit to the existing Python discovery, index and context-bound reference APIs; Qt Multimedia supports local playback and Qt's deployment tool can produce a macOS app bundle. | PySide6 is not installed. It needs a dependency decision before any install or executable UI work. Qt multimedia backend and app-bundle deployment need actual macOS fixture validation. |
| **SwiftUI + AVKit** | Native macOS controls and native playback; Swift/Xcode are available. | VIP's core is Python. Calling a short-lived CLI per action would discard candidate-reference context; a persistent bridge/sidecar and packaging contract would be required. This adds a service boundary that the product does not yet have. |
| **Electron + Angular (Video Hub App reference)** | Node/npm are installed, and the pinned reference app provides a relevant local-library precedent. Its pinned `package.json` is MIT and its app is Angular/Electron with packaged FFmpeg/ffprobe dependencies. | Dependencies are not installed. Python core integration needs a protected main-process bridge or sidecar. It adds a Chromium/Node runtime and a meaningful security boundary. Preserve the MIT notice if any code is reused; this plan proposes no source copying. |
| **Tkinter** | Already available in the Python runtime and can call the core in-process. | Suitable for a small utility, but a weak fit for the required accessible video library, rich search and inspection interface. It would be likely throwaway work. |

## Architect ruling: VIP-G02-ADR-005

**Disposition:** ACCEPTED_WITH_LIMITATIONS_CONTINUE. The Architect selected SwiftUI + AVKit/AVFoundation with a persistent local Python subprocess bridge and authorized implementation planning. The bridge uses a long-lived child process over private stdin/stdout pipes and a bounded, versioned JSON Lines protocol. Python remains authoritative for retrieval, index identity, source attribution and references; Swift owns presentation and native media playback. No HTTP service, port, Redis or general-purpose RPC subsystem is authorized.

The rationale remains limited to the current macOS target and installed toolchain; it is not a claim that SwiftUI is universally superior. Implement under `15-task-t6-bridge-and-desktop-plan.md` without installing PySide6 or other dependencies.

## Sources

- [Qt for Python QtMultimedia overview](https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/index.html) and [PySide6 deployment](https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-deploy.html).
- [Apple AVKit documentation](https://developer.apple.com/documentation/avkit) and [SwiftUI documentation](https://developer.apple.com/documentation/swiftui).
- [Electron process model](https://www.electronjs.org/docs/latest/tutorial/process-model).
- [Pinned Video Hub App package manifest](https://raw.githubusercontent.com/whyboris/Video-Hub-App/0340da6366b0c7d6309d7df08338e1abfa5e4b16/package.json) and [pinned MIT license](https://github.com/whyboris/Video-Hub-App/blob/0340da6366b0c7d6309d7df08338e1abfa5e4b16/LICENSE).

This is a framework decision packet only; it does not claim a running desktop product.
