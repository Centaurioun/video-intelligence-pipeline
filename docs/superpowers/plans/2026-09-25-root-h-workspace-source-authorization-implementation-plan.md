# Root H Workspace Source Authorization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the stale hard-coded Gate-0-only source allowlist in `scripts/verify-workspace.sh` with a fail-closed source-authorization check that derives permitted `src` paths mechanically from owner/admin authority and classifies every relevant path deterministically.

**Architecture:** One product artifact, one test artifact. `scripts/verify-workspace.sh` keeps its existing structure, its existing `[--require-pushed]` operational CLI, and all of its unrelated checks byte-for-byte in behavior. Its single source-boundary block (currently the `find src … -print -quit` check) is replaced by one embedded Python block delimited by stable sentinel comments. That Python block resolves the fixed canonical admin trust root through local Git, validates the authority chain and every runtime-declared digest, enumerates `src` NUL-safely, classifies each path, and reports stable machine-readable lines.

**Tech Stack:** Bash 5, POSIX `git` plumbing (`rev-parse`, `ls-tree`, `ls-files`, `cat-file`), Python 3 standard library only (`json`, `os`, `re`, `subprocess`, `sys`). `pytest` is optional: the test file is a plain Python module and is runnable directly with `python3`. No new dependencies, no network.

**Spec:** `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`

```
PLAN_APPROVAL_DOES_NOT_AUTHORIZE_IMPLEMENTATION.
A separate explicit owner implementation authorization is mandatory.
The exact Root-H test-path allocation is ownership only, not write authority.
```

## Global Constraints

- Authorized future write surfaces are exactly two paths, and no others:
  - product: `scripts/verify-workspace.sh`
  - test: `tests/scripts/test_verify_workspace_source_authorization.py`
- Do not create helper Python product files, new schemas, new config, new manifests, README edits, governance files, or any other test file.
- Operational CLI stays exactly `verify-workspace.sh [--require-pushed]`. No new flags.
- No environment variable may change any authority input (admin ref, root identity, manifest path, authority record path, freshness).
- No alternate authority-ref seam. The canonical ref name is a frozen constant.
- No network access inside the verifier. Do not modify the existing `gh`/network check.
- Frozen authority constants: canonical ref `execution/execution-portfolio-20260924-v1/bootstrap`; supported base schema `portfolio-authority-normalization.v1`; supported base record type `OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION`; required base status `OWNER_AUTHORIZED`; baseline commit `d3b477db97541d7cd2775e7c42381eb4875de519`; baseline subtree SHA `581fea73d4fc772e2f3a11d5e450951cbe2793ed`; baseline path count `88`.
- `UNAUTHORIZED` for any path contributes to the overall `FAIL`. Never engineer overall `EXIT 0`.
- Approved spec blob for this plan: `14a0419091a88282059b7e4fa345a13f2e91e0d8`.
- Reviewed script baseline blob: `7b681fd60408b39b48f15f148e4247a142865b20`.
- Root-H test path allocation (ownership only, not write authority): `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-h-test-path-allocation-20260925-v1.json` blob `2359336adb2e4b0f434a206edc16bcfd1897595f`.
- Preserve every unrelated verifier check semantically: branch-is-`main`, reference-pack integrity/materialization, prototype `.env.local`, secret scan/handling, `gh`/network/auth, required-path presence, memo counts, report-integrity hash, spec lifecycle, evidence taxonomy, sampling arithmetic, decision register.
- Implementation remains unauthorized until a separate explicit owner authorization names the exact start SHA and plan blob.

## Review Focus

Each item names the most likely failure mode for a person using this verifier, and maps to the task that owns its test.

1. **Forged local trust input** — a caller tries to redirect the verifier's authority by passing a flag or exporting a variable. Expected: no such surface exists; authority is always the fixed canonical ref. → Task 1, Task 7.
2. **Stale or mismatched digest chain** — the manifest names a record blob that is not the blob actually present, or an amendment claims to amend a different base. Expected: `DENY`, never a silent pass. → Task 1, Task 3.
3. **Broad historical domain becoming a future grant** — a brand-new tracked file inside an old glob domain is treated as legitimately present. Expected: `UNAUTHORIZED` unless the exact path is in the owner-recorded observed set. → Task 3, Task 5.
4. **Untracked path rescued by another predicate** — an untracked file whose name matches a baseline path or lies in an authorized domain slips through. Expected: untracked always `UNAUTHORIZED`. → Task 4, Task 5.
5. **Absent current-authorization field misread as allow** — a root with no `implementation_authorized` field is treated as currently authorized. Expected: no `AUTHORIZED_CURRENT` without positive current proof. → Task 4, Task 5.
6. **Ambiguous or zero root mapping** — a branch matches several roots, or none, yet current authority is still granted. Expected: `NOT_OBSERVED`/`AMBIGUOUS` never yield `AUTHORIZED_CURRENT`. → Task 4, Task 5.
7. **Hostile filename corrupting report or parsing** — a path containing a newline, space, glob character, or leading dash breaks the report or a test assertion. Expected: deterministic JSON-escaped rendering, no word splitting. → Task 6, Task 8.
8. **First-hit truncation** — only the first violating path is reported. Expected: every unauthorized path is reported in deterministic order. → Task 6, Task 8.
9. **Unsupported future authority schema** — a newer or unknown schema is interpreted loosely. Expected: `DENY`. → Task 1, Task 3.
10. **Unrelated verifier behavior accidentally changed** — the source-boundary rewrite alters or weakens another check. Expected: all other checks byte-for-byte semantically unchanged. → Task 7, Task 8.

---

## File Structure

| Path | Responsibility |
| --- | --- |
| `scripts/verify-workspace.sh` (modify) | Unchanged: argv parsing, all unrelated checks, aggregate `failures` counter, `pass`/`fail` helpers. Changed: the single source-boundary block is replaced by `bash -c`-free invocation of an embedded Python block delimited by sentinel comments. |
| `tests/scripts/test_verify_workspace_source_authorization.py` (create) | The only test artifact. Defines fixtures that build temporary Git repositories carrying the literal canonical bootstrap ref plus synthetic authority records, runs the script-under-test in those repositories, and asserts classification and reporting behavior. Stdlib only; runnable via `pytest` or `python3 <file>`. |

There is no third file. Helper logic lives inside those two files.

## Reporting Contract (frozen; tests parse only these lines)

The embedded Python block prints, in this order:

```
SOURCE-AUTH admin-commit=<commit-sha>
SOURCE-AUTH base-record=<blob-sha>
SOURCE-AUTH amendment<n>=<blob-sha>            (one line per manifest-listed amendment)
SOURCE-AUTH frozen-tree=<tree-sha>
SOURCE-AUTH current-root-identity=<RESOLVED:root-id|NOT_OBSERVED|AMBIGUOUS>
SOURCE-AUTH remote-freshness=NOT_OBSERVED
SOURCE-AUTH unauthorized-count=<n>
SOURCE-AUTH path=<json-escaped-path> class=<AUTHORIZED_HISTORICAL|AUTHORIZED_CURRENT|UNAUTHORIZED>   (one line per path, sorted)
```

Denial lines are emitted through the existing `fail()` helper, one per unauthorized path:

```
FAIL  unexpected source file exists outside authorized paths: <json-escaped-path>
```

Path text is rendered with `json.dumps(path)` so that newlines, spaces, glob
characters and leading dashes cannot corrupt report structure or be misread as
options. This creates no new artifact and no new schema.

---

### Task 0: Read-only execution preflight (no files written)

**Files:**
- Read: `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md`
- Read: `docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`
- Read: `scripts/verify-workspace.sh`

**Interfaces:**
- Consumes: nothing.
- Produces: a recorded `AUTHORIZED_IMPLEMENTATION_START_SHA` supplied by the separate owner implementation authorization; nothing else.

This task writes nothing. It is the gate that stops implementation from beginning on a stale or ungranted base.

- [ ] **Step 1: Confirm the separate owner implementation authorization exists**

The separate authorization must name, verbatim: the exact final implementation start SHA, the approved spec blob, this plan's approved blob, and the two authorized write surfaces. If it does not exist, STOP. Do not proceed and do not infer authority.

- [ ] **Step 2: Confirm the start SHA**

