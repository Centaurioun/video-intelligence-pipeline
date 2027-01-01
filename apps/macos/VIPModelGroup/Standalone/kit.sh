#!/bin/bash
set -euo pipefail
out=${1:?build directory}
commit=${2:?source commit}
team=${3:?signing team}
[[ "$commit" =~ ^[0-9a-f]{40}$ && "$team" =~ ^[A-Z0-9]{10}$ ]]
image="$out/VIP-Discovery-arm64.dmg"
[[ -s "$image" && ! -L "$image" ]]
digest=$(shasum -a 256 < "$image" | awk '{print $1}')
[[ "$digest" =~ ^[0-9a-f]{64}$ ]]
kit="$out/VIP-Kurulum"
mkdir "$kit"
for file in AI-KURULUM.md install.sh; do
    sed -e "s/@VIP_SHA256@/$digest/g" -e "s/@VIP_COMMIT@/$commit/g" \
        -e "s/@VIP_TEAM@/$team/g" "$(dirname "$0")/templates/$file" > "$kit/$file"
    grep -q "$digest" "$kit/$file"
    grep -q "$commit" "$kit/$file"
    if grep -q '@VIP_' "$kit/$file"; then exit 1; fi
done
bash -n "$kit/install.sh"
chmod 755 "$kit/install.sh"
