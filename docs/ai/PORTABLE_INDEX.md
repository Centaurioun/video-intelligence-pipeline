# Portable personal index CLI

Use a checkout containing these commands on both Macs, with the verified local runtime dependencies including cryptography installed. See MODEL_SETUP.md. This standalone reader requires a running local VIP model owner for text search. It never registers a folder, starts playback, grants MCP access or overwrites an active library.

Run from the repository root. Use a private local working directory outside the synced folder. Set PY to the absolute interpreter, LIB to the authorized library ID, and WORK to a fresh private path on each machine.

```sh
export PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts"
umask 077
mkdir -m 700 "$WORK"
vip_transfer() { "$PY" -m vip_fvs.portable_reader "$@"; }
```

Publisher only, once per key. Keep publisher.key private and outside the package. Confirm the printed public key independently with the recipient. Never trust a key supplied by a package.

```sh
PUBLIC=$(vip_transfer keygen --key "$WORK/publisher.key")
printf '%s\n' "$PUBLIC"
vip_transfer export --state "$HOME/VIP-Discovery/personal" --library "$LIB" --key "$WORK/publisher.key" --snapshot "$WORK/export-001"
vip_transfer backup --snapshot "$WORK/export-001" --library "$LIB" --public "$PUBLIC" --store "$WORK/backups"
vip_transfer history --store "$WORK/backups" --public "$PUBLIC" --library "$LIB"
```

Transfer only the complete export directory over an authorized private channel. The signed contents are not encrypted. They include relative names, source hashes, vectors and available JPEGs. Add --no-previews to export to omit JPEGs. No video, credentials, client permissions or model weights are required in a package. Collections are not transferred in v1.

Recipient sets PUBLIC to the independently confirmed hex key. Set SOURCE to the local copy of the export or one verified history directory. Use a new destination for each import. Confirm the intended generation separately before choosing a reader. An authentic older package can still verify.

```sh
vip_transfer import --snapshot "$SOURCE" --public "$PUBLIC" --library "$LIB" --destination "$WORK/reader-001"
vip_transfer search --snapshot "$WORK/reader-001" --public "$PUBLIC" --socket "$HOME/VIP-Discovery/personal/owner.sock" --query 'ballet dancer leaping with legs extended' --mode MOMENT --limit 10
```

Preview paths are relative to reader-001. Use PTS and rational timebase. Hits are candidates. Report missing previews. For distinct source occurrences use VIDEO. If verification fails keep the previous reader and retry with a verified package. History lists the newest three valid backups and skips corrupted snapshots. This version does not delete older files or schedule exports. Allow disk space for a complete copy per changed snapshot. Do not put a live database in a sync folder.

For an explicit multi-library query, repeat --snapshot on the search command with distinct imported directories from the same paired publisher. Only the active production model profile is accepted. Any invalid input stops the combined query. Each hit carries its library ID. Resolve JPEG paths relative to that library's imported directory. VIDEO totals count source occurrences across libraries, including duplicates. This local CLI is not an MCP grant.
