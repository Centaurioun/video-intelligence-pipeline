#!/bin/sh
set -eu

package_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out_dir="$package_dir/.build"
workspace_path=""
workspace_root_path=""
scratch_path=""
SIGN_ID="-"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --workspace)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            workspace_path="$2"
            shift 2
            ;;
        --workspace-root)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            workspace_root_path="$2"
            shift 2
            ;;
        --out)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            out_dir="$2"
            shift 2
            ;;
        --scratch-path)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            scratch_path="$2"
            shift 2
            ;;
        --codesign-identity)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            SIGN_ID="$2"
            shift 2
            ;;
        *)
            printf 'Unknown option: %s\n' "$1" >&2
            exit 2
            ;;
    esac
done

if [ -n "$workspace_path" ] && [ -n "$workspace_root_path" ]; then
    printf 'Cannot combine --workspace and --workspace-root\n' >&2
    exit 2
fi

if [ -n "$scratch_path" ]; then
    xcrun swift build --configuration release --package-path "$package_dir" --scratch-path "$scratch_path"
    binary_dir=$(xcrun swift build --show-bin-path --configuration release --package-path "$package_dir" --scratch-path "$scratch_path")
else
    xcrun swift build --configuration release --package-path "$package_dir"
    binary_dir=$(xcrun swift build --show-bin-path --configuration release --package-path "$package_dir")
fi
APP_BUNDLE="$out_dir/VIPDesktop.app"
mkdir -p "$APP_BUNDLE/Contents/MacOS" "$APP_BUNDLE/Contents/Resources"
cp "$binary_dir/VIPDesktop" "$APP_BUNDLE/Contents/MacOS/VIPDesktop"
cp "$package_dir/Resources/Info.plist" "$APP_BUNDLE/Contents/Info.plist"
if [ -n "$workspace_path" ]; then
    /usr/libexec/PlistBuddy -c "Delete :VIPDiscoveryWorkspace" "$APP_BUNDLE/Contents/Info.plist" >/dev/null 2>&1 || true
    /usr/libexec/PlistBuddy -c "Delete :VIPWorkspaceRoot" "$APP_BUNDLE/Contents/Info.plist" >/dev/null 2>&1 || true
    /usr/libexec/PlistBuddy -c "Add :VIPDiscoveryWorkspace string $workspace_path" "$APP_BUNDLE/Contents/Info.plist"
elif [ -n "$workspace_root_path" ]; then
    /usr/libexec/PlistBuddy -c "Delete :VIPDiscoveryWorkspace" "$APP_BUNDLE/Contents/Info.plist" >/dev/null 2>&1 || true
    /usr/libexec/PlistBuddy -c "Delete :VIPWorkspaceRoot" "$APP_BUNDLE/Contents/Info.plist" >/dev/null 2>&1 || true
    /usr/libexec/PlistBuddy -c "Add :VIPWorkspaceRoot string $workspace_root_path" "$APP_BUNDLE/Contents/Info.plist"
fi
printf 'APPL????' > "$APP_BUNDLE/Contents/PkgInfo"
codesign --force --sign "$SIGN_ID" --deep "$APP_BUNDLE"
codesign --verify --deep --strict "$APP_BUNDLE"
printf '%s\n' "$APP_BUNDLE"