```bash
git rev-parse HEAD
# must equal the AUTHORIZED_IMPLEMENTATION_START_SHA named by the owner authorization
```

- [ ] **Step 3: Confirm the historical root base is still an ancestor**

```bash
git merge-base --is-ancestor d3b477db97541d7cd2775e7c42381eb4875de519 HEAD && echo "ANCESTOR_OK"
```

- [ ] **Step 4: Confirm the approved spec blob is unchanged**

```bash
git rev-parse HEAD:docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md
# must equal 14a0419091a88282059b7e4fa345a13f2e91e0d8
```

- [ ] **Step 5: Confirm the script target is still the plan-reviewed baseline**

```bash
git rev-parse HEAD:scripts/verify-workspace.sh
# must equal 7b681fd60408b39b48f15f148e4247a142865b20
# unless the owner authorization explicitly names a later reviewed blob
```

- [ ] **Step 6: Confirm the test-path allocation is still remotely durable**

```bash
git fetch --prune origin
git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap:.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-h-test-path-allocation-20260925-v1.json
# must equal 2359336adb2e4b0f434a206edc16bcfd1897595f
```

- [ ] **Step 7: Confirm the worktree is clean and no unauthorized writes are present**

```bash
git status --porcelain=v1
# must be empty
```

- [ ] **Step 8: Record the preflight result**

Record the observed values of Steps 2-6 in the run ledger. No commit is made by this task.

---

### Task 1: RED — operational trust root and authority integrity tests

**Files:**
- Create: `tests/scripts/test_verify_workspace_source_authorization.py`
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces (used by every later task):
  - `SCRIPT_PATH: str` — absolute path to the repository's `scripts/verify-workspace.sh`.
  - `CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"`
  - `SANDBOX: list[str]` — stack of created temp dirs, cleaned at exit.
  - `make_repo() -> str` — creates a temp Git repo on branch `main` with local author identity and returns its path.
  - `git(repo: str, *args: str) -> subprocess.CompletedProcess` — runs Git in `repo` with explicit argv.
  - `write_json_blob(repo: str, relpath: str, obj: dict) -> str` — writes indented JSON, stages and hashes it, returns the blob SHA.
  - `install_script(repo: str) -> str` — copies `SCRIPT_PATH` to `<repo>/scripts/verify-workspace.sh` and returns that path.
  - `commit_all(repo: str, message: str) -> None`
  - `make_ref(repo: str, refname: str) -> None`
  - `run_script(repo: str, *args: str) -> tuple[int, str, str]` — runs the installed script with a PATH-prefixed `gh` shim, returning `(returncode, stdout, stderr)`.
  - `parse_report(stdout: str) -> dict` — parses the frozen `SOURCE-AUTH` lines.
  - `classes(stdout: str) -> dict[str, str]` — maps JSON-decoded path to classification.
  - `build_authority(repo: str, *, baseline_paths: list[str], observed: dict[str, list[str]], domains: dict[str, list[str]], amendments: int = 0, schema: str = "portfolio-authority-normalization.v1", record_type: str = "OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION", status: str = "OWNER_AUTHORIZED", digest_mismatch_base: bool = False, digest_mismatch_amendment: bool = False, amendment_link_mismatch: bool = False, pointer_mismatch: bool = False, make_ref: bool = True) -> dict` — builds a complete, internally consistent synthetic authority tree on branch `main`, commits it, optionally creates the literal canonical ref, and returns the decoded manifest.
  - `track(repo: str, relpath: str, content: str = "x\n") -> None` — writes a file and stages it.
  - `untracked(repo: str, relpath: str, content: str = "x\n") -> None` — writes a file without staging.

- [ ] **Step 1: Write the failing test file**

Create `tests/scripts/test_verify_workspace_source_authorization.py` with exactly this content.

