# Install VIP Discovery on a receiving Mac

For Codex or Claude with authorized local shell access. This procedure creates a reader for existing signed archives. It needs neither original videos nor a Drive integration in VIP. It does not configure new source indexing.

## Verify the host and inputs

Use a clean clone at an independently confirmed full commit containing this guide. Compare git rev-parse HEAD with that value. Never reset a user's existing checkout. Ask for missing archive locations, publisher public key through a trusted channel and permission to disclose previews or collection details to the chosen MCP client. Do not request a private signing key.

Use Apple silicon, native Python 3.13, Git, FFmpeg and ffprobe, codesign and an Xcode toolchain supporting the Swift tools version in apps/macos/VIPDesktop/Package.swift. Verify xcrun swift --version and both media tools. Obtain system prerequisites through approved channels with host permission. Follow [model setup](MODEL_SETUP.md) for the exact authorized model directory. Keep model assets and Python outside the checkout and outside synced folders.

Prefer an existing dedicated compatible environment. Otherwise, with network and installation permission, run from the checkout root with uv. Use a new ENVROOT. The EG2 lock takes precedence over overlapping MCP transitive packages. The separate MCP additions are version pinned without package hashes.

```sh
set -eu
umask 077
ENVROOT="$HOME/VIP-reader-runtime"
mkdir -m 700 "$ENVROOT"
uv venv --python 3.13 "$ENVROOT/venv"
PY="$ENVROOT/venv/bin/python"
uv pip install --python "$PY" --require-hashes -r requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock
"$PY" -I -B - <<'PYCODE' > "$ENVROOT/mcp-additions.txt"
import pathlib, re
def pins(name):
    text = pathlib.Path("requirements", name).read_text()
    for line in text.splitlines():
        if "==" in line and not line.startswith((" ", "#")):
            pin = line.split()[0]
            yield re.sub(r"[-_.]+", "-", pin.split("==")[0].lower()), pin
eg2 = dict(pins("vip-eg2-mps-py313-darwin-arm64-v2.lock"))
for name, pin in pins("vip04-mcp.lock"):
    if name not in eg2:
        print(pin)
PYCODE
uv pip install --python "$PY" --no-deps -r "$ENVROOT/mcp-additions.txt"
uv pip check --python "$PY"
```

## Provision the reader

Set PY to the absolute venv interpreter, MODEL to the local safetensors directory and COMMIT to the approved full SHA. Use a new absolute workspace without symlinks. The first command checks prerequisites. Stop on any failure. Never modify a pin or retry into a partial workspace.

```sh
WORKSPACE="$HOME/VIP-Discovery"
"$PY" -I -B scripts/vip_setup_mac.py --commit "$COMMIT" --model "$MODEL" --workspace "$WORKSPACE"
"$PY" -I -B scripts/vip_setup_mac.py --commit "$COMMIT" --model "$MODEL" --workspace "$WORKSPACE" --install
```

Append --visual and/or --collections to the install command only with the corresponding permission. These enable session capabilities. Grant search and image access separately per imported library. Collections are read only through this setup. The local desktop build is ad hoc signed. Leave the workspace in place.

## Import and verify

1. Download only approved final ZIPs with the user's existing connector or browser. Follow the recipient steps in [portable index](PORTABLE_INDEX.md) for each archive. Open the workspace's VIP Discovery.app for Settings → Storage & Backup. Import all referenced libraries before the optional signed collections file.
2. Add a dedicated stdio server to the requested MCP client without replacing other entries. Use command `/bin/sh` and a single argument containing the absolute path to `vip-mcp.sh` inside WORKSPACE. Expand the path on this Mac before saving it. Restart the MCP session after grant changes.
3. Verify library_list against the expected libraries. Run library_search in VIDEO and MOMENT modes, then restrict one query by library_id. For authorized images verify library_filmstrip and library_contact_sheet return image content. If collections are enabled, verify collection_list and collection_detail against the expected counts. Check source attribution without claiming original playback.
4. If owner.log under personal shows WORKER_LOCK_BUSY, another workspace holds the Mac's model lock. Ask the operator to close that workspace's clients normally and wait for idle shutdown. Never force a lock or stop an unrelated process. Keep the desktop and MCP on one workspace.
5. Report the checkout SHA, installation path, observed archive and collection counts, actual client results and any missing evidence. Exclude private search terms, keys and raw paths from shared logs.
