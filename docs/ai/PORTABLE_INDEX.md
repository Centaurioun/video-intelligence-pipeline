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

## Managed updates and recovery

Use one private, unsynced reader directory per library on each Mac. Protect the local control file and keep it outside any incoming transfer. Its integrity and continuity are the basis of rollback protection. Never re-pair on an error. Pair once per Mac after verifying the publisher key independently.

```sh
READER="$WORK/managed-$LIB"
vip_transfer pair --reader "$READER" --public "$PUBLIC" --library "$LIB"
```

On the single publisher Mac run the following after each completed index change. It prints the directory to transfer. Copy only that directory. Keep the publisher state and signing key private and backed up separately.

```sh
vip_transfer checkpoint --reader "$READER" --state "$HOME/VIP-Discovery/personal" --key "$WORK/publisher.key"
```

The checkpoint assigns the next signed sequence and reuses the current directory for identical content. Use a single sequence authority. Standalone export defaults to sequence 1 and is intended for one-off transfers. Never mix independent counters. Older unnumbered snapshots require standalone import or a fresh publisher checkpoint.

On the recipient set SOURCE to the transferred directory. Verify the first expected version with the publisher. Subsequent activation rejects older or conflicting versions. Query uses the active version. Keep the owning model service running.

```sh
vip_transfer activate --reader "$READER" --snapshot "$SOURCE"
vip_transfer query --reader "$READER" --socket "$HOME/VIP-Discovery/personal/owner.sock" --query 'ballet dancer leaping'
vip_transfer versions --reader "$READER"
```

Versions lists valid manifest digests from the three most recent recorded slots. If the active version fails validation, obtain confirmation of the exact recovery digest before running `vip_transfer restore --reader "$READER" --digest "$DIGEST"`. Restore preserves the highest accepted sequence. An unreadable control file requires separate recovery. Older directories remain on disk. Allow room for two temporary copies during checkpoint creation. No automatic scheduling or cloud upload.

## Automatic local backups on macOS

Prefer this vault for new publishers. Use one private local vault per library, outside the media tree and outside sync folders. Use a stable release checkout and interpreter. The vault replaces the manual checkpoint sequence authority for that library. Never start a new counter with a previously distributed key and library pair. Back up the signing key separately. The database contains private unencrypted index content.

```sh
VAULT="$WORK/$LIB"
AGENT="$HOME/Library/LaunchAgents/local.vip.backup.$LIB.plist"
backup() { "$PY" -m vip_fvs.portable_backup --vault "$VAULT" "$@"; }
backup init --public "$PUBLIC" --library "$LIB"
"$PY" scripts/vip_backup_agent.py --vault "$VAULT" --state "$HOME/VIP-Discovery/personal" --key "$WORK/publisher.key" --launcher "$HOME/VIP-Discovery/storage/backup_start.py" --output "$AGENT"
launchctl bootstrap "gui/$(id -u)" "$AGENT"
backup status --public "$PUBLIC"
cat "$VAULT/watch.json"
```

The LaunchAgent runs the verified `WORKSPACE/storage/backup_start.py` launcher with `-I -B -u`, no `PYTHONPATH`, and `0o600` plist permissions; `storage/backup_start.py` and `storage/release.json` must be installed under `WORKSPACE/storage/` first (omit `--launcher` to default to `<state-parent>/storage/backup_start.py`). The agent checks immediately and every 60 seconds while logged in. It retries incomplete publications, skips access-time changes and can coalesce rapid updates. Check watch.json for the last saved sequence or retry class. Stop with `launchctl bootout "gui/$(id -u)" "$AGENT"` and move that plist outside LaunchAgents to disable at next login. Use `backup save --key "$WORK/publisher.key" --state "$HOME/VIP-Discovery/personal"` for a manual check.

Each changed package gets a signed sequence. Three versions share identical file contents, including JPEGs. The transaction verifies signed references and object hashes before deleting expired internal records and unreferenced objects. Corruption blocks rotation. Extract surviving versions into fresh destinations. Never copy a running vault database as a transfer. Allow space for a staged export and SQLite journal. Existing standalone exports and managed reader directories remain independent.