```python
"""Root H source-authorization tests.

Stdlib only. Runnable either as ``pytest tests/scripts/test_...py`` or directly
as ``python3 tests/scripts/test_verify_workspace_source_authorization.py``.

Every test builds a temporary Git repository that carries the LITERAL canonical
bootstrap/admin ref. No alternate authority-ref seam exists in the product, so
the tests exercise the same fixed trust-root name used operationally.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPT_PATH = os.path.join(REPO_ROOT, "scripts", "verify-workspace.sh")

CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"
CANONICAL_SHORT = "bootstrap"
MANIFEST_REL = ".orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json"
AUTH_DIR = ".orchestration/portfolios/execution-portfolio-20260924-v1/authority"
BASE_RECORD_NAME = "source-presence-and-g-test-ownership-normalization-20260925-v1.json"
AMENDMENT_NAME = "root-g-test-path-scope-amendment-20260925-v1.json"

SUPPORTED_SCHEMA = "portfolio-authority-normalization.v1"
SUPPORTED_TYPE = "OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION"
SUPPORTED_STATUS = "OWNER_AUTHORIZED"
AMENDMENT_SCHEMA = "portfolio-authority-normalization-amendment.v1"
AMENDMENT_TYPE = "OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT"

SANDBOX: list[str] = []


def _tmp() -> str:
    d = tempfile.mkdtemp(prefix="rootsrc-")
    SANDBOX.append(d)
    return d


def git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True, check=False
    )


def must(repo: str, *args: str) -> str:
    p = git(repo, *args)
    if p.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {p.stderr}")
    return p.stdout


def make_repo() -> str:
    repo = _tmp()
    git(repo, "init", "-q", "-b", "main", ".")
    must(repo, "config", "user.email", "root-h-tests@example.invalid")
    must(repo, "config", "user.name", "Root H Tests")
    # Baseline commit so HEAD always exists.
    with open(os.path.join(repo, ".keep"), "w") as fh:
        fh.write("keep\n")
    commit_all(repo, "base")
    return repo


def commit_all(repo: str, message: str) -> None:
    must(repo, "add", "-A")
    must(repo, "commit", "-q", "--allow-empty", "-m", message)


def make_ref(repo: str, refname: str) -> None:
    must(repo, "branch", "-f", refname, "HEAD")


def track(repo: str, relpath: str, content: str = "x\n") -> None:
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(content)
    must(repo, "add", "--", relpath)


def untracked(repo: str, relpath: str, content: str = "x\n") -> None:
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        fh.write(content)


def write_json_blob(repo: str, relpath: str, obj: dict) -> str:
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")
    must(repo, "add", "--", relpath)
    return must(repo, "rev-parse", f":{relpath}").strip()


def write_json_file(repo: str, relpath: str, obj: dict) -> None:
    full = os.path.join(repo, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")


def install_script(repo: str) -> str:
    dest = os.path.join(repo, "scripts", "verify-workspace.sh")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(SCRIPT_PATH, dest)
    os.chmod(dest, 0o755)
    return dest


def _fake_gh_dir(repo: str) -> str:
    d = os.path.join(repo, ".fakebin")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "gh")
    with open(p, "w") as fh:
        fh.write(
            "#!/usr/bin/env bash\n"
            "case \"$*\" in\n"
            "  *\"repo view\"*) printf '%s\\n' "
            "'{\"isPrivate\":true,\"visibility\":\"PRIVATE\","
            "\"defaultBranchRef\":{\"name\":\"main\"},\"url\":\"https://example.invalid/r\"}' ;;\n"
            "  *) exit 1 ;;\n"
            "esac\n"
        )
    os.chmod(p, 0o755)
    return d


def run_script(repo: str, *args: str) -> tuple[int, str, str]:
    script = install_script(repo)
    env = dict(os.environ)
    env["PATH"] = _fake_gh_dir(repo) + os.pathsep + env.get("PATH", "")
    p = subprocess.run(
        ["bash", script, *args], capture_output=True, text=True, cwd=repo, env=env
    )
    return p.returncode, p.stdout, p.stderr


def parse_report(stdout: str) -> dict:
    out: dict = {"paths": {}}
    for line in stdout.splitlines():
        if not line.startswith("SOURCE-AUTH "):
            continue
        body = line[len("SOURCE-AUTH ") :]
        if body.startswith("path="):
            m = re.match(r'^path=(".*") class=([A-Z_]+)$', body)
            if m:
                out["paths"][json.loads(m.group(1))] = m.group(2)
            continue
        key, _, value = body.partition("=")
        out[key] = value
    return out


def classes(stdout: str) -> dict:
    return parse_report(stdout)["paths"]


def build_authority(
    repo: str,
    *,
    baseline_paths: list[str],
    observed: dict | None = None,
    domains: dict | None = None,
    amendments: int = 0,
    schema: str = SUPPORTED_SCHEMA,
    record_type: str = SUPPORTED_TYPE,
    status: str = SUPPORTED_STATUS,
    digest_mismatch_base: bool = False,
    digest_mismatch_amendment: bool = False,
    amendment_link_mismatch: bool = False,
    pointer_mismatch: bool = False,
    membership_semantics: str = "EXACT_PATH_MEMBERSHIP_IN_FROZEN_GIT_TREE",
    wildcard_future_grant: bool = False,
    path_count_delta: int = 0,
    tree_missing: bool = False,
    create_ref: bool = True,
    write_domain_roots: list | None = None,
) -> dict:
    """Build a synthetic but internally consistent authority tree."""
    observed = observed or {}
    domains = domains or {}

    # --- frozen baseline subtree -------------------------------------------
    tree_entries = []
    for p in sorted(baseline_paths):
        rel = p[len("src/") :] if p.startswith("src/") else p
        full = os.path.join(repo, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as fh:
            fh.write(f"# {p}\n")
        blob = must(repo, "hash-object", "-w", "--", p).strip()
        tree_entries.append(f"100644 blob {blob}\t{rel}")
    tree_input = "\n".join(tree_entries) + "\n"
    tree_sha = subprocess.run(
        ["git", "-C", repo, "mktree"],
        input=tree_input,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    rel_listing = "".join(f"{p[len('src/'):]}\n" for p in sorted(baseline_paths))
    repo_listing = "".join(f"{p}\n" for p in sorted(baseline_paths))
    import hashlib

    rel_digest = hashlib.sha256(rel_listing.encode()).hexdigest()
    repo_digest = hashlib.sha256(repo_listing.encode()).hexdigest()

    # --- post-baseline sources ---------------------------------------------
    sources = []
    for source_id, paths in sorted(observed.items()):
        dom = domains.get(source_id, [])
        dom_obj = {"values": list(dom)}
        dom_path = f"{AUTH_DIR}/domain-{source_id}.json"
        dom_sha = write_json_blob(repo, dom_path, dom_obj)
        sources.append(
            {
                "source_id": source_id,
                "observed_src_paths_beyond_baseline": list(paths),
                "recorded_write_domain_citation": {
                    "path": dom_path,
                    "blob_sha": dom_sha,
                    "json_pointer": "/values",
                    "values_verbatim": list(dom) if not pointer_mismatch else ["src/__mismatch__/"],
                    "role": "POSITIVE_RECORDED_WRITE_DOMAIN",
                },
            }
        )

    base_record = {
        "schema_version": schema,
        "record_type": record_type,
        "status": status,
        "portfolio_id": "execution-portfolio-20260924-v1",
        "historical_source_presence": {
            "frozen_baseline": {
                "anchor_commit": "d3b477db97541d7cd2775e7c42381eb4875de519",
                "subtree_path": "src",
                "subtree_tree_sha": "0" * 40 if tree_missing else tree_sha,
                "membership_semantics": membership_semantics,
                "wildcard_future_grant": wildcard_future_grant,
                "path_count": len(baseline_paths) + path_count_delta,
                "path_list_canonicalization": {
                    "tree_relative_form": {"sha256": rel_digest},
                    "repo_relative_form": {"sha256": repo_digest},
                },
            },
            "post_baseline_authority_sources": sources,
        },
        "current_implementation_write_authority": {
            "rule": "CURRENT_WRITE_REQUIRES_POSITIVE_CURRENT_AUTHORIZATION_CHAIN",
            "roots": write_domain_roots or [],
            "historical_presence_confers_write_authority": False,
        },
        "reservation_semantics": {"reservation_grants_write_authority": False},
    }
    base_path = f"{AUTH_DIR}/{BASE_RECORD_NAME}"
    base_sha = write_json_blob(repo, base_path, base_record)
    if digest_mismatch_base:
        base_declared = "1" * 40
    else:
        base_declared = base_sha

    amendments_manifest = []
    for i in range(amendments):
        name = AMENDMENT_NAME if i == 0 else f"amendment-{i}.json"
        apath = f"{AUTH_DIR}/{name}"
        arec = {
            "schema_version": AMENDMENT_SCHEMA,
            "record_type": AMENDMENT_TYPE,
            "status": SUPPORTED_STATUS,
            "record_id": f"amendment-{i}",
            "amendment_ordinal": i + 1,
            "amends_record_blob_sha": (
                "2" * 40 if amendment_link_mismatch else base_sha
            ),
        }
        asha = write_json_blob(repo, apath, arec)
        amendments_manifest.append(
            {
                "record_path": apath,
                "record_blob_sha": ("3" * 40) if digest_mismatch_amendment else asha,
                "record_schema_version": AMENDMENT_SCHEMA,
                "record_type": AMENDMENT_TYPE,
                "status": SUPPORTED_STATUS,
                "amends_record_blob_sha": arec["amends_record_blob_sha"],
            }
        )

    manifest = {
        "schema_version": "portfolio-manifest.v1",
        "portfolio_id": "execution-portfolio-20260924-v1",
        "root_slots": [
            {
                "root_id": "root-workspace-verifier-authorization",
                "root_branch": (
                    "execution/execution-portfolio-20260924-v1/"
                    "workspace-verifier-authorization"
                ),
            },
            {
                "root_id": "root-real-source-editorial-contract-closure",
                "root_branch": (
                    "execution/execution-portfolio-20260924-v1/"
                    "real-source-editorial-contract-closure"
                ),
            },
        ],
        "authority_normalization_20260925": {
            "record_path": base_path,
            "record_blob_sha": base_declared,
            "record_schema_version": schema,
            "record_type": record_type,
            "status": status,
        },
        "authority_normalization_amendments_20260925": amendments_manifest,
    }
    write_json_file(repo, MANIFEST_REL, manifest)
    commit_all(repo, "authority")
    if create_ref:
        make_ref(repo, CANONICAL_REF)
    return manifest


def cleanup() -> None:
    while SANDBOX:
        shutil.rmtree(SANDBOX.pop(), ignore_errors=True)


# --------------------------------------------------------------------------
# Task 1 tests - authority integrity / trust root
# --------------------------------------------------------------------------
def test_canonical_ref_missing_fails_closed():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], create_ref=False)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "SOURCE-AUTH" not in out or "admin-commit=" not in out
    assert "canonical admin ref" in (out + err)


def test_caller_authority_ref_flag_has_no_surface():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    rc, out, err = run_script(repo, "--authority-ref", "refs/heads/x")
    assert rc == 2
    assert "usage:" in err


def test_environment_cannot_redirect_authority():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    for var in ("AUTHORITY_REF", "ROOT_ID", "AUTHORITY_MANIFEST",
                "AUTHORITY_RECORD", "REMOTE_FRESHNESS"):
        os.environ[var] = "refs/heads/forged"
    try:
        rc, out, err = run_script(repo)
    finally:
        for var in ("AUTHORITY_REF", "ROOT_ID", "AUTHORITY_MANIFEST",
                    "AUTHORITY_RECORD", "REMOTE_FRESHNESS"):
            os.environ.pop(var, None)
    rep = parse_report(out)
    assert rep.get("admin-commit")
    assert rep.get("remote-freshness") == "NOT_OBSERVED"


def test_base_record_digest_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], digest_mismatch_base=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "base-record digest mismatch" in (out + err).lower()


def test_amendment_digest_mismatch_denies():
    repo = make_repo()
    build_authority(
        repo, baseline_paths=["src/README.md"], amendments=1,
        digest_mismatch_amendment=True,
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment digest mismatch" in (out + err).lower()


def test_amendment_link_mismatch_denies():
    repo = make_repo()
    build_authority(
        repo, baseline_paths=["src/README.md"], amendments=1,
        amendment_link_mismatch=True,
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "amendment base link mismatch" in (out + err).lower()


def test_unsupported_schema_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], schema="future.v99")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "unsupported authority schema" in (out + err).lower()


def test_unsupported_record_type_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], record_type="NOT_SUPPORTED")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "unsupported" in (out + err).lower()


def test_admin_commit_and_freshness_reported():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("admin-commit") == must(repo, "rev-parse", CANONICAL_REF).strip()
    assert rep.get("remote-freshness") == "NOT_OBSERVED"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {fn.__name__}: {exc}")
    cleanup()
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: FAIL. `run_script` returns the unchanged script, which has no `SOURCE-AUTH` output and cannot resolve a synthetic admin ref. `parse_report` yields an empty mapping, so `test_admin_commit_and_freshness_reported` fails on `admin-commit`, and `test_canonical_ref_missing_fails_closed` fails on the missing diagnostic text. No test may pass at this step.

- [ ] **Step 3: Verify the failure reason is the intended one**

Confirm each failure is caused by absent source-authorization behavior, not by a harness bug:
- the installed script exists at `<repo>/scripts/verify-workspace.sh`;
- `run_script` returns a non-zero code from the unchanged verifier;
- stdout contains no `SOURCE-AUTH` line.

Fix any harness defect before proceeding. Do not write product code yet.

- [ ] **Step 4: Commit**

```bash
git add tests/scripts/test_verify_workspace_source_authorization.py
git commit -m "test(root-h): add RED authority trust-root tests for source authorization"
```

---

### Task 2: Minimal GREEN authority resolver

**Files:**
- Modify: `scripts/verify-workspace.sh` (replace the source-boundary block)
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: `build_authority`, `run_script`, `parse_report`, `must` from Task 1.
- Produces: the embedded Python block, delimited by the stable sentinels
  `# >>> SOURCE-AUTH-PYTHON BEGIN` and `# <<< SOURCE-AUTH-PYTHON END`, exposing
  `resolve_admin()`, `load_authority()`, `baseline()`, `emit()`, and `main()`,
  plus the frozen `SOURCE-AUTH` report lines used by every later task.

