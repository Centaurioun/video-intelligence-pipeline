# lane-falsify-l2-confinement — independent adversarial falsification

**Base SHA:** `bb764968763379effce65bf49019857e4c625a43` (verified, clean tracked tree)
**Pre-continuation revision:** `076d3ee3`
**Verdict:** **DEFECT_FOUND** — L2-R6 confinement is bypassable at one uncovered join site;
L2-R1 and the regression integrity of the tree HOLD.
**Confidence:** HIGH

---

## 0. What was attacked, and how

| Target | Attack |
|---|---|
| L2-R6 `generation_id` path confinement | 56-value adversarial corpus × 3 join layers, each run **twice** |
| L2-R6 join-site guard | 6 foreign/duck-typed spec-construction bypasses |
| L2-R6 non-tautology | 2 guard-removal mutations + 1 fix-location mutation in `/tmp` trees |
| L2-R1 stale-xfail removal | AST body diff vs `076d3ee3`, xfail-marker census, `--runxfail` |
| Regression integrity | 4 suites + whole-repo ×2, K digest ×3 |
| Test weakening | full `git diff 076d3ee3..HEAD` sweep |

All scripts are re-runnable; they live in `/tmp/falsify-l2-confinement/` and are **durably copied**
to `./probes/` next to this memo (`probe_confinement.py`, `probe_index_inputs_escape.py`,
`probe_orphan_attribution.py`, `repro_minimal.py`, `generate_report.py`). Every probe was run
at least twice and produced identical output both times (0 nondeterminism observed).

```bash
MCP="PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/probe_confinement.py"
IXC="PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/probe_index_inputs_escape.py"
ORP="PYTHONPATH=src:experiments:tests .venv/bin/python /tmp/falsify-l2-confinement/probe_orphan_attribution.py"
REP="PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/repro_minimal.py"
```

---

## 1. THE DEFECT — FL2-D1 (HIGH): confinement bypassed at the `index_inputs` pre-lock join

### The claim that is false

`storage.py:209-214`:

> "…but **this join is the only place a spec reaches the filesystem**, so the confinement is
> re-asserted here — independently and **before any mkdir** — against a duck-typed spec that
> never ran that validation."

It is not the only place. `indexer.py:463-464` joins `spec.generation_id` **earlier**:

```python
index_root = Path(index_root)
lock_path = generation_paths(index_root / "generations" / spec.generation_id).lock
with WriterLock(lock_path):          # <-- __enter__ runs mkdir BEFORE any guard
    generation = open_or_create_generation(index_root, spec)   # <-- guard lives in here
```

and `WriterLock.__enter__` (`storage.py:488-489`) is:

```python
self._path.parent.mkdir(parents=True, exist_ok=True)
fd = os.open(str(self._path), os.O_RDWR | os.O_CREAT, 0o644)
```

No confinement check runs on that join. The storage guard raises only **afterwards**, and nothing
cleans up.

### Executed evidence (minimal reproducer, run twice, exit 0 both times)

```bash
$ PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/repro_minimal.py
refused with: ValueError: GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:/tmp/falsify-l2-confinement/PWNED
index_root exists: False
ABSOLUTE-ESCAPE CREATED: /tmp/falsify-l2-confinement/PWNED/writer.lock
```

`index_root` was never created, yet the process created a **directory and a file at an
attacker-chosen absolute path**. `index_root` is not even an ancestor of the artifact: joining an
absolute path with pathlib *replaces* the whole join.

### Full escape inventory (each reproduced twice)

| `generation_id` | artifact created **outside** `index_root` |
|---|---|
| `/tmp/…/ESCAPED-BY-INDEX-INPUTS` | `/tmp/…/ESCAPED-BY-INDEX-INPUTS/writer.lock` |
| `../../escape` | `<sandbox>/escape/writer.lock` (sibling of `index_root`) |
| `../../../../../../tmp/…/ESCAPED-BY-INDEX-INPUTS` | `/tmp/…/ESCAPED-BY-INDEX-INPUTS/writer.lock` |
| `a/../../escape` | `index/escape/writer.lock` **and** orphan `index/generations/a` |
| `..` | `index/writer.lock` |
| `../escape` | `index/escape/writer.lock` |

