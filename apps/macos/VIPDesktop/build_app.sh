#!/bin/sh
set -eu

package_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out_dir="$package_dir/.build"
workspace_path=""
workspace_root_path=""
scratch_path=""
SIGN_ID="-"
default_entitlements="$package_dir/Resources/VIPDesktop.entitlements"
helper_entitlements="$package_dir/Resources/VIPDesktopHelper.entitlements"
entitlements_path=""
entitlements_disabled=0
bundle_helpers=1
bundle_python=""
bundle_ffmpeg=""
bundle_ffprobe=""

if [ -f "$default_entitlements" ]; then
    entitlements_path="$default_entitlements"
fi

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
        --entitlements)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            entitlements_path="$2"
            entitlements_disabled=0
            shift 2
            ;;
        --no-entitlements)
            entitlements_path=""
            entitlements_disabled=1
            shift 1
            ;;
        --bundle-python)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            bundle_python="$2"
            shift 2
            ;;
        --bundle-ffmpeg)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            bundle_ffmpeg="$2"
            shift 2
            ;;
        --bundle-ffprobe)
            [ "$#" -ge 2 ] || { printf 'Missing value for %s\n' "$1" >&2; exit 2; }
            bundle_ffprobe="$2"
            shift 2
            ;;
        --no-bundle-helpers)
            bundle_helpers=0
            shift 1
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

if [ "$entitlements_disabled" -eq 0 ] && [ -n "$entitlements_path" ] && [ ! -f "$entitlements_path" ]; then
    printf 'Missing entitlements file: %s\n' "$entitlements_path" >&2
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
rm -rf "$APP_BUNDLE/Contents/Helpers" "$APP_BUNDLE/Contents/Frameworks" "$APP_BUNDLE/Contents/Resources/venv"
mkdir -p "$APP_BUNDLE/Contents/MacOS" "$APP_BUNDLE/Contents/Resources"
cp "$binary_dir/VIPDesktop" "$APP_BUNDLE/Contents/MacOS/VIPDesktop"
chmod 755 "$APP_BUNDLE/Contents/MacOS/VIPDesktop"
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

