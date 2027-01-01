#!/bin/bash
# Personal development build only. Run at repository root with a fresh output directory.
set -euo pipefail
T=${1:?absolute output directory}
[[ "$T" = /* ]]
mkdir "$T"
D="$HOME/Library/Application Support/VIP Discovery Local"
A="$D/VIP Discovery Sandbox.app"
P="$HOME/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python"
U="$T/stage/VIP Discovery Standalone.app/Contents"
H="$U/Resources"
I="$H/VIP Discovery Sandbox.app"
S=apps/macos/VIPModelGroup/Standalone
codesign --verify --deep --strict "$A"
codesign --verify --strict "$D/VIPModelGroup"
mkdir -p "$H" "$U/MacOS"
xcrun swift build -c release --package-path apps/macos/VIPDesktop --scratch-path "$T/build" -j 5
set -e
ditto "$A" "$I"
cp "$D/team" "$D/VIPModelGroup" "$H/"
base=$("$P" -IB -c 'import sys;print(sys.base_prefix)')
mkdir -p "$H/runtime/bin"
cp "$base/bin/python3.13" "$H/runtime/bin/"
rsync -a --exclude=__pycache__ --exclude='*.pyc' --exclude=site-packages "$base/lib/" "$H/runtime/lib/"
rsync -a --exclude=__pycache__ --exclude='*.pyc' "${P%/bin/python}/lib/python3.13/site-packages" "$H/runtime/lib/python3.13/"
find "$H/runtime" -type l -lname '/*' | head
"$H/runtime/bin/python3.13" -IB -c 'import sys,torch,sentence_transformers;print(sys.prefix,torch.__version__)'
"$P" -IB "$S/bundle.py" "$H"
xcrun swiftc "$S/Start.swift" -o "$U/MacOS/VIPStart"
set -e
id=$(security find-identity -v -p codesigning|awk '/Apple Development/{print $2;exit}')
test -n "$id"
cp "$T/build/release/VIPDesktop" "$I/Contents/MacOS/"
codesign -f --timestamp=none -s "$id" --entitlements "$HOME/.codex/vip8-test/qa3/app.plist" "$I"
bash "$S/check.sh" "$I"
codesign -f --timestamp=none -s "$id" "${U%/Contents}"
codesign --verify --strict --deep "${U%/Contents}"
ln -s /Applications "$T/stage/Applications"
cp "$S/OKU.txt" "$T/stage/"
hdiutil create -volname 'VIP Discovery' -srcfolder "$T/stage" -format UDZO -o "$T/VIP-Discovery-arm64.dmg"
hdiutil verify "$T/VIP-Discovery-arm64.dmg"