### Reachability and coverage

* Requires a spec object that never ran `GenerationSpec.__post_init__` (`SimpleNamespace`,
  `object.__new__`, or a subclass with a no-op `__post_init__`). This is **exactly** the threat
  model L2-R6 declares and tests (its own test uses `SimpleNamespace`), so the bypass is in scope.
* A **validated** `GenerationSpec` cannot carry such an id — `validate_generation_id` rejects all
  of them — so the normal product path (`cli` → derived 64-hex) is unaffected.
* **No test covers it.** `grep` over `experiments/persistent_local_index/tests` and `tests/` finds
  no `index_inputs` call combined with an escaping id. All four suites are green at HEAD, so the
  escape is silently undetected.

### Root cause proven by mutation (mutC)

Inserting an independent confinement check immediately **before** the `indexer.py:463` join:

```
outcome=REFUSED ValueError GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:/tmp/.../MUTC-ESCAPE
created_inside_sandbox = []
MUTC_ESCAPE_exists = False
```

Fix location and root cause confirmed: it is the *missing pre-lock guard*, nothing deeper.

---

## 2. Corroboration from the product path — FL2-D3 (LOW, evidence integrity)

The still-genuine strict XFAIL pin
`test_refused_different_space_run_leaves_no_generation_directory` records the open orphan-directory
defect. Its **reason text** at HEAD says:

> "`open_or_create_generation` creates the generation directory tree (storage.py:166-167) before
> `_reject_sibling_generation_with_other_space` raises (storage.py:180), so a refused
> different-space run leaves an orphan `generations/<other_id>/{thumbs,staging}` tree…"

Measured at HEAD (`probe_orphan_attribution.py`, twice — identical both runs):

```json
"orphan_exists": true,
"orphan_contents": ["writer.lock"],
"has_thumbs_or_staging": false,
"has_writer_lock_only": true
```

The behaviour is genuinely still broken (so the pin is **not** a false xfail and **not** XPASSing),
but the recorded root cause and artifact set are both wrong:

* `storage.py:244-249` now calls `_reject_sibling_generation_with_other_space` **before**
  `_create_generation_tree`, so the cited mechanism cannot be the creator any more;
* the orphan contains **only `writer.lock`** — no `thumbs`, no `staging`;
* the real creator is `WriterLock.__enter__` at `indexer.py:463-464`, i.e. **the same pre-lock join
  site as FL2-D1**.

This matters because the xfail reason is the only durable record of that open defect: a repair
driven by the stale reason would fix `storage.py`'s mkdir ordering (already correct) and leave the
real source unfixed.

---

## 3. FL2-D2 (MEDIUM): the join-site guard is not portable to Windows-like inputs

`_assert_confined_generation_root` (`storage.py:264-277`) checks `name not in ('.', '..')`, parent
equality and `resolve()` — it never checks `\\` or a drive prefix. On this POSIX host the following
are accepted as **literal single directory names** (measured: one confined child each, e.g.
`index/generations/a\b/`, `index/generations/C:x/`), so no escape occurs here:

