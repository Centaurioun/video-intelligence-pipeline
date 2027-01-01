#!/bin/bash
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
check(){ PATH="$d" /bin/bash dependencies.sh "$@"; }
printf '#!/bin/bash\necho called >> "%s/calls"\n' "$d" > "$d/brew"
chmod +x "$d/brew"
if check --media-check; then exit 1; fi
test ! -e "$d/calls"
if check --media-install; then exit 1; fi
test -f "$d/calls"
for t in ffmpeg ffprobe; do
  printf '#!/bin/bash\nexit 0\n' > "$d/$t"
  chmod +x "$d/$t"
done
check --media-install
test "$(wc -l < "$d/calls")" -eq 1
