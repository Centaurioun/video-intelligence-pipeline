# lane-schema-oracle — Root L schema-convention & Gate-2 oracle audit

- **Base SHA (verified):** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
- **Lane:** `lane-schema-oracle` (READ-ONLY)
- **Mode:** read-only; writes limited to this lane's `report.json` + `notes.md`
- **Machine-readable detail:** `.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/schema-oracle/report.json`

## 1. LEAD FINDING — workspace-verifier impact (item 7)

`scripts/verify-workspace.sh` embeds a stdlib-only **SOURCE-AUTH** resolver at lines **247–773**
(`>>> SOURCE-AUTH-PYTHON BEGIN` … `<<< SOURCE-AUTH-PYTHON END`). It never runs a real `gh` in the
resolver; it derives authority mechanically from the fixed admin ref
`execution/execution-portfolio-20260924-v1/bootstrap` (admin commit `41b5db6e…`, base record
`166667bb…`, amendments `6e214c30…` and `2359336a…`).

### What it enumerates — `src` ONLY

```python
def enumerate_sources():
    p = _run(["ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "src"])
def tracked_sources():
    p = _run(["ls-files", "-z", "--", "src"])
```

**`schemas/gate2/**` and `tests/gate2/**` are outside this boundary entirely.** The shell portion of
the script enumerates only `external` (`git ls-files external`) and tracked `.env` files. So Root L's
schema and test additions cannot fail this check; **only `src/**` can.**

### The allowlist is exact-path, never a glob

```python
for path in enumerate_sources():
    if path not in tracked:
        classification = "UNAUTHORIZED"
    elif path in frozen or path in post:
        classification = "AUTHORIZED_HISTORICAL"
    elif current_authorized(manifest, record, root_id, commit, path, branch):
        classification = "AUTHORIZED_CURRENT"
    else:
        classification = "UNAUTHORIZED"
```

- `frozen` = exact membership in frozen tree `581fea73d4fc772e2f3a11d5e450951cbe2793ed`
  (`membership_semantics = EXACT_PATH_MEMBERSHIP_IN_FROZEN_GIT_TREE`, `wildcard_future_grant: false`,
  both listing SHA-256 digests required). **88 paths, ZERO of them `gate2/`.**
- `post` = `post_baseline_authorized_paths()`: a path is admitted **only if that same historical source
  both *observed* it and its cited write-domain contains it.** So the domain string `src/gate2/**` is a
  **filter over already-observed paths**, not a grant of the subtree.
- Net result: exactly **6** `src/gate2` paths are pre-authorized, all from `ROOT_F_GATE2_SRC_PRESENCE`:

  `__init__.py`, `contracts.py`, `measurement.py`, `preregistration.py`, `rootc_observe.py`, `workload.py`

### Why every branch fails for a NEW `src/gate2` file

| Scenario | Root resolution | Verdict |
|---|---|---|
| Current branch `execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure` | not among the 8 registered `root_slots` (all `execution/execution-portfolio-20260924-v1/*`) → `current-root-identity=NOT_OBSERVED`, `current-write-root=NONE`, `root_id=None` | `UNAUTHORIZED` |
| Even the registered `root-gate2-reliability` branch (packet domains **do** include `src/gate2/**`) | `positive_current_witness` = **False** — slot has no `gate0_authority`, and packet `authorized_by_owner_on` is **null**, so the guard `if packet.get("authorized_by_owner_on") and packet.get("authorization_ref")` never fires | `UNAUTHORIZED` |
| Untracked working state (new file present but not staged) | first predicate `if path not in tracked` fires | `UNAUTHORIZED` |

The untracked case is stricter than the committed case and catches even the 6 historical modules:
until committed, *any* `src/gate2` file fails.

### Exact expected failure

```
SOURCE-AUTH path="src/gate2/verifier.py" class=UNAUTHORIZED
SOURCE-AUTH unauthorized-count=1
FAIL  unexpected source file exists outside authorized paths: "src/gate2/verifier.py"
```

