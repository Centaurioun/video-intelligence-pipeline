# ChatGPT E — Portable Environment

## Authority anchors

- Lane: `E`
- Planning ref: `c79452810718f114e3b21beed01756c602e41f27`
- Base canonical main: `12e3b199591511f46c9e885008ad69237f462fb7`
- Base tree: `7c79c89167fe1b4c5973627257059d02a8b56f1c`
- Branch: `chatgpt/cross-cutting-portable-v1`
- Repository authority was read through the GitHub connector at exact refs.
- Exact runnable repository snapshot in the Linux shell: **NOT_OBSERVED**. Direct `git clone` failed because the sandbox shell could not resolve `github.com`. No incomplete ad-hoc subset was executed as repository verification.

## ChatGPT Linux sandbox — MEASURED

- OS: Debian GNU/Linux 13 (trixie)
- Kernel: Linux 6.18.44
- Architecture: x86_64
- Python: 3.13.5 (`/opt/pyvenv/bin/python3`)
- Pytest present: 9.0.2
- Repository Gate-0 lock: pytest 8.3.3; ambient pytest is therefore not an exact lock match.
- Resources observed: 5.8 GiB RAM / 4.8 GiB available; ~30 GiB filesystem free.
- Sandbox-shell DNS to GitHub: unavailable during this run. GitHub connector access remained available.

Linux runtime evidence is `CHATGPT_LINUX_SANDBOX`, not macOS evidence.

## System FFmpeg — MEASURED

- `/usr/bin/ffmpeg`: `7.1.5-0+deb13u1`
- SHA-256: `e8a8d46f5225f3062cec7c07fb145d58ae73c603cb740dcd5bad34bfb54e455a`
- `/usr/bin/ffprobe` SHA-256: `cefc5f81c0b18429cdbf8fa5a89e1e9c759235e10f93f9b329ff1b2fdff26f46`
- Debian shared GPL build; relevant linked libraries include libavformat.so.61, libavcodec.so.61, libavutil.so.59, libswscale.so.8, libswresample.so.5, libx264.so.164 and libx265.so.215.
- libx264 encoder is available.

This binary is not a substitute for the Mac/Homebrew FFmpeg runtime.

## Uploaded FFmpeg assets — MEASURED

### Exact source archive

`/mnt/data/ffmpeg-9.0.1.tar.xz`

- SHA-256: `cf38e0e28c7e5605942c4a77755349b0145804a397af37eb1fb4c77cb237f635`
- Identity: exact FFmpeg 9.0.1 source archive.

A repository-relevant exact-source build was not completed. Configure with `--enable-gpl --enable-libx264` first stopped because `nasm` was unavailable; repeating with `--disable-x86asm` reached `ERROR: x264 not found using pkg-config`. Broad dependency installation was deliberately not attempted.

### Uploaded Linux GPL binary archive

`/mnt/data/ffmpeg-n9.0-latest-linux64-gpl-9.0.tar.xz`

- Archive SHA-256: `0fdfc7026aa120390715a88f13aa367b583f91ca2d94808ab1a5ec381b10aacb`
- Extracted version: `n9.0.2-3-ga5923073bf-20260921`
- FFmpeg SHA-256: `1e0dd2fad53e07cfff59edd0ecf7b332c80ea146983ddeddceb50990ff6c95d4`
- FFprobe SHA-256: `0eddabd2ffd9f5fbc624b5a42c01df30c728b1cbbf4e450e7d0e920ff732a348`
- Build includes libx264/libx264rgb.

This is **not exact 9.0.1** and is **not macOS/Homebrew equivalence**.

## Mac-only tools unavailable here

`sw_vers`, `system_profiler`, `codesign`, `xcodebuild`, `security`, and `xcrun` were unavailable.

## Snapshot integrity boundary

GitHub independently reported canonical main `12e3b199591511f46c9e885008ad69237f462fb7` with tree `7c79c89167fe1b4c5973627257059d02a8b56f1c`. This proves the remote Git identity used for static review, not a runnable Linux filesystem checkout.