if [ "$bundle_helpers" -eq 1 ] && [ -n "$entitlements_path" ]; then
    if [ -z "$bundle_ffmpeg" ]; then
        bundle_ffmpeg=$(command -v ffmpeg 2>/dev/null || true)
    fi
    if [ -z "$bundle_ffprobe" ]; then
        bundle_ffprobe=$(command -v ffprobe 2>/dev/null || true)
    fi
    relocate_tool_binaries=""
    if [ -n "$bundle_ffmpeg" ] && [ -x "$bundle_ffmpeg" ]; then
        mkdir -p "$APP_BUNDLE/Contents/Helpers"
        cp -L "$bundle_ffmpeg" "$APP_BUNDLE/Contents/Helpers/ffmpeg"
        chmod 755 "$APP_BUNDLE/Contents/Helpers/ffmpeg"
        relocate_tool_binaries="$relocate_tool_binaries $APP_BUNDLE/Contents/Helpers/ffmpeg"
    fi
    if [ -n "$bundle_ffprobe" ] && [ -x "$bundle_ffprobe" ]; then
        mkdir -p "$APP_BUNDLE/Contents/Helpers"
        cp -L "$bundle_ffprobe" "$APP_BUNDLE/Contents/Helpers/ffprobe"
        chmod 755 "$APP_BUNDLE/Contents/Helpers/ffprobe"
        relocate_tool_binaries="$relocate_tool_binaries $APP_BUNDLE/Contents/Helpers/ffprobe"
    fi
    if [ -n "$bundle_python" ] && [ -x "$bundle_python" ]; then
        venv_dir="$APP_BUNDLE/Contents/Resources/venv"
        mkdir -p "$venv_dir/bin"
        py_info=$("$bundle_python" -I -c 'import os, sys; print(os.path.realpath(sys.executable)); print(sys.base_prefix); print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"); print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || true)
        if [ -n "$py_info" ]; then
            py_real=$(printf '%s\n' "$py_info" | sed -n '1p')
            py_base=$(printf '%s\n' "$py_info" | sed -n '2p')
            py_ver=$(printf '%s\n' "$py_info" | sed -n '3p')
            py_mm=$(printf '%s\n' "$py_info" | sed -n '4p')
            cp -L "$py_real" "$venv_dir/bin/python3"
            chmod 755 "$venv_dir/bin/python3"
            stdlib_src="$py_base/lib/python$py_mm"
            stdlib_dst="$venv_dir/lib/python$py_mm"
            if [ -d "$stdlib_src" ]; then
                mkdir -p "$stdlib_dst"
                /usr/bin/rsync -a --exclude='site-packages' --exclude='test' --exclude='__pycache__' --exclude='idlelib' --exclude='tkinter' --exclude='ensurepip' "$stdlib_src/" "$stdlib_dst/"
                cat > "$venv_dir/pyvenv.cfg" <<EOF
home = $venv_dir/bin
include-system-site-packages = false
version_info = $py_ver
EOF
            else
                cat > "$venv_dir/pyvenv.cfg" <<EOF
home = $py_base/bin
include-system-site-packages = false
version_info = $py_ver
EOF
            fi
            venv_site=$("$bundle_python" -c 'import site; print(next((p for p in site.getsitepackages() if "site-packages" in p), ""))' 2>/dev/null || true)
            if [ -n "$venv_site" ] && [ -d "$venv_site" ]; then
                mkdir -p "$venv_dir/lib/python$py_mm/site-packages"
                printf '%s\n' "$venv_site" > "$venv_dir/lib/python$py_mm/site-packages/vip_host_venv.pth"
            fi
            relocate_tool_binaries="$relocate_tool_binaries $venv_dir/bin/python3"
        fi
    fi

    if [ -n "$relocate_tool_binaries" ] && command -v otool >/dev/null 2>&1 && command -v install_name_tool >/dev/null 2>&1; then
        relocate_py=$(command -v python3 2>/dev/null || true)
        if [ -n "$relocate_py" ]; then
            "$relocate_py" - "$APP_BUNDLE" $relocate_tool_binaries <<'PY'
import os, shutil, subprocess, sys
from pathlib import Path

app_bundle = Path(sys.argv[1])
targets = [Path(p) for p in sys.argv[2:]]
frameworks = app_bundle / "Contents/Frameworks"
seen = {}
queue = list(targets)

def non_system_deps(path: Path):
    out = subprocess.check_output(["otool", "-L", str(path)], text=True)
    deps = []
    for line in out.splitlines()[1:]:
        dep = line.strip().split(" (compatibility")[0]
        if dep.startswith(("/opt/homebrew/", "/usr/local/")):
            deps.append(dep)
    return deps

while queue:
    item = queue.pop(0)
    for dep in non_system_deps(item):
        name = Path(dep).name
        if name not in seen:
            frameworks.mkdir(parents=True, exist_ok=True)
            dest = frameworks / name
            shutil.copy2(dep, dest)
            dest.chmod(0o755)
            seen[name] = dest
            queue.append(dest)

for name, dylib in seen.items():
    subprocess.run(["install_name_tool", "-id", f"@loader_path/../Frameworks/{name}", str(dylib)], check=True, stderr=subprocess.DEVNULL)
    for dep in non_system_deps(dylib):
        subprocess.run(["install_name_tool", "-change", dep, f"@loader_path/{Path(dep).name}", str(dylib)], check=True, stderr=subprocess.DEVNULL)

for target in targets:
    rel = os.path.relpath(frameworks, target.parent)
    for dep in non_system_deps(target):
        subprocess.run(["install_name_tool", "-change", dep, f"@executable_path/{rel}/{Path(dep).name}", str(target)], check=True, stderr=subprocess.DEVNULL)
PY
        fi
    fi
fi

if [ -n "$entitlements_path" ]; then
    if [ -d "$APP_BUNDLE/Contents/Frameworks" ]; then
        for dylib in "$APP_BUNDLE/Contents/Frameworks"/*.dylib; do
            [ -e "$dylib" ] || continue
            codesign --force --sign "$SIGN_ID" "$dylib"
        done
    fi
    if [ -d "$APP_BUNDLE/Contents/Helpers" ]; then
        for helper in "$APP_BUNDLE/Contents/Helpers"/*; do
            [ -e "$helper" ] || continue
            if [ -f "$helper_entitlements" ]; then
                codesign --force --sign "$SIGN_ID" --entitlements "$helper_entitlements" "$helper"
            else
                codesign --force --sign "$SIGN_ID" "$helper"
            fi
        done
    fi
    if [ -x "$APP_BUNDLE/Contents/Resources/venv/bin/python3" ]; then
        if [ -d "$APP_BUNDLE/Contents/Resources/venv/lib" ]; then
            find "$APP_BUNDLE/Contents/Resources/venv/lib" -type f \( -name '*.so' -o -name '*.dylib' \) | while IFS= read -r ext; do
                codesign --force --sign "$SIGN_ID" "$ext"
            done
        fi
        if [ -f "$helper_entitlements" ]; then
            codesign --force --sign "$SIGN_ID" --entitlements "$helper_entitlements" "$APP_BUNDLE/Contents/Resources/venv/bin/python3"
        else
            codesign --force --sign "$SIGN_ID" "$APP_BUNDLE/Contents/Resources/venv/bin/python3"
        fi
    fi
    codesign --force --sign "$SIGN_ID" --entitlements "$entitlements_path" "$APP_BUNDLE"
else
    codesign --force --sign "$SIGN_ID" --deep "$APP_BUNDLE"
fi
codesign --verify --deep --strict "$APP_BUNDLE"
printf '%s\n' "$APP_BUNDLE"