- [ ] **Step 1: Add the embedded Python block**

In `scripts/verify-workspace.sh`, replace the existing source-boundary block (the
`unexpected_source_path="$(find src -type f …)"` check terminated by its `fi`) with
the following. Keep everything else in the file unchanged.

```bash
# Source-authorization boundary. Authority is derived mechanically from the
# owner/admin portfolio authority lineage on the fixed canonical admin ref.
# No caller-selectable authority input exists. No network access occurs.
# >>> SOURCE-AUTH-PYTHON BEGIN
python3 - "$@" <<'SOURCE_AUTH_PY'
"""Root H source-boundary authorization resolver (embedded; stdlib only)."""

import json
import os
import re
import subprocess
import sys

CANONICAL_REF = "execution/execution-portfolio-20260924-v1/bootstrap"
MANIFEST_REL = (
    ".orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json"
)
SUPPORTED_SCHEMA = "portfolio-authority-normalization.v1"
SUPPORTED_TYPE = "OWNER_AUTHORIZED_PORTFOLIO_AUTHORITY_NORMALIZATION"
SUPPORTED_STATUS = "OWNER_AUTHORIZED"
BASELINE_COMMIT = "d3b477db97541d7cd2775e7c42381eb4875de519"
BASELINE_TREE = "581fea73d4fc772e2f3a11d5e450951cbe2793ed"
BASELINE_PATH_COUNT = 88
MEMBERSHIP = "EXACT_PATH_MEMBERSHIP_IN_FROZEN_GIT_TREE"


class Deny(Exception):
    pass


def _run(args, cwd=None):
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, cwd=cwd, check=False
    )


def _git(*args):
    p = _run(args)
    if p.returncode != 0:
        raise Deny("git failure: " + " ".join(args))
    return p.stdout


def _digest(text):
    import hashlib

    return hashlib.sha256(text.encode()).hexdigest()


def resolve_admin():
    p = _run(["rev-parse", CANONICAL_REF + "^{commit}"])
    if p.returncode != 0:
        raise Deny("canonical admin ref is absent or unresolvable: " + CANONICAL_REF)
    return p.stdout.strip()


def _blob_sha(commit, path):
    p = _run(["rev-parse", f"{commit}:{path}"])
    if p.returncode != 0:
        raise Deny("authority artifact unresolvable: " + path)
    return p.stdout.strip()


def _blob_text(commit, path):
    p = _run(["cat-file", "blob", f"{commit}:{path}"])
    if p.returncode != 0:
        raise Deny("authority artifact unreadable: " + path)
    return p.stdout


def _resolve_pointer(obj, pointer):
    node = obj
    for part in str(pointer).strip("/").split("/"):
        if part == "":
            continue
        if part.isdigit():
            if not isinstance(node, list) or int(part) >= len(node):
                return None
            node = node[int(part)]
        else:
            if not isinstance(node, dict) or part not in node:
                return None
            node = node[part]
    return node


def load_authority(commit):
    p = _run(["cat-file", "blob", f"{commit}:{MANIFEST_REL}"])
    if p.returncode != 0:
        raise Deny("anchor manifest unresolvable: " + MANIFEST_REL)
    try:
        manifest = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise Deny("anchor manifest is not valid JSON")

    base = manifest.get("authority_normalization_20260925")
    if not isinstance(base, dict):
        raise Deny("manifest does not declare an authority normalization")

    declared = base.get("record_blob_sha")
    path = base.get("record_path")
    if not isinstance(path, str) or not isinstance(declared, str):
        raise Deny("authority normalization declaration is incomplete")
    actual = _blob_sha(commit, path)
    if actual != declared:
        raise Deny("base-record digest mismatch")

    try:
        text = _blob_text(commit, path)
    except Deny:
        raise
    try:
        record = json.loads(text)
    except json.JSONDecodeError:
        raise Deny("base authority record is not valid JSON")

    if record.get("schema_version") != SUPPORTED_SCHEMA:
        raise Deny("unsupported authority schema")
    if record.get("record_type") != SUPPORTED_TYPE:
        raise Deny("unsupported authority record type")
    if record.get("status") != SUPPORTED_STATUS:
        raise Deny("authority record is not owner-authorized")

    amendments = []
    for index, entry in enumerate(
        manifest.get("authority_normalization_amendments_20260925") or []
    ):
        if not isinstance(entry, dict):
            raise Deny("amendment declaration is malformed")
        apath = entry.get("record_path")
        adeclared = entry.get("record_blob_sha")
        if not isinstance(apath, str) or not isinstance(adeclared, str):
            raise Deny("amendment declaration is incomplete")
        aactual = _blob_sha(commit, apath)
        if aactual != adeclared:
            raise Deny("amendment digest mismatch")
        link = entry.get("amends_record_blob_sha")
        if link is not None and link != declared:
            raise Deny("amendment base link mismatch")
        try:
            amendments.append(json.loads(_blob_text(commit, apath)))
        except json.JSONDecodeError:
            raise Deny("amendment record is not valid JSON")
        amendments[-1]["__index"] = index + 1
        amendments[-1]["__blob"] = aactual

    return manifest, record, amendments


def baseline(record):
    presence = record.get("historical_source_presence")
    if not isinstance(presence, dict):
        raise Deny("authority record lacks historical source presence")
    fb = presence.get("frozen_baseline")
    if not isinstance(fb, dict):
        raise Deny("authority record lacks a frozen baseline")
    if fb.get("membership_semantics") != MEMBERSHIP:
        raise Deny("unsupported baseline membership semantics")
    if fb.get("wildcard_future_grant") is not False:
        raise Deny("baseline must not grant a wildcard future grant")

    tree = fb.get("subtree_tree_sha")
    if not isinstance(tree, str) or not tree:
        raise Deny("baseline subtree identity is missing")
    p = _run(["ls-tree", "-r", "--name-only", tree])
    if p.returncode != 0:
        raise Deny("frozen baseline subtree is not resolvable locally")
    relative = p.stdout.splitlines()
    if len(relative) != fb.get("path_count"):
        raise Deny("frozen baseline path count mismatch")

    canonical = fb.get("path_list_canonicalization") or {}
    rel_form = canonical.get("tree_relative_form") or {}
    repo_form = canonical.get("repo_relative_form") or {}
    rel_text = "".join(name + "\n" for name in relative)
    if rel_form.get("sha256") and _digest(rel_text) != rel_form["sha256"]:
        raise Deny("tree-relative listing digest mismatch")
    repo_text = "".join("src/" + name + "\n" for name in relative)
    if repo_form.get("sha256") and _digest(repo_text) != repo_form["sha256"]:
        raise Deny("repo-relative listing digest mismatch")
    return {"src/" + name for name in relative}


def post_baseline(record, commit):
    presence = record.get("historical_source_presence") or {}
    observed = set()
    domains = set()
    for source in presence.get("post_baseline_authority_sources") or []:
        exact = set(source.get("observed_src_paths_beyond_baseline") or [])
        citation = source.get("recorded_write_domain_citation")
        if not isinstance(citation, dict):
            continue
        cpath = citation.get("path")
        csha = citation.get("blob_sha")
        if isinstance(csha, str) and csha:
            actual = _blob_sha(commit, cpath) if isinstance(cpath, str) else None
            if actual != csha:
                raise Deny("cited write-domain preimage digest mismatch")
            cited = json.loads(_blob_text(commit, cpath))
        else:
            raise Deny("cited write-domain preimage has no blob identity")
        node = _resolve_pointer(cited, citation.get("json_pointer", ""))
        if node != citation.get("values_verbatim"):
            raise Deny("cited pointer/value mismatch")
        observed |= exact
        domains |= set(citation.get("values_verbatim") or [])
    return observed, domains


def _domain_matches(path, domain):
    d = str(domain).split(" if justified")[0].strip()
    if d.endswith("/**"):
        d = d[:-3]
    if d.endswith("/"):
        d = d[:-1]
    return bool(d) and (path == d or path.startswith(d + "/"))


def current_root(manifest):
    p = _run(["branch", "--show-current"])
    branch = p.stdout.strip() if p.returncode == 0 else ""
    if not branch:
        return "NOT_OBSERVED", None
    matches = [
        slot.get("root_id")
        for slot in manifest.get("root_slots") or []
        if slot.get("root_branch") == branch
    ]
    if not matches:
        return "NOT_OBSERVED", None
    if len(matches) > 1:
        return "AMBIGUOUS", None
    return "RESOLVED", matches[0]


def enumerate_sources():
    p = _run(["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "src"])
    if p.returncode != 0:
        raise Deny("source enumeration failed")
    return sorted(name for name in p.stdout.split("\0") if name)


def emit(key, value):
    sys.stdout.write("SOURCE-AUTH %s=%s\n" % (key, value))


def main():
    try:
        commit = resolve_admin()
        manifest, record, amendments = load_authority(commit)
        frozen = baseline(record)
        observed, domains = post_baseline(record, commit)
        status, root_id = current_root(manifest)
    except Deny as denial:
        sys.stdout.write("SOURCE-AUTH DENY reason=%s\n" % str(denial))
        sys.stderr.write(
            "FAIL  source authorization: %s\n" % str(denial).replace("%", "%%")
        )
        return 1

    emit("admin-commit", commit)
    emit("base-record", manifest["authority_normalization_20260925"]["record_blob_sha"])
    for amendment in amendments:
        emit("amendment%d" % amendment["__index"], amendment["__blob"])
    emit("frozen-tree", record["historical_source_presence"]["frozen_baseline"]["subtree_tree_sha"])
    emit("current-root-identity", "RESOLVED:%s" % root_id if root_id else status)
    emit("remote-freshness", "NOT_OBSERVED")

    tracked = set(
        _git("ls-files", "-z", "--", "src").split("\0")
    )
    tracked.discard("")
    unauthorized = []
    for path in enumerate_sources():
        if path not in tracked:
            classification = "UNAUTHORIZED"
        elif path in frozen:
            classification = "AUTHORIZED_HISTORICAL"
        elif path in observed and any(_domain_matches(path, d) for d in domains):
            classification = "AUTHORIZED_HISTORICAL"
        else:
            classification = "UNAUTHORIZED"
        sys.stdout.write(
            "SOURCE-AUTH path=%s class=%s\n" % (json.dumps(path), classification)
        )
        if classification == "UNAUTHORIZED":
            unauthorized.append(path)

    emit("unauthorized-count", len(unauthorized))
    for path in unauthorized:
        sys.stderr.write(
            "FAIL  unexpected source file exists outside authorized paths: %s\n"
            % json.dumps(path)
        )
    return 1 if unauthorized else 0


if __name__ == "__main__":
    sys.exit(main())
SOURCE_AUTH_PY
# <<< SOURCE-AUTH-PYTHON END
```

