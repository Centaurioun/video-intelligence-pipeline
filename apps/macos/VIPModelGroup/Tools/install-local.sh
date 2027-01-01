#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
pair=${1:?signed pair}
python=${2:?installed interpreter}
identity=${3:?Apple Development identity}
app="$HOME/Applications/VIP Discovery Local.app"
dir="$HOME/Library/Application Support/VIP Discovery Local"
test ! -e "$app" && test ! -e "$dir" || exit 2
test -x "$python"
mkdir -p "$dir" "$app/Contents/MacOS"
mkdir -p "$app/Contents/Resources"
cp dependencies.sh "$app/Contents/Resources/"
for name in "VIP Discovery Sandbox.app" VIPModelGroup team offline.sb; do
    ditto "$pair/$name" "$dir/$name"
done
desktop="$dir/VIP Discovery Sandbox.app"
plutil -replace VIPDiscoveryWorkspace -string "$desktop/Contents/Resources/scope" "$desktop/Contents/Info.plist"
codesign -f --timestamp=none -s "$identity" --entitlements "$pair/app.plist" "$desktop"
codesign --verify --strict --deep "$desktop"
cp launch.py supervisor.py "$dir/"
shasum -a 256 "$HOME/VIP-Discovery/runtime/current/release-manifest.json" | cut -d' ' -f1 > "$dir/owner.sha256"
info="$app/Contents/Info.plist"
plutil -create xml1 "$info"
plutil -insert CFBundleIdentifier -string local.vip.discovery.launcher "$info"
plutil -insert CFBundleExecutable -string VIPStart "$info"
plutil -insert CFBundlePackageType -string APPL "$info"
plutil -insert LSUIElement -bool YES "$info"
plutil -insert VIPInterpreter -string "$python" "$info"
plutil -insert VIPSupport -string "$dir" "$info"
xcrun swiftc OneClick.swift -o "$app/Contents/MacOS/VIPStart"
codesign --timestamp=none -s "$identity" "$app"
codesign --verify --strict "$app"
open "$app"