`source_auth_rc=1` → `failures=$((failures + 1))` → `Verification failed with 1 failure(s).` → **exit 1**.

### Empirical matrix (resolver's own unmodified functions; no file created)

| Path | Untracked | Committed |
|---|---|---|
| `src/gate2/contracts.py` | UNAUTHORIZED | AUTHORIZED_HISTORICAL |
| `src/gate2/preregistration.py` | UNAUTHORIZED | AUTHORIZED_HISTORICAL |
| `src/gate2/__init__.py` | UNAUTHORIZED | AUTHORIZED_HISTORICAL |
| `src/gate2/workload.py` | UNAUTHORIZED | AUTHORIZED_HISTORICAL |
| `src/gate2/verifier.py` | UNAUTHORIZED | **UNAUTHORIZED** |
| `src/gate2/digest.py` | UNAUTHORIZED | **UNAUTHORIZED** |
| `src/gate2/schema_loader.py` | UNAUTHORIZED | **UNAUTHORIZED** |
| `src/gate2/oracle.py` | UNAUTHORIZED | **UNAUTHORIZED** |

Live baseline check right now: `unauthorized-count=0`, `baseline-paths=88`, `post-baseline-paths=39`
— the current `src/` tree is byte-for-byte the frozen baseline's 88 paths.

### Mitigation (in priority order)

1. **No owner action needed:** keep **zero new `src/` paths**. Put new Gate-2 product code inside the 6
   already-admitted modules. This is precisely the route **Root K** used and passed with.
2. **Unblocked today:** `schemas/gate2/*.json` and `tests/gate2/**` — outside the boundary.
3. **Owner-only:** to create a genuinely new `src/gate2` module, the owner must register the Root-L
   branch as a `root_slots` entry with a matching `root_branch`, provide a task packet whose
   `exclusive_write_paths_or_domains` covers `src/gate2/**`, **and** supply a positive witness
   (`gate0_authority.owner_implementation_authorization_blob` present in
   `authority/process-authority-refs.json` under `role=OWNER_IMPLEMENTATION_AUTHORIZATION`, or packet
   `authorized_by_owner_on` + an `authorization_ref` resolving to a
   `portfolio-root-expansion-authorization.v1` record naming this exact root+branch).
4. **Never:** add `src/gate2` to `.gitignore`, or edit `scripts/verify-workspace.sh` / the portfolio
   manifest — the normalization record lists `edit scripts/verify-workspace.sh` under `does_not`.

**Root-K DEF-10** (`root-k/defect_register.json`) is confirmed, with the refinement that the boundary
bites only under `src/`, and that `src/gate2` is partially pre-authorized rather than wholly forbidden.

## 2. House schema style (item 2)

- Draft: **`https://json-schema.org/draft/2020-12/schema`** everywhere (17 schema-shaped files).
  `schemas/gate0/registry.json` is a *manifest*, not a schema.
- `additionalProperties: false` on **every** object node with properties (14/14 gate0, 4/4 vip_fvs);
  machine-enforced for gate0 by `tests/gate0/unit/test_schemas.py::_assert_closed`.
- `required` present at every object level.
- `$id`: **absent** in gate0 (0/14); present in vip_fvs (4/4) as
  `https://video-intelligence-pipeline.invalid/schema/vip_fvs/<name>.v1.json`. Historical F used a
  *different* host/path: `https://video-intelligence-pipeline.local/schemas/gate2/<name>.json`.
- **No `description` anywhere.** `title` only in vip_fvs + historical F; gate0 has none.
- `$defs` primitives shared across the repo: `id = ^[a-z0-9][a-z0-9_-]{0,127}$` and
  `digest = ^[0-9a-f]{64}$` — byte-identical to `src/gate0/identity.py`'s patterns.
