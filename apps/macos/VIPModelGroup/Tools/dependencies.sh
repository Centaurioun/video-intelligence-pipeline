#!/bin/bash
set -eu
media(){ ffmpeg -version >/dev/null 2>&1 && ffprobe -version >/dev/null 2>&1; }
install_formula(){
  command -v brew >/dev/null || { echo "Install Homebrew first, or supply $1 manually." >&2; exit 2; }
  brew install "$1"
}
case "${1:-}" in
  --media-check) media; exit ;;
  --media-install) media || install_formula ffmpeg; media; exit ;;
  --prepare|--check) ;;
  *) echo "Use --check or --prepare <new-private-venv>" >&2; exit 2 ;;
esac
[[ $(uname -sm) == 'Darwin arm64' ]] || exit 2
for tool in git xcrun codesign; do command -v "$tool" >/dev/null || exit 2; done
xcrun swift --version
if [[ $1 == --check ]]; then
  media && command -v uv && uv python find --offline 3.13 || exit 1
  exit
fi
envdir=${2:?new absolute venv path required}
[[ $envdir == /* && ! -e $envdir && ! -L $envdir ]] || exit 2
umask 077
cd "$(dirname "$0")/../../../.."
test -f requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock
media || install_formula ffmpeg
media
command -v uv >/dev/null || install_formula uv
uv venv --python 3.13 "$envdir"
py="$envdir/bin/python"
uv pip install --python "$py" --require-hashes -r requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock
"$py" -I -B scripts/vip_mcp_additions.py > "$envdir/mcp-additions.txt"
uv pip install --python "$py" --require-hashes --no-deps -r "$envdir/mcp-additions.txt"
uv pip check --python "$py"
