# Pre-Multi-Controller Freeze and Backup Protocol

**Status:** DRAFT / planning-only. Run only after the current Issue #12 is terminal, the reconciled design is approved, and immediately before the first multi-controller pilot.

## 1. Purpose

Create an independently recoverable snapshot of the repository and relevant Git refs before experimenting with multi-controller concurrency. A branch pointer alone is not considered sufficient backup.

## 2. Required backup artifacts

The freeze consists of:

1. exact canonical `main` commit SHA;
2. annotated freeze tag pointing to that SHA;
3. verified off-repository Git bundle containing all refs;
4. SHA-256 digest of the bundle;
5. Git bundle verification output;
6. manifest recording repository/remote/freeze metadata;
7. separate inventory of local/untracked surfaces intentionally outside Git (for example local skills/toolchains/caches), with their own preservation decision.

## 3. Precondition checks

Before backup:

```bash
git status --porcelain -uall
git fetch --prune origin
git rev-parse main
git rev-parse origin/main
git merge-base --is-ancestor main origin/main
git merge-base --is-ancestor origin/main main
```

Required canonical condition:

```text
local main SHA == origin/main SHA
```

Do not auto-stash, hard reset, clean, force-push, delete untracked files, expire reflogs, or prune.

If tracked state is dirty or local/remote diverge, stop and resolve through the existing main sync protocol before freezing.

Untracked state is inventoried, not deleted.

## 4. Freeze tag

Example name:

```text
freeze/pre-multicontroller-YYYYMMDD-<shortsha>
```

Create an annotated tag containing:

- full canonical SHA;
- timestamp/timezone;
- reason: pre-multi-controller pilot recovery boundary;
- current governing issue/plan references;
- statement that tag must never be moved or force-updated.

Example command shape:

```bash
git tag -a "freeze/pre-multicontroller-YYYYMMDD-<shortsha>" <fullsha> \
  -m "Pre-multi-controller recovery boundary at <fullsha>"
```

Push the new tag normally after verification. Never force-update it.

## 5. Off-repo bundle

Choose a destination outside the repository and controller clone roots. Example:

```text
~/Backups/video-intelligence-pipeline/
```

Bundle filename:

```text
video-intelligence-pipeline-pre-multicontroller-YYYYMMDD-<shortsha>.bundle
```

Command shape:

```bash
git bundle create <bundle-path> --all
git bundle verify <bundle-path>
shasum -a 256 <bundle-path>
```

On Linux, `sha256sum` is equivalent; record exactly which command was used.

## 6. Recovery smoke check

Before declaring the backup valid, perform a non-destructive recovery check into a temporary directory outside the source repo:

```bash
git clone <bundle-path> <temporary-recovery-path>
git -C <temporary-recovery-path> rev-parse <freeze-tag>
git -C <temporary-recovery-path> fsck --full
```

Verify the recovered freeze tag resolves to the canonical full SHA.

Do not use recovered copy for ongoing work; remove only the temporary smoke-check clone after its result is recorded and no unique files exist there.

## 7. Backup manifest

After the bundle and recovery smoke check succeed, commit a manifest to canonical planning/portfolio history. Suggested path:

```text
docs/backups/pre-multicontroller-YYYYMMDD-<shortsha>.md
```

Fields:

```text
repository
origin_url
canonical_sha
freeze_tag
bundle_filename
bundle_location (local descriptive path; no secret credentials)
bundle_sha256
git_bundle_verify = PASS
recovery_clone_sha = <sha>
git_fsck = PASS
created_at
created_by/controller
untracked_local_surfaces
related authorization/plans
```

Do not commit the bundle itself if it is large. The manifest records how to identify it.

## 8. Untracked/local-only surfaces

The Git bundle does not capture untracked files or machine-local ignored toolchains.

Before pilot, explicitly inventory at least:

- `.agents/` if still untracked;
- `video-intelligence-pipeline-prompt.md` if still untracked;
- exact Python/toolchain bootstrap materials and wheelhouse;
- `.venv-gate0/` (normally reproducible and should not be copied as primary backup);
- any local controller configuration needed to reproduce model/concurrency settings.

For each local surface choose:

```text
PRESERVE_SEPARATELY
REPRODUCIBLE_FROM_MANIFEST
NOT_REQUIRED_FOR_RECOVERY
```

Never silently assume an untracked skill/toolchain is part of the Git backup.

## 9. Backup completion verdict

Only declare:

```text
PRE_MULTICONTROLLER_BACKUP_READY
```

when all are freshly verified:

- canonical local/remote equality;
- freeze tag points to exact canonical SHA;
- bundle verification passes;
- bundle SHA-256 recorded;
- recovery smoke clone resolves same SHA;
- fsck passes;
- untracked/local-only inventory has explicit disposition;
- manifest is durable.

Otherwise report:

```text
PRE_MULTICONTROLLER_BACKUP_BLOCKED_<reason>
```

The multi-controller pilot must not start from an unverified backup boundary.