- Naming: gate0 = bare names + `registry.json` mapping; vip_fvs = explicit `<name>.v1.json` suffix.
- `oneOf` discriminator exists **only** in historical F `measurement.json`
  (`oneOf` of `$defs` + `const record_kind` + two `allOf` `if/then/else` blocks, plus a long `$comment`).
  No current schema uses `oneOf`; the current analogue is `if/then/else` inside one `$defs` entry
  (`runtime_and_failure_ledger.json` `event`).
- Recommended for gate2: vip_fvs convention (`<name>.v1.json`, `.invalid` `$id`, short `title`,
  no `description`), since it is the newer of the two in-tree styles.

## 3. Validation machinery (item 3)

**`jsonschema` is NOT installed** — `ModuleNotFoundError` in both `.venv` (Python 3.14.7) and
`.venv-gate0` (Python 3.11.9). `requirements/gate0.lock` contains only `pytest==8.3.3`. Its sole
in-repo mention is a comment: `src/vip_fvs/review_bundle.py:118`
("*Keep the schema closed even when jsonschema is not installed in the tiny runtime…*").

There is **no schema loader and no generic validator**. Instead:

| Mechanism | File | What it actually does |
|---|---|---|
| `--schemas` | `scripts/verify-gate0.py:119-126` | only asserts each registry-listed schema **file exists** (`path.is_file()`) — never validates an instance |
| Domain validator | `src/gate0/contracts/validator.py` | `ARTIFACT_FILENAMES` (13), `ContractError`, `validate_artifact_set(candidate, refs=None) -> bool`; cross-artifact foreign keys/envelopes, hand-rolled |
| Subset evaluator | `src/gate3/schema_subset.py` | `validate(instance, schema, path="$") -> list[str]` |
| Key-set checks | `src/vip_fvs/review_bundle.py` | exact `_require_keys` per nested object |

`src/gate3/schema_subset.py` enforces only: `type` (incl. list), `const` (strict bool/number
identity), `enum`, `minLength`, `minimum`, `minItems`, `allOf`, `if/then`, `required`,
`additionalProperties: false`, `properties`, `items`.

**Empirically verified as silently ignored (no-op):** `$ref`, `oneOf`, `anyOf`, `pattern`,
`patternProperties`, `uniqueItems`, `maximum`, `maxItems`, and the `else` branch of `allOf`.

> Historical F leaned heavily on exactly those unsupported keywords. A gate2 "oracle" built on
> `schema_subset` would **silently under-validate**. Prefer the gate0 dependency-free pattern: one
> closed schema per artifact + a structural test over the schema *document*.

Historical F **never loaded its schemas at runtime** — `src/gate2/preregistration.py:65` only lists
`src/gate2`/`schemas/gate2` paths via `git ls-tree` for a write-domain audit, and F's `tests/gate2/*`
reference `schemas/gate2`, `jsonschema`, or `schema_subset` **zero** times. F's enforcement was Python
(dataclasses/enums + hand-written key sets, e.g. `contracts.py:504`).

## 4. Digest primitives Root L must reuse (item 4)

`src/gate0/canonical_json.py` and `src/gate0/identity.py` — both **frozen-baseline, read-only**.
All outputs below are **actual command output** (`.venv/bin/python` 3.14.7, `sys.path.insert(0,"src")`).