`a\b`, `\\server\share`, `\\?\C:\escape`, `C:\escape`, `C:x`, `a\`, `\`

On Windows these **are** separators/drives, so the defence-in-depth layer would not confine.
`validate_generation_id` *does* reject all of them, and the model-space docstring claims
portability "across POSIX and Windows-like inputs" — so the defense-in-depth layer is weaker than
the contract it is meant to back up. `NOT_OBSERVED` on Windows itself (inference, not execution).

---

## 4. L2-R1 stale-xfail conversion — PASSES, body NOT weakened

`test_refused_second_writer_leaves_the_generation_untouched`

* `git diff 076d3ee3..HEAD` for this file is **exactly**: removal of the 7-line
  `@pytest.mark.xfail(strict=True, reason=…)` decorator + a 9-line docstring addition.
* **Body comparison:** extracted the function body as an AST, stripped the leading docstring,
  `ast.unparse`d both revisions → `diff` empty → `BODY_AST_IDENTICAL_AFTER_DOCSTRING_STRIP`
  (11 body statements each). **No assertion removed, loosened or replaced.**
* xfail markers in the file: **5 → 4**. The test now runs as a mandatory node and **passes**.
* The other four pins are all `strict=True` and all XFAIL, **0 XPASS, 0 failures**:
  `10 passed, 4 xfailed`.

| node | actual failure | reason accurate? |
|---|---|---|
| `test_crash_after_commit_does_not_orphan_the_previous_digest` | `assert ('COMPLETE', 1) == ('SUPERSEDED', 0)` | substantively yes; cited `indexer.py:162-169` is a stale line number |
| `test_post_commit_thumbnail_interruption_is_repaired_on_resume` | `unpublished thumbnails after resume: ['thumbs/0.jpg', 'thumbs/1.jpg']` | yes (`indexer.py:24-26` quote still accurate) |
| `test_changed_source_that_fails_on_run_two_is_reported_not_aborted` | `assert set() == {'2a8bf4c0…'}` — hits withheld | yes, matches the documented DEF-12 withholding |
| `test_refused_different_space_run_leaves_no_generation_directory` | `assert True is False` — directory exists | **NO — stale root cause + wrong artifact set (FL2-D3)** |

---

## 5. TEST-WEAKENING SWEEP — the headline: **NO WEAKENING FOUND**

Swept `git diff 076d3ee3..HEAD` in full.

| signal | count |
|---|---|
| removed `assert` lines | **5** (all accounted for below; 2 are prose inside docstrings) |
| added `assert` lines | 195 |
| removed `def test_…` | **0** |
| added `skip` / `xfail` markers | **0** |
| `pytest.raises` widened to `Exception`/`BaseException` | **0** |
| loosened tolerances (`approx`, `<=`, `in`) | **0** |

Every removed/replaced assertion:

1. `assert physical == ROW_WIDTH + ROW_WIDTH // 2` → replaced by the injection proof
   `state["persisted_short_prefix"] == [ROW_WIDTH + ROW_WIDTH // 2]` **plus**
   `assert generation.vectors.stat().st_size == ROW_WIDTH`. **Justified**: L2-R2 changed the product
   from "leave an uncommitted tail" to "refuse and restore the committed boundary". The old line
   pinned the old behaviour; the injection proof is preserved and ~20 net assertions were added.
2. `assert _counts(generation) == (1, ROW_WIDTH), "authority must not advance"` → **retained**
   (message dropped only).
3. `assert resumed.reused == 1` → `assert resumed.skipped == 1` **plus**
   `assert resumed.indexed == 0 and resumed.failed == 0 and resumed.reused == 0`. **Justified**:
   direct consequence of L2-R3 (post-commit mirror failure is now `INDEXED`, so the resume reaches
   the location upsert). Strictly stronger, not vacuous.
4. `assert state["calls"] == 2` → **retained** with an added message.
5. `-@pytest.mark.xfail(` → L2-R1, the *opposite* of weakening.

**Independent proof the new nodes are not tautological:**

* Against the **pre-continuation** product code the new nodes go RED:
  `26 failed, 79 passed` (`test_model_space.py` L2-R6 confinement × 12, join-site × 7,
  L2-R2/R4/R5 nodes).
* Mutation **M1** (delete `validate_generation_id` in `__post_init__`): `4 failed, 50 passed`.
* Mutation **M2** (delete `_assert_confined_generation_root` in storage): all **7** join-site
  parametrizations fail.

The green suite is **not** a false green.

---

## 6. Regression integrity — 0 unexplained failures