```sh
backup extract --public "$PUBLIC" --sequence "$SEQ" --destination "$WORK/export-$SEQ"
```

Transfer the extracted standalone directory and use managed activation on the recipient. A local backup and its signing key on the same disk do not protect against loss of that disk.

Repeat --reader on query to search several paired readers in one ranking. Each reader uses its own locally pinned key. Missing inputs are reported by one-based argument position in unavailable_readers. Treat a nonempty list as partial coverage. Signature and digest errors stop the query. Single-reader output remains unchanged.

## All Videos on the live personal MCP server

Call library_search with query alone to search the session's authorized, registered folders. For example, pass {"query":"ballet dancers at the barre","mode":"VIDEO","top_k":10}. To restrict to one registered folder, obtain its library_id from library_list and include it in the same call. A folder here means an indexed root. Never send an absolute path. Use MOMENT for individual windows. Follow next_cursor with the same query, mode and scope. Restart pagination after a scope or publication change. Check coverage and unavailable before describing completeness. Use each hit's library_id, generation and occurrence_id for follow-up inspection. Do not infer playback, frame or path access from search. Local transfers remain separate until explicitly authorized. In Discover, All Videos is the initial scope. Choose a folder for detailed browsing or select a combined result to inspect it in context.

## Offline visual overview

When the user authorizes local visual export, take the occurrence_id and stream_index from a signed reader result. Choose a fresh private output path outside sync. Run from the checkout with the same PYTHONPATH as above.

```sh
"$PY" -m vip_fvs.portable_previews --snapshot "$SOURCE" --public "$PUBLIC" --occurrence "$OCCURRENCE" --stream "$STREAM" --destination "$WORK/overview"
```

Open index.html locally. The sheet and horizontal strip reuse the same cached JPEG files. frames.json records each source sample with native PTS and rational timebase. The default is up to twelve samples evenly distributed by ordinal after removing exact duplicates. Short or partially cached videos may supply fewer. This does not grant MCP image disclosure. In All Videos on desktop choose Filmstrip or Contact sheet after searching. Select a result for its indexed windows, then a sample to inspect it in the source folder. Desktop captions describe indexed window intervals, not exact frame times.

## Desktop storage and MCP

Settings → Storage & Backup shows local vault versions, deduplicated payload bytes (excluding SQLite overhead), available disk space and the publisher public key. Verify latest extracts and validates a temporary reader. Restore creates a separate read-only registration with MCP off. It never replaces the publishing folder. Export to a new directory, transfer that signed directory only, and check the public key with the publisher separately. Keep the private key, live databases and reader control files off shared storage.

Import library creates a managed copy. Updates from the same key and library must advance the signed sequence. Unregister hides a copy and revokes access but retains its local data and rollback protection. A restored copy and its live original count as separate occurrences in All Videos. Use the folder picker for one library. Source playback, indexing and editing are unavailable for readers. Keep the local compatible query model running.

Grant search per reader and optionally visual access. Reconnect the MCP client after grants. Global visual disclosure must also be enabled. Restricted launchers may include explicitly approved reader IDs from portable_catalog.grants(workspace) in their session allowlist. Each call rechecks reader permissions. Never add readers to the writable registry. Use library_list, then library_search without library_id for all permitted libraries or with one ID to filter. For library_filmstrip and library_contact_sheet pass library_id, generation, source_ref (occurrence_id), and stream_index from the hit. In a scoped search take generation from the response. Filmstrip returns up to four JPEGs per page. Pass next_offset as frame_offset until null. Contact Sheet without frame_offset returns a single labeled-by-metadata grid of up to twelve samples. Explicit frame_offset requests individual images. Native PTS and timebase belong to cached samples. Missing preview data does not authorize reading originals.

