set -e
test "$(plutil -extract VIPDiscoveryWorkspace raw -o - "$1/Contents/Info.plist")" = '@bundle/scope'
! grep -q '/Users/' "$1/Contents/Resources/group.json" || exit 1
codesign --verify --deep --strict "$1"
for module in _portable_launch_agent _streaming_hash; do
    test -s "$1/Contents/Resources/application/src/vip_fvs/$module.py"
done