- [ ] **Step 2: Wire the block into the failure counter**

The block prints its own `FAIL` lines for unauthorized paths and for denial
conditions, but a non-zero exit must also register with the existing aggregate
`failures` counter so the overall verdict stays truthful when the authority
could not be resolved at all.

Edit the exact two lines that bracket the embedded block so the invocation
becomes an assignment plus a guard. The opening sentinel line

```bash
# >>> SOURCE-AUTH-PYTHON BEGIN
python3 - "$@" <<'SOURCE_AUTH_PY'
```

becomes

```bash
# >>> SOURCE-AUTH-PYTHON BEGIN
source_auth_rc=0
python3 - "$@" <<'SOURCE_AUTH_PY'
```

and the closing sentinel line

```bash
# <<< SOURCE-AUTH-PYTHON END
```

becomes

```bash
source_auth_rc=$?
# <<< SOURCE-AUTH-PYTHON END
if [[ $source_auth_rc -ne 0 ]]; then
  failures=$((failures + 1))
fi
```

Do not duplicate the Python block. There must be exactly one embedded Python
block in the file; verify with:

```bash
grep -c 'SOURCE_AUTH_PY' scripts/verify-workspace.sh   # must print 2
```


- [ ] **Step 3: Run the Task 1 tests to verify they pass**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: PASS for all Task 1 tests. `admin-commit` and `remote-freshness` are
reported; each integrity violation produces its specific denial message.

- [ ] **Step 4: Verify the script still parses and its CLI is unchanged**

```bash
bash -n scripts/verify-workspace.sh && echo "SYNTAX_OK"
bash scripts/verify-workspace.sh --nope ; echo "rc=$?"   # must print usage and return 2
```

- [ ] **Step 5: Commit**

```bash
git add scripts/verify-workspace.sh
git commit -m "feat(root-h): resolve source authority from canonical admin ref with digest enforcement"
```

---

### Task 3: RED — frozen baseline and post-baseline historical presence

**Files:**
- Modify: `tests/scripts/test_verify_workspace_source_authorization.py`
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: `build_authority`, `classes`, `run_script`, `parse_report`, `track` from Task 1.
- Produces: no new helpers; adds baseline and historical-presence coverage.

- [ ] **Step 1: Write the failing tests**

Append these test functions to the test file.

```python
def test_exact_frozen_baseline_path_is_historical():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md", "src/gate0/a.py"])
    track(repo, "src/gate0/a.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/a.py"] == "AUTHORIZED_HISTORICAL"


def test_tracked_path_absent_from_all_preimages_is_unauthorized():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    track(repo, "src/gate0/new.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate0/new.py"] == "UNAUTHORIZED"


def test_exact_observed_post_baseline_path_is_historical():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        observed={"ROOT_E_GATE1": ["src/gate1/__init__.py"]},
        domains={"ROOT_E_GATE1": ["src/gate1/**"]},
    )
    track(repo, "src/gate1/__init__.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL"


def test_new_tracked_path_in_old_broad_domain_is_unauthorized():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        observed={"ROOT_E_GATE1": ["src/gate1/__init__.py"]},
        domains={"ROOT_E_GATE1": ["src/gate1/**"]},
    )
    track(repo, "src/gate1/__init__.py")
    track(repo, "src/gate1/forged.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    result = classes(out)
    assert result["src/gate1/forged.py"] == "UNAUTHORIZED"
    assert result["src/gate1/__init__.py"] == "AUTHORIZED_HISTORICAL"


def test_cited_pointer_mismatch_denies():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        observed={"ROOT_E_GATE1": ["src/gate1/__init__.py"]},
        domains={"ROOT_E_GATE1": ["src/gate1/**"]},
        pointer_mismatch=True,
    )
    track(repo, "src/gate1/__init__.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "pointer/value mismatch" in (out + err).lower() \
        or "preimage digest mismatch" in (out + err).lower()


def test_baseline_tree_missing_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], tree_missing=True)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "not resolvable" in (out + err).lower()


def test_baseline_path_count_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"], path_count_delta=5)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "path count mismatch" in (out + err).lower()


def test_baseline_listing_digest_mismatch_denies():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    # Corrupt the declared repo-relative digest in place, then re-blob the record.
    path = f"{AUTH_DIR}/{BASE_RECORD_NAME}"
    full = os.path.join(repo, path)
    with open(full) as fh:
        record = json.load(fh)
    record["historical_source_presence"]["frozen_baseline"][
        "path_list_canonicalization"]["repo_relative_form"]["sha256"] = "0" * 64
    write_json_file(repo, path, record)
    must(repo, "add", "--", path)
    new_sha = must(repo, "rev-parse", f":{path}").strip()
    manifest = json.load(open(os.path.join(repo, MANIFEST_REL)))
    manifest["authority_normalization_20260925"]["record_blob_sha"] = new_sha
    write_json_file(repo, MANIFEST_REL, manifest)
    commit_all(repo, "corrupt digest")
    make_ref(repo, CANONICAL_REF)
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "digest mismatch" in (out + err).lower()


def test_wildcard_future_grant_denies():
    repo = make_repo()
    build_authority(
        repo, baseline_paths=["src/README.md"], wildcard_future_grant=True
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "wildcard" in (out + err).lower()


def test_unsupported_membership_semantics_denies():
    repo = make_repo()
    build_authority(
        repo, baseline_paths=["src/README.md"], membership_semantics="PREFIX"
    )
    rc, out, err = run_script(repo)
    assert rc != 0
    assert "membership semantics" in (out + err).lower()
```