| Function | Signature | Semantics | Empirical output |
|---|---|---|---|
| `canonical_bytes` | `(value) -> bytes` | `json.dumps(sort_keys=True, separators=(",",":"), ensure_ascii=False, allow_nan=False)` → UTF-8, **no trailing newline**; rejects non-finite floats / non-string keys | `b'{"a":2,"b":1}'`; `endswith(b"\n") == False`; `{"k":"é☃"}` → `b'{"k":"\xc3\xa9\xe2\x98\x83"}'` |
| `canonical_json_bytes` | alias | same object as `canonical_bytes` | `is` → `True` |
| `canonical_text` | `(value, *, trailing_lf=True) -> str` | canonical text, appends exactly one LF by default | `'{"a":1}\n'` |
| `canonical_jsonl` | `(records) -> str` | rows must be Mappings with **unique, ascending string `record_id`**; `"".join(canonical_text(row))` ⇒ each record LF-terminated **including the last** | `'{"record_id":"a","v":1}\n{"record_id":"b","v":2}\n'`; unordered → `ValueError: JSONL records must be ordered by record_id` |
| `canonical_jsonl_bytes` | `(records) -> bytes` | UTF-8 of the above | `b'{"record_id":"a","v":1}\n{"record_id":"b","v":2}\n'` |
| `normalize_jsonl_bytes` | `(bytes) -> bytes` | **identity** validator: bytes, no CR, UTF-8, non-empty, LF-terminated, no blank lines, byte-equal to re-canonicalization | no-trailing-LF → `ValueError: JSONL must be LF-terminated with no blank lines` |
| `normalize_markdown_bytes` | `(bytes) -> bytes` | normalizer: rstrip per line + exactly one LF | `b"a  \nb\n"` → `b"a\nb\n"` |
| `digest_bytes` | `(value: bytes) -> str` | `hashlib.sha256(...).hexdigest()` — **64 lowercase hex**; `TypeError` on non-bytes | `b""` → `e3b0c442…b7852b855`; `b"abc"` → `ba7816bf…f20015ad` |
| `digest_json` | `(value) -> str` | `digest_bytes(canonical_bytes(value))` — **no trailing newline** | `{"b":1,"a":2}` → `d3626ac3…af7a772` |
| `validate_digest` | `(str) -> bool` | raises unless lowercase SHA-256 hex | `"A"*64` → `ValueError` |
| `validate_opaque_id` | `(str) -> bool` | raises unless `OPAQUE_ID_PATTERN` | — |
| `opaque_id` | `(kind, seed) -> str` | `f"{kind}_{sha256(material)[:32]}"` | `opaque_id("run", {"seed":1})` → `run_fbe47f6d82b435a89f6e6fca65ad1613` |

**Trap to remember:** `digest_json(obj)` excludes a trailing LF, while
`digest_bytes(canonical_jsonl_bytes(rows))` **includes** the final record's LF.

## 5. Test-oracle conventions (item 5)

- **No pytest configuration exists at all.** No `pyproject.toml`, `pytest.ini`, `setup.cfg`,
  `tox.ini`, or root `conftest.py`. `[tool.pytest.ini_options]` → **absent**.
- **Zero `conftest.py` files in the entire current tree.** (Historical F *did* ship
  `tests/gate2/conftest.py`, whose own docstring notes "*the repository ships no pytest
  configuration*" and which did `sys.path.insert(0, <tests/gate2 dir>)` plus one `synthetic_media`
  fixture.) Root L should reproduce that pattern.
- Discovery = pytest defaults, rootdir = repo root, `prepend` import mode. No `testpaths`, so a bare
  `pytest` also collects `docs/portfolio-runs` (3) and `experiments/persistent_local_index` (170)
  alongside `tests/gate0` (192), `tests/gate3` (1), `tests/vip_fvs` (265) → **631 nodeids** in
  `.pytest_cache/v/cache/nodeids`.
- **Cacheprovider is active by default** (`.pytest_cache/` exists at the root, no `addopts`).
  `-p no:cacheprovider` is *not* a repo-level convention, but recent plans pass it per-command
  (e.g. `docs/superpowers/plans/2026-09-25-root-g-…-implementation-plan.md:140`).
- **PYTHONPATH is mandatory:** `import gate0` fails without it (no `.pth` files in `.venv`).
  Canonical documented form: `PYTHONPATH=src:experiments <venv>/bin/python -m pytest <paths> -q`;
  Gate-0 specifically uses `PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit -q`.
  `.venv` (3.14.7, numpy/pillow) and `.venv-gate0` (3.11.9, pytest only) are **not interchangeable**.

## 6. F digest assumption (item 6) — **VALID**

