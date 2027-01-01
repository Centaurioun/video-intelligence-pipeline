#!/bin/bash
# Source @VIP_COMMIT@
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
umask 077
mode=${1:---check}
case "$mode" in --check|--install|--open) ;; *) exit 64;; esac
[[ $(uname -m) == arm64 && $(sw_vers -productVersion | cut -d. -f1) -ge 14 ]] || { echo "Apple Silicon + macOS 14+ required"; exit 1; }
image=${2:-"$HOME/Downloads/VIP-Discovery-arm64.dmg"}
expected=@VIP_SHA256@
[[ -f "$image" && $(shasum -a 256 < "$image" | awk '{print $1}') == "$expected" ]] || { echo INVALID_OR_MISSING_DMG; exit 1; }
name="VIP Discovery Standalone.app"
target="$HOME/Applications/$name"
tmp=$(mktemp -d)
mkdir "$tmp/disk"
trap 'hdiutil detach "$tmp/disk" -quiet || true; rmdir "$tmp/disk" "$tmp" 2>/dev/null || true' EXIT
hdiutil attach -quiet -readonly -nobrowse -mountpoint "$tmp/disk" "$image"
src="$tmp/disk/$name"
verify(){
  [[ ! -L "$1" && -d "$1" ]] || exit 1
  codesign --verify --deep --strict -R='anchor apple generic and identifier "local.vip.discovery.standalone" and certificate leaf[subject.OU] = "@VIP_TEAM@"' "$1"
  cmp "$src/Contents/MacOS/VIPStart" "$1/Contents/MacOS/VIPStart"
  cmp "$src/Contents/_CodeSignature/CodeResources" "$1/Contents/_CodeSignature/CodeResources"
}
verify "$src"
echo IMAGE_VERIFIED
if [[ ! -e "$target" && ! -L "$target" ]]; then
  if [[ "$mode" == --check ]]; then echo NOT_INSTALLED; exit 0; fi
  mkdir -p "$HOME/Applications"
  stage=$(mktemp -d "$HOME/Applications/.vip.XXXXXX")
  ditto "$src" "$stage/$name"
  verify "$stage/$name"
  mv -n "$stage/$name" "$HOME/Applications/"
  rmdir "$stage"
fi
verify "$target"
echo INSTALLED_COPY_VERIFIED
spctl --status || true
if ! spctl -a -t execute -vv "$target"; then echo MACOS_REVIEW_REQUIRED; exit 2; fi
model="$HOME/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors"
[[ -d "$model" ]] && echo MODEL_DIRECTORY_PRESENT || echo MODEL_SELECTION_MAY_BE_REQUIRED
if [[ "$mode" == --open ]]; then open "$target"; fi