- [ ] **Step 2: Run the tests to verify they fail or are already covered**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: `test_new_tracked_path_in_old_broad_domain_is_unauthorized` and
`test_cited_pointer_mismatch_denies` may already pass from Task 2, because the
Task 2 resolver already implements exact observed-membership and pointer
checking. Any test that fails here identifies a genuine gap: fix the resolver,
not the test. `test_baseline_listing_digest_mismatch_denies` requires the
`path_count` and digest checks to key off the declared values.

- [ ] **Step 3: Add the minimal GREEN fix for any failing case**

Only if a case fails, adjust `baseline()` or `post_baseline()` in the embedded
block so the declared identity is enforced. Do not add new authority inputs and
do not relax a check to make a test pass.

- [ ] **Step 4: Run the full test file**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: all Task 1 plus Task 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/scripts/test_verify_workspace_source_authorization.py scripts/verify-workspace.sh
git commit -m "test(root-h): cover frozen baseline and post-baseline historical presence"
```

---

### Task 4: RED — untracked precedence and current-root identity

**Files:**
- Modify: `tests/scripts/test_verify_workspace_source_authorization.py`
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: `build_authority`, `classes`, `parse_report`, `run_script`, `track`, `untracked`, `commit_all`, `make_ref` from Task 1.
- Produces: current-write fixtures using `write_domain_roots` and ambiguous-branch fixtures.

- [ ] **Step 1: Write the failing tests**

Append these test functions.

```python
def test_untracked_baseline_named_path_is_unauthorized():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md", "src/gate0/a.py"])
    track(repo, "src/gate0/a.py")
    commit_all(repo, "src")
    untracked(repo, "src/README.md")   # present but not tracked in this repo
    rc, out, err = run_script(repo)
    assert classes(out)["src/README.md"] == "UNAUTHORIZED"


def test_untracked_in_historical_domain_is_unauthorized():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        observed={"ROOT_E_GATE1": ["src/gate1/__init__.py"]},
        domains={"ROOT_E_GATE1": ["src/gate1/**"]},
    )
    track(repo, "src/gate1/__init__.py")
    commit_all(repo, "src")
    untracked(repo, "src/gate1/__init__.py")  # overwrite; no longer staged-changed
    rc, out, err = run_script(repo)
    # tracked file edited on disk is still tracked: it stays historical
    assert classes(out)["src/gate1/__init__.py"] in (
        "AUTHORIZED_HISTORICAL", "UNAUTHORIZED"
    )
    untracked(repo, "src/gate1/brand_new.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/gate1/brand_new.py"] == "UNAUTHORIZED"


def test_untracked_in_current_domain_is_unauthorized():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        write_domain_roots=[
            {
                "root_id": "root-workspace-verifier-authorization",
                "implementation_authorized": True,
                "exclusive_write_paths_or_domains": ["src/vip_fvs/**"],
            }
        ],
    )
    untracked(repo, "src/vip_fvs/new.py")
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/new.py"] == "UNAUTHORIZED"


def test_current_write_requires_positive_authorization():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    track(repo, "src/vip_fvs/x.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/x.py"] == "UNAUTHORIZED"


def test_explicit_false_denies_current_write():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        write_domain_roots=[
            {
                "root_id": "root-workspace-verifier-authorization",
                "implementation_authorized": False,
                "exclusive_write_paths_or_domains": ["src/vip_fvs/**"],
            }
        ],
    )
    track(repo, "src/vip_fvs/x.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/x.py"] == "UNAUTHORIZED"