Historical F imported exactly the recommended primitives and they still exist with identical names
and semantics in the frozen baseline:

```python
from gate0.canonical_json import canonical_bytes                      # F contracts/preregistration/workload
from gate0.identity import digest_bytes, validate_digest              # F contracts/workload
```

Working imports for Root L:

```python
from gate0.canonical_json import (canonical_bytes, canonical_text, canonical_json_bytes,
                                 canonical_jsonl, canonical_jsonl_bytes,
                                 normalize_jsonl_bytes, normalize_markdown_bytes)
from gate0.identity import (digest_bytes, digest_json, validate_digest,
                            validate_opaque_id, opaque_id, OPAQUE_ID_PATTERN, SHA256_PATTERN)
```

Caveats: treat both modules as read-only (they are frozen-baseline and shared with Gate-0/Gate-3/
VIP-FVS); absolute imports are the house style; `src/gate2/rootc_observe.py` additionally needs
`experiments/` on PYTHONPATH for `persistent_local_index`.

## 7. Existing tests affected by `tests/gate2/**` (item 7)

**None break.** No test asserts an exact set of test directories, and none enumerates `tests/` or
`src/` for authorization.

- `tests/scripts/test_verify_workspace_source_authorization.py` is the SOURCE-AUTH oracle but builds
  its own throwaway temp Git repos (literal canonical refs, `gh` shim on PATH); it is unaffected by
  `tests/gate2/**` yet is the authoritative reference for §1.
- `tests/gate0/unit/test_schemas.py` asserts the 13 Gate-0 artifacts in
  `schemas/gate0/registry.json` — untouched unless Root L edits gate0's registry.
- `src/gate3/runmanifest.py:16` `LOAD_BEARING_SURFACES` is scoped to `gate3`, not `gate2`.
- Adding `tests/gate2/**` merely adds collection; scope commands explicitly (`pytest tests/gate2 -q`).

## 8. `config/gate2` (item 8) — **NOT used by F, confirmed**

- `git ls-tree -r --name-only 063de407 | grep '^config/gate2'` → no matches.
- F's own handoff (`…/goal-20260924-gate2-reliability/handoff-deepseek-status-20260925.json:106`):
  *"No config/gate2/** was created, matching the plan."*
- Current `config/` holds only `config/gate0/default.json`.
- The authority domain string is hedged (`"config/gate2/** if justified"`), consistent with F never
  justifying it. **Root L should not create `config/gate2`.**

## 9. Blocker summary

| ID | Severity | Summary |
|---|---|---|
| BL-1 | **HIGH** | Any NEW `src/gate2/**` path → `SOURCE-AUTH UNAUTHORIZED` → `verify-workspace.sh` exit 1. Mitigate by zero-new-src-path (extend the 6 admitted modules), or owner-level branch/slot/witness registration. |
| BL-2 | MEDIUM | No `jsonschema`; `schema_subset` silently ignores `$ref`/`oneOf`/`anyOf`/`pattern`/`patternProperties`/`uniqueItems`/`maxItems`/`maximum`/`else`. Prefer dependency-free structural schema tests. |
| BL-3 | INFO | No pytest config and no conftest anywhere; `PYTHONPATH=src[:experiments]` mandatory; cacheprovider active. |
| BL-4 | INFO | `config/gate2` unnecessary and never used — do not create it. |

## 10. Read-only attestation

Wrote only `report.json` and `notes.md` in this lane. Scratch harnesses live in `/tmp`
(`/tmp/sa.py`, `/tmp/sa2.py`, `/tmp/sa3.py`). No git mutation, no product/test/schema edits, no
network calls, no commits. `scripts/verify-workspace.sh` was **not** run end-to-end (it shells out to
`gh`); its SOURCE-AUTH resolver was executed read-only from an extracted copy plus its own unmodified
functions, and **no `src/gate2` file was ever created** — the UNAUTHORIZED matrix is a real execution
of the resolver's classification functions over a simulated enumeration.