| suite | command | result | exit |
|---|---|---|---|
| `tests/gate2` | `pytest tests/gate2 -q -p no:cacheprovider` | **231 passed** in 15.10s | 0 |
| `experiments/persistent_local_index/tests` | `… --ignore=…/test_embedding.py` | **218 passed, 10 skipped** | 0 |
| `tests/vip_fvs` | `pytest tests/vip_fvs -q -p no:cacheprovider` | **501 passed, 11 xfailed**, 0 xpassed | 0 |
| whole repo (canonical) | `pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=…/test_embedding.py` | **1197 passed, 10 skipped, 11 xfailed** (81.99s) / **identical on run 2** (75.81s) | 0 |

The 10 PLI skips are all `missing inherited synthetic fixture /tmp/opt_media/{cfr,vfr}.mp4` in the
**unmodified** `test_media_pts.py` — environmental and pre-existing, not newly added.

**K public-interface digest — deterministic over three runs:**

```
K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
MISSING_SYMBOLS=none
```

×3, byte-identical, matching the required value.

---

## 7. Rejected-form coverage (56-form corpus, each run twice)

* `model_space.validate_generation_id`: 36 refused / 20 accepted.
* `storage.open_or_create_generation` join site (duck-typed): 29 refused / 27 accepted.
  **Every refused form left `created=[]`** — no artifact anywhere. ✅
* The one form flagged by the raw filter, `very_long_10k`, created only `index/` and
  `index/generations` — both **inside** the index root (the intended generations directory) before
  the OS raised `ENAMETOOLONG`. Within-root, not an escape.
* `indexer.index_inputs`: 56/56 refused, but **3 created artifacts outside `index_root`** → FL2-D1.

### NON-FINDINGS (explicitly cleared)

* Percent-encoded `%2e%2e%2f` / `%252e%252e%252f`: accepted, but nothing performs a second decode
  → one literal confined child.
* Unicode dot lookalikes (U+2024, U+FE52, U+FF0E): rejected when they carry `/`; separator-free
  `．．` becomes a literal component. APFS does NFD, not NFKC folding → no `..` normalisation. No escape.
* `.`, `..`, `""` refused at both layers before any mkdir; `...`, `....`, `.hidden`, `a.b` accepted
  as legitimate single POSIX components, each one confined child.
* NUL: refused by model_space with the typed token; at the storage join site refused incidentally by
  `ValueError: lstat: embedded null character in path` from `Path.resolve()` — **fail-closed and
  artifact-free**, just not the typed token.
* Control chars `\n \t \r \x07 \x7f` and a 10 000-char value: no crash, no resource problem, no
  escape. The 10k value ends in `ENAMETOOLONG` after creating only `generations/` inside the root.
* Leading `~`: literal child `~`; no shell expansion anywhere in pathlib or the guard.
* `a/` is rejected by model_space but silently canonicalised to `a` by the join site — a layer
  **divergence**, not an escape.
* Query side: `search.py:501` is protected — `live_spec` comes from `generation_spec_from_manifest`,
  which constructs a real `GenerationSpec(...)`, so `__post_init__` validates; the join is read-only.

### `NOT_OBSERVED`

* **Unpickle bypass not fully exercised** — byte-splicing the id into a pickle stream truncated it
  (`UnpicklingError`). A hand-crafted `__reduce__` payload was not attempted, so "a well-formed
  tampered pickle reaching storage" is `NOT_OBSERVED`.
* **Windows semantics not observed** (host is macOS/POSIX) — FL2-D2 is an inference from
  `PurePath`/`ntpath` semantics plus the measured absence of any backslash/drive check.
* Non-UTF-8 / lone-surrogate `generation_id`s (including `bytes`) were not probed.
* The set of production callers passing a non-`GenerationSpec` object to `index_inputs` was not
  enumerated; FL2-D1 reachability requires such a caller or an already-bypassed dataclass.

---

## 8. Evidence hygiene

* `git status --porcelain -uno` → **empty** (exit 0) at `bb764968763379effce65bf49019857e4c625a43`.
* No commit, checkout, reset, stash or force operation was performed.
* All writes went to the lane dir and `/tmp/falsify-l2-confinement/` only.
* Baseline and mutation trees were produced with `git archive` into `/tmp` (read-only w.r.t. the repo).
* No network, no real media (all synthetic / fake embedders).
