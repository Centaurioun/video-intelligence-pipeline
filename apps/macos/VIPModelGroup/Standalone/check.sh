set -e
test "$(plutil -extract VIPDiscoveryWorkspace raw -o - "$1/Contents/Info.plist")" = '@bundle/scope'
! grep -q '/Users/' "$1/Contents/Resources/group.json" || exit 1
codesign --verify --deep --strict "$1"