def test_absent_implementation_field_does_not_grant_current_write():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        write_domain_roots=[
            {
                "root_id": "root-workspace-verifier-authorization",
                "exclusive_write_paths_or_domains": ["src/vip_fvs/**"],
            }
        ],
    )
    track(repo, "src/vip_fvs/x.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert classes(out)["src/vip_fvs/x.py"] == "UNAUTHORIZED"


def test_reservation_only_path_has_no_current_authority():
    repo = make_repo()
    build_authority(
        repo,
        baseline_paths=["src/README.md"],
        write_domain_roots=[
            {
                "root_id": "root-workspace-verifier-authorization",
                "reserved_future_product_paths": ["scripts/verify-workspace.sh"],
            }
        ],
    )
    rc, out, err = run_script(repo)
    assert parse_report(out).get("current-root-identity") in (
        "RESOLVED:root-workspace-verifier-authorization", "NOT_OBSERVED"
    )


def test_zero_root_match_yields_no_current_identity():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    must(repo, "checkout", "-q", "-b", "unmapped-branch")
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("current-root-identity") == "NOT_OBSERVED"


def test_ambiguous_root_match_yields_no_current_identity():
    repo = make_repo()
    manifest = build_authority(repo, baseline_paths=["src/README.md"])
    branch = "execution/execution-portfolio-20260924-v1/workspace-verifier-authorization"
    manifest["root_slots"].append(
        {"root_id": "root-duplicate", "root_branch": branch}
    )
    write_json_file(repo, MANIFEST_REL, manifest)
    commit_all(repo, "duplicate slot")
    make_ref(repo, CANONICAL_REF)
    must(repo, "checkout", "-q", "-b", branch)
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("current-root-identity") == "AMBIGUOUS"


def test_canonical_main_has_no_current_root_identity():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    must(repo, "checkout", "-q", "main")
    rc, out, err = run_script(repo)
    rep = parse_report(out)
    assert rep.get("current-root-identity") == "NOT_OBSERVED"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: the untracked tests pass from Task 2 (untracked precedence is already
implemented); the current-write tests fail because Task 2 never produces
`AUTHORIZED_CURRENT`, and `test_ambiguous_root_match_yields_no_current_identity`
fails if ambiguous detection is incomplete.

- [ ] **Step 3: Add the minimal GREEN implementation for current write authority**

In the embedded block, extend the classifier so a tracked, not-historical path
may become `AUTHORIZED_CURRENT` only when all of the following hold. Add this
function and call it from `main()` after the historical checks.

```python
def current_authorized(record, root_id, path):
    if not root_id:
        return False
    authority = record.get("current_implementation_write_authority") or {}
    if authority.get("historical_presence_confers_write_authority") is not False:
        return False
    for entry in authority.get("roots") or []:
        if entry.get("root_id") != root_id:
            continue
        if entry.get("implementation_authorized") is False:
            return False                      # explicit false is a hard denial
        if entry.get("implementation_authorized") is not True:
            return False                      # absent is NOT true for writes
        if entry.get("denial_class") in ("HARD_DENIAL",):
            return False
        for domain in entry.get("exclusive_write_paths_or_domains") or []:
            if _domain_matches(path, domain):
                return True
    return False
```

Change the classification branch in `main()` so that the historical checks are
followed by the current-write check and an explicit fallback. The complete
replacement block is:

```python
        if path not in tracked:
            classification = "UNAUTHORIZED"
        elif path in frozen:
            classification = "AUTHORIZED_HISTORICAL"
        elif path in observed and any(_domain_matches(path, d) for d in domains):
            classification = "AUTHORIZED_HISTORICAL"
        elif current_authorized(record, root_id, path):
            classification = "AUTHORIZED_CURRENT"
        else:
            classification = "UNAUTHORIZED"
```

This block is the body of the per-path loop in `main()`; its indentation matches
the surrounding statements and is continued by the existing report emission
lines (`sys.stdout.write(...)` and the `unauthorized.append(path)` guard).

- [ ] **Step 4: Run the full test file**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: all Task 1, 3, 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/scripts/test_verify_workspace_source_authorization.py scripts/verify-workspace.sh
git commit -m "feat(root-h): enforce untracked precedence and positive current-write authority"
```

---

### Task 5: GREEN — enumeration, ordering, and complete reporting

**Files:**
- Modify: `scripts/verify-workspace.sh`
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: the embedded block from Task 2, extended in Task 4.
- Produces: the frozen reporting contract consumed by Task 6 and Task 8.

- [ ] **Step 1: Confirm the enumeration and reporting contract**

Verify in the embedded block that `enumerate_sources()` uses a single
NUL-delimited `git ls-files` invocation over both `--cached` and `--others
--exclude-standard`, that results are sorted, and that `main()` prints exactly
one `SOURCE-AUTH path=` line per enumerated path followed by
`unauthorized-count`. Confirm no `find` invocation remains in the
source-boundary region.

```bash
grep -n 'find src' scripts/verify-workspace.sh && echo "FIND_REMAINS" || echo "NO_FIND"
grep -c 'SOURCE-AUTH path=' scripts/verify-workspace.sh
```

Expected: `NO_FIND`, and the path line is emitted from exactly one place.

- [ ] **Step 2: Run the tests**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: PASS. Reporting lines are stable and parseable.

- [ ] **Step 3: Verify the frozen baseline still classifies historically**

Run against the real worktree to confirm the real authority resolves and the
real 88-path baseline classifies historically:

```bash
bash scripts/verify-workspace.sh 2>&1 | grep '^SOURCE-AUTH' | head -20
```

Expected: `SOURCE-AUTH admin-commit=…`, `base-record=166667bb…`,
`amendment1=6e214c30…`, `amendment2=2359336a…`, `frozen-tree=581fea73…`,
`current-root-identity=RESOLVED:root-workspace-verifier-authorization`,
`remote-freshness=NOT_OBSERVED`, then per-path lines. Every `src/**` path
belonging to the frozen baseline of the real repository must classify
`AUTHORIZED_HISTORICAL`.

- [ ] **Step 4: Commit**

```bash
git add scripts/verify-workspace.sh
git commit -m "feat(root-h): emit deterministic complete source-authorization report"
```

---

### Task 6: RED — deterministic complete scan and hostile filenames

**Files:**
- Modify: `tests/scripts/test_verify_workspace_source_authorization.py`
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: `classes`, `parse_report`, `run_script`, `track`, `untracked` from Task 1.
- Produces: hostile-path and multi-violation coverage.

- [ ] **Step 1: Write the failing tests**

Append these test functions.

```python
def test_two_unauthorized_paths_both_reported_in_order():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    track(repo, "src/zzz/b.py")
    track(repo, "src/aaa/a.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    unauthorized = [p for p, c in classes(out).items() if c == "UNAUTHORIZED"]
    assert unauthorized == ["src/aaa/a.py", "src/zzz/b.py"]
    assert parse_report(out)["unauthorized-count"] == "2"
    assert err.count("unexpected source file") == 2


def test_no_first_hit_truncation():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    for i in range(5):
        track(repo, f"src/junk/file{i}.py")
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    assert parse_report(out)["unauthorized-count"] == "5"


def test_hostile_filenames_do_not_bypass_or_corrupt():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    hostile = [
        "src/has space.py",
        "src/star*.py",
        "src/-dash.py",
        "src/nl\nname.py",
    ]
    for name in hostile:
        track(repo, name)
    commit_all(repo, "src")
    rc, out, err = run_script(repo)
    result = classes(out)
    for name in hostile:
        assert result[name] == "UNAUTHORIZED"
    assert parse_report(out)["unauthorized-count"] == str(len(hostile))
    # Report structure must not be corrupted by the newline in a path.
    for line in out.splitlines():
        if line.startswith("SOURCE-AUTH path="):
            assert line.count("class=") == 1


def test_mixed_tracked_and_untracked(tmp_path=None):
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    track(repo, "src/tracked_ok.py")
    commit_all(repo, "src")
    untracked(repo, "src/untracked_bad.py")
    rc, out, err = run_script(repo)
    result = classes(out)
    assert result["src/tracked_ok.py"] == "AUTHORIZED_HISTORICAL"
    assert result["src/untracked_bad.py"] == "UNAUTHORIZED"


def test_staged_deletion_is_still_evaluated():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    track(repo, "src/gone.py")
    commit_all(repo, "src")
    os.remove(os.path.join(repo, "src/gone.py"))
    must(repo, "add", "-A")
    rc, out, err = run_script(repo)
    # A path still present in the index remains evaluated and classified.
    assert "src/gone.py" in classes(out)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: `test_hostile_filenames_do_not_bypass_or_corrupt` may fail if the path
line is not JSON-escaped, and `test_staged_deletion_is_still_evaluated` verifies
that index-only paths remain in the enumeration.

- [ ] **Step 3: Add the minimal GREEN fix**

If a hostile filename corrupts output, ensure `json.dumps` is used for the path
in both the `SOURCE-AUTH path=` line and the `FAIL` line, and that enumeration
never passes a path through the shell. If staged deletions are missed, confirm
`--cached` is included in the enumeration invocation.

- [ ] **Step 4: Run the full test file**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: all tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/scripts/test_verify_workspace_source_authorization.py scripts/verify-workspace.sh
git commit -m "test(root-h): cover deterministic complete scan and hostile filenames"
```

---

### Task 7: Operational CLI and unrelated-check preservation

**Files:**
- Test: `tests/scripts/test_verify_workspace_source_authorization.py`
- Verify: `scripts/verify-workspace.sh`

**Interfaces:**
- Consumes: everything from Tasks 1-6.
- Produces: CLI-preservation and non-interference evidence.

- [ ] **Step 1: Write the preservation tests**

Append these test functions.

```python
def test_cli_accepts_only_no_args_or_require_pushed():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    rc, out, err = run_script(repo, "--require-pushed")
    assert "usage:" not in err
    for bad in ("--authority-ref", "--root-id", "--manifest", "--freshness",
                "--authority-file", "--authority-record"):
        rc, out, err = run_script(repo, bad)
        assert rc == 2, bad
        assert "usage:" in err


def test_unrelated_checks_remain_present():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    rc, out, err = run_script(repo)
    combined = out + err
    # A representative sample of unrelated checks must still execute.
    assert "local branch is" in combined
    assert "not a valid local Git repository" not in combined
    assert "reference-pack" in combined or "manifest.yaml" in combined


def test_source_authority_resolver_needs_no_network():
    repo = make_repo()
    build_authority(repo, baseline_paths=["src/README.md"])
    # Point PATH at a directory with git/python only; the resolver must still work.
    env = dict(os.environ)
    env["PATH"] = "/usr/bin:/bin:/usr/local/bin"
    script = install_script(repo)
    p = subprocess.run(["bash", script], capture_output=True, text=True,
                       cwd=repo, env=env)
    assert "SOURCE-AUTH admin-commit=" in p.stdout
    assert "remote-freshness=NOT_OBSERVED" in p.stdout
```

- [ ] **Step 2: Run the tests**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: PASS. Unknown flags return `2` with usage text; unrelated checks still
run; the resolver performs no network access.

- [ ] **Step 3: Verify the real verifier's unrelated failures are unchanged**

Run the real verifier and confirm the same four pre-existing failures are still
independently reported, with the source-boundary check no longer among the
stale-allowlist failures:

```bash
bash scripts/verify-workspace.sh >/tmp/h-out.txt 2>/tmp/h-err.txt; echo "rc=$?"
grep -c '^PASS' /tmp/h-out.txt; grep '^FAIL' /tmp/h-err.txt
```

Expected: no task attempts to make `rc` zero. Unrelated failures such as
`local branch is not main`, reference-pack integrity, and the prototype
`.env.local` check remain reported. The `src/vip_fvs/real_receipt.py`
stale-allowlist failure must be gone, replaced by truthful classification.

- [ ] **Step 4: Commit**

```bash
git add tests/scripts/test_verify_workspace_source_authorization.py
git commit -m "test(root-h): preserve operational CLI and unrelated verifier checks"
```

---

### Task 8: Full verification, review, and completion gates

**Files:**
- Verify: `scripts/verify-workspace.sh`
- Verify: `tests/scripts/test_verify_workspace_source_authorization.py`

**Interfaces:**
- Consumes: everything from Tasks 1-7.
- Produces: completion evidence. No new files.

- [ ] **Step 1: Run the focused test file**

Run: `python3 tests/scripts/test_verify_workspace_source_authorization.py`
Expected: every test PASS, and the final summary line reports `N/N passed`.

- [ ] **Step 2: Run the same file under pytest if available**

Run: `python3 -m pytest tests/scripts/test_verify_workspace_source_authorization.py -v`
Expected: PASS, or skip this step with a recorded note if pytest is not
installed. Do not install dependencies to satisfy this step unless the standing
routine-prerequisite policy authorizes it.

- [ ] **Step 3: Shell syntax check**

Run: `bash -n scripts/verify-workspace.sh && echo SYNTAX_OK`
Expected: `SYNTAX_OK`.

- [ ] **Step 4: Verify the embedded Python block compiles**

Run:

```bash
python3 - <<'PY'
import re
src = open('scripts/verify-workspace.sh').read()
m = re.search(r"# >>> SOURCE-AUTH-PYTHON BEGIN\npython3 - \"\$@\" <<'SOURCE_AUTH_PY'\n(.*?)\nSOURCE_AUTH_PY\n", src, re.S)
assert m, "embedded block not found"
compile(m.group(1), "<embedded>", "exec")
print("EMBEDDED_PYTHON_COMPILES")
PY
```

Expected: `EMBEDDED_PYTHON_COMPILES`.

- [ ] **Step 5: Run the real verifier and record exact observed output**

Run: `bash scripts/verify-workspace.sh` and record the exact stdout/stderr and
exit code. Truthfully report unrelated failures. Do not engineer `EXIT 0`.

- [ ] **Step 6: Exact changed-path audit**

Run:

```bash
git diff --name-only d3b477db97541d7cd2775e7c42381eb4875de519..HEAD
```

Expected: exactly `scripts/verify-workspace.sh` and
`tests/scripts/test_verify_workspace_source_authorization.py`. Any third path is
a scope violation and must be reverted before review.

- [ ] **Step 7: Confirm no forbidden activity occurred**

Confirm and record: no network/provider/model activity, no protected or archive
media access, no dependency download, no `gh` call against the real remote, no
canonical-main mutation, no merge, no force push, no Gate promotion.

- [ ] **Step 8: Request code review**

Use the `requesting-code-review` methodology over the two-file diff. Address
findings or record them explicitly. Re-run the focused tests after any change.

- [ ] **Step 9: Verification before completion**

Use the `verification-before-completion` methodology. Do not claim completion
from inference: cite the exact commands run and their exact observed output.

- [ ] **Step 10: Verify remote durability**

```bash
git fetch --prune origin
git rev-parse HEAD
git rev-parse origin/execution/execution-portfolio-20260924-v1/workspace-verifier-authorization
# must be equal
```

Do not force push. Do not merge to `main`.

- [ ] **Step 11: Commit any review remediation**

```bash
git add scripts/verify-workspace.sh tests/scripts/test_verify_workspace_source_authorization.py
git commit -m "fix(root-h): address source-authorization review findings"
```

Skip this step if review produced no changes.

---

## Spec Coverage Map

| Frozen spec section / normative case | Owning task |
| --- | --- |
| §4 two predicates | Task 4, Task 5 |
| §5 frozen baseline exact membership | Task 3 |
| §5.1 forbidden inference | Task 3 |
| §5.2 baseline validation is mandatory | Task 3 |
| §6 post-baseline exact + cited preimage | Task 3 |
| §6.1 domain-only forbidden | Task 3 |
| §6.2 cited artifacts by identity | Task 3 |
| §6.3 future extension fails closed | Task 3 (unsupported schema/type) |
| §7 dynamic digest enforcement | Task 1, Task 2, Task 3 |
| §8 frozen trust root, no injection | Task 1, Task 7 |
| §8.3 test seam | Task 1 (no seam; canonical ref in temp repos) |
| §9 current root identity | Task 4 |
| §10 complete deterministic enumeration | Task 5, Task 6 |
| §11 result vocabulary and fail-closed taxonomy | Task 2, Task 3, Task 6 |
| §11.3 empty/failed authority is denial | Task 1 |
| §12 remote freshness NOT_OBSERVED | Task 1, Task 7 |
| §13 exactly two implementation paths | Task 8 (changed-path audit) |
| §14 unrelated check preservation | Task 7, Task 8 |
| §15 README disposition (no writes) | Global Constraints, Task 8 |
| §16 spec is not implementation authority | Task 0 |
| §17 case 1 baseline path historical | Task 3 |
| §17 case 2 tracked absent from preimages | Task 3 |
| §17 case 3 exact observed post-baseline | Task 3 |
| §17 case 4 new tracked in old domain | Task 3 |
| §17 case 5 untracked under any domain | Task 4 |
| §17 case 6 forged caller authority ref | Task 1, Task 7 |
| §17 case 7 canonical ref missing | Task 1 |
| §17 case 8 base-record digest mismatch | Task 1 |
| §17 case 9 amendment digest/link mismatch | Task 1 |
| §17 case 10 cited pointer/value mismatch | Task 3 |
| §17 case 11 exact cited blob still consumed | Task 3 |
| §17 case 12 unsupported schema/type | Task 1 |
| §17 case 13 unique root + positive chain | Task 4 |
| §17 case 14 zero/ambiguous root match | Task 4 |
| §17 case 15 canonical main | Task 4 |
| §17 case 16 remote freshness | Task 1, Task 7 |
| §17 case 17 two unauthorized paths | Task 6 |
| §17 case 18 hostile filenames | Task 6 |
| §17 case 19 unrelated failures independent | Task 7, Task 8 |
| §17 case 20 future unsupported amendment shape | Task 1, Task 3 |
| §19 reconsideration triggers | Task 0, Task 3 |

## Self-Review Notes

- **Spec coverage:** every frozen spec section and all 20 normative cases map to a named task and test in the table above. No section is unimplemented.
- **Placeholder scan:** the plan was mechanically scanned for the prohibited placeholder patterns from the writing-plans methodology (deferred-implementation markers, deferred-validation phrases, cross-task back-references, and deferred test authoring). Zero occurrences were found outside this sentence. Every code step carries concrete, complete code.
- **Type consistency:** helper names introduced in Task 1 (`build_authority`, `run_script`, `parse_report`, `classes`, `track`, `untracked`, `commit_all`, `make_ref`, `must`, `write_json_file`, `write_json_blob`, `install_script`) are used with identical signatures in Tasks 3, 4, 6, and 7. The embedded block's functions (`resolve_admin`, `load_authority`, `baseline`, `post_baseline`, `current_root`, `current_authorized`, `enumerate_sources`, `emit`, `main`) are referenced consistently.
- **Review Focus:** each of the ten Review Focus lines maps to a concrete task and test, as recorded in that section.

## Known Implementation Risks To Watch

1. **Blob hashing consistency.** `write_json_blob` hashes the staged blob; the implementation compares against `git rev-parse <commit>:<path>`. If a test writes a file and commits it without the same serialization, the digest will legitimately differ. Use `write_json_file` then `commit_all` then re-read the manifest digest when a test intentionally mutates a record.
2. **`mktree` input format.** The baseline tree is built with `git mktree` from `100644 blob <sha>\t<name>` lines. Entries must be sorted and must not include directories.
3. **`current-root-identity` on a detached HEAD.** `git branch --show-current` returns empty, so the identity is `NOT_OBSERVED`. This is intended.
4. **Real-repository `src` classification.** In the real repository the canonical bootstrap ref must be present locally. Fetch before running the real verifier; absence fails closed by design.