For a verified release under WORKSPACE/runtime/releases, install scripts/vip_storage_start.py as WORKSPACE/storage/start.py and scripts/vip_backup_start.py as WORKSPACE/storage/backup_start.py (both private, mode 0600). Beside them write release.json containing directory (one release basename) and sha256 (independently verified release-manifest.json hash). Keep this folder private. Test with the configured interpreter before opening Settings.

```sh
printf '%s\n' '{"action":"status"}' | "$(cat "$WORKSPACE/config/python-executable")" -I -B "$WORKSPACE/storage/start.py"
```

## Assistant-managed Drive exchange

Use a single publisher. Drive transports opaque ZIPs. Never sync the active workspace, private keys, backup vault, registry, raw media, model files, or access grants. A ZIP contains potentially private previews, relative names and embeddings. Signing does not encrypt them. Confirm the intended account and folder before transferring. Never turn on link sharing implicitly.

Publisher, after the watcher reports a verified backup, set WORKSPACE, OUTBOX and the exact approved library IDs. Keep the outbox private and separate from the workspace databases. Run with the interpreter and PYTHONPATH above.

```sh
mkdir -p -m 700 "$OUTBOX"
"$PY" -m vip_fvs.portable_exchange publish "$WORKSPACE/backups" "$OUTBOX" "$LIBRARY_ID"
```

Transfer only the printed final ZIP, never temporary files. Repeat after updates. An unchanged version reuses its verified file. If the remote name already exists, verify its bytes instead of creating a duplicate. Compare SHA-256 after downloading, record a receipt outside the shared folder, and retry unconfirmed transfers on the next run. Never automatically delete old cloud copies. A locally ready package alone does not mean Drive is current.

Recipient, get the public key independently from the publisher's Settings and download the ZIP into a private folder. Keep the original ZIP intact. Use a fresh destination. Do not use a general-purpose unzipper or execute content from Drive.

```sh
"$PY" -m vip_fvs.portable_exchange receive "$ARCHIVE" "$NEW_DIRECTORY" --public "$PUBLIC"
```

Verify the reported library ID, source count and previews against the expected archive. Stop on missing or mismatched evidence. Ask before replacing an active registration. In Settings → Storage & Backup import NEW_DIRECTORY with the same key. Search and visual grants are separate and local. Reuse the same publisher and library on updates. The managed reader enforces sequence order and rejects forks. Do not reset the reader to bypass this check. Test with library_list, filtered and aggregate library_search and a contact sheet. If no originals are available, mark playback unavailable. Keep collections separate.

## Optional signed window collections

Use the same checkout and runtime as the reader. Collections travel separately from index ZIPs. Titles, original queries and selection details are private and unencrypted. Share only with explicit permission. This transfer supports window references, not point selections. It does not transfer access grants.

On the publisher, set WORKSPACE to the local installation and PRIVATE to a new private directory outside cloud sync. Stop collection edits. Check first. Only repair confirmed stale references with original files available. Repair requires a new backup path and rejects ambiguous matches. Skip the repair command if the check shows no changes.

```sh
umask 077
export PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts:$PWD"
"$PY" -B -m vip_fvs.portable_collections "$WORKSPACE" check /dev/null
"$PY" -B -m vip_fvs.portable_collections "$WORKSPACE" repair "$PRIVATE/original.sqlite3"
"$PY" -B -m vip_fvs.portable_collections "$WORKSPACE" export "$PRIVATE/collections.vip"
```

Keep the SQLite backup and publisher key local. On the recipient, register the corresponding signed libraries from the same publisher using ordinary import. Set PACKAGE to the received collections.vip file and PUBLIC to the independently verified public key in hex.

```sh
umask 077
export PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts:$PWD"
"$PY" -B -m vip_fvs.portable_collections "$WORKSPACE" import "$PACKAGE" --public "$PUBLIC"
```

An unchanged replay adds zero collections and zero references. Stop on a conflict or signature error. Preserve local edits. Reconnect MCP and check the collection details with the authorized reader grants.
