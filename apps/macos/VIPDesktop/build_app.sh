#!/bin/sh
set -eu

package_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
xcrun swift build --configuration release --package-path "$package_dir"
binary_dir=$(xcrun swift build --show-bin-path --configuration release --package-path "$package_dir")
app_bundle="$package_dir/.build/VIPDesktop.app"
mkdir -p "$app_bundle/Contents/MacOS" "$app_bundle/Contents/Resources"
cp "$binary_dir/VIPDesktop" "$app_bundle/Contents/MacOS/VIPDesktop"
cp "$package_dir/Resources/Info.plist" "$app_bundle/Contents/Info.plist"
printf 'APPL????' > "$app_bundle/Contents/PkgInfo"
printf '%s\n' "$app_bundle"
