# L11 — Candidate-B Extraction (gate3-selected-implementation-v1)

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L11-candidate-b-extraction` |
| Branch | `disc/L11-candidate-b-extraction` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L11-candidate-b-extraction` |
| Base SHA (selected candidate) | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Candidate-A substrate SHA | `b8af3378da7c9b84a07573f5c71ca03ae86f1087` (`feat(gate3): materialize Builder A candidate`) |
| Candidate-B head (specified) | `5a983d1487a879751b594fb59d53a317614d8092` (`test(gate3-challenger-b): add targeted adversarial candidate`) |
| Candidate-B authority base / mandated diff base | `50fa58344c77188cb240b77e49a7c974c6a5b2cc` (`docs(gate3): M-8 fix prototyped and proven; repair package complete`) |
| Write mode | READ-ONLY. Single writable file = this memo. |
| Network / delegation | none; no nested subagents |
| Memo path | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L11-candidate-b-extraction.md` |
| Memo commit SHA | assigned by the commit that adds this file; reported in the lane handoff message (a file cannot contain its own commit SHA) |
| Verdict | `EXTRACTION_COMPLETE` |

## 2. Scope / question

Extract, verbatim and exactly, every Candidate-B contribution that the binding adoption
matrix permits, so the root can port/adapt it without re-deriving it. This lane is the only
lane doing this. All nine non-REJECT contributions (D1, D2, A1–A4, T1–T3) are extracted with
exact B paths + line ranges, verbatim excerpts, the Candidate-A host file/function, the exact
adaptation delta, and a portability verdict. R1–R3 are recorded only to make the REJECT
boundary mechanically detectable.

## 3. Authority read

### 3.1 `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §5 — verbatim (lines 144–159)

```
## 5. Candidate-B adoption matrix

| Contribution | Category | Constraint |
| --- | --- | --- |
| fail-closed `ctts` behavior | ADAPT | integrate refusal semantics/tests into canonical selected-stream path |
| fail-closed edit-list origin behavior | ADAPT | support only when deterministic mapping exists |
| ambiguous multi-timing-track fail-closed behavior | ADAPT | bind to explicit selected stream |
| B2 implementation as parallel authority | REJECT | do not introduce a second canonical B2 authority path |
| B2 adversarial matrix | TEST_ONLY | supplement A's stronger normative historical regression |
| naive-FPS-vs-enumerated-PTS discriminator | TEST_ONLY | fixture diagnostic only; nominal FPS never source truth |
| M-8 mutation battery | TEST_ONLY | extend with Cold list/dict enum cases |
| current B M-8 validator | REJECT | do not port unchanged |
| receipt digest/subject/observation/stream checks | ADAPT | place behind full attestation and exact run/candidate binding |
| report-level verifier independence logic | REJECT | independence remains attestation-bound |
| atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
| durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |
```

### 3.2 `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/FINAL_RECONCILIATION.79b8b526.md` §8 — verbatim (lines 369–395)

```
## 8. Candidate-B final adoption safety map

The final adoption categories below concern **code/material porting into the future selected A-based branch**, not whether Candidate B had audit value.

| B contribution | Final category | Ruling |
| --- | --- | --- |
| fail-closed `ctts` behavior | **ADAPT** | port refusal semantics/tests into canonical selected-stream path |
| fail-closed edit-list origin behavior | **ADAPT** | port safety boundary; support only if deterministic mapping exists |
| ambiguous multi-timing-track fail-closed behavior | **ADAPT** | port with explicit selected-video-stream identity |
| B2 measurement/discriminator implementation as a parallel canonical replacement | **REJECT** | A already has stronger canonical B2 core/exact historical regression; retain B as corroborating design evidence, not a second authority path |
| B2 adversarial test matrix | **TEST_ONLY** | port supplementary tamper/absent/invented-digest tests; A exact historical real-wrong-digest attack remains normative |
| all-probe naive-FPS-vs-enumerated-PTS discriminator | **TEST_ONLY** | port fixture-scoped diagnostic test/helper; never generalize nominal FPS as source truth |
| M-8 mutation battery + bool endpoints | **TEST_ONLY** | port and extend with Cold list/dict enum cases |
| current B M-8 validator | **REJECT** | unhashable enum-shaped inputs can raise; A ingress is canonical host |
| receipt digest/subject/observation/stream checks | **ADAPT** | port behind full canonical attestation + exact run/candidate binding |
| report-level verifier-independence logic | **REJECT** | creates split/unbound authority channel; independence stays attestation-bound |
| atomic `persist_run_manifest()` primitive | **DIRECT** | safe bounded durability utility; add independent digest-recompute test |
| `durable_artifact_paths()` utility | **DIRECT** | safe bounded staging-set utility; evidence exists only once authoritative runner consumes it |

### Candidate-B adoption counts

- **DIRECT:** 2
- **ADAPT:** 4
- **TEST_ONLY:** 3
- **REJECT:** 3

Total classified contributions: **12**.
```

### 3.3 Additional binding authority read (verbatim, `FINAL_RECONCILIATION.79b8b526.md` §12.4, lines 554–558)

```
### 12.4 B material port rule

Port only the twelve contributions according to the final category table. Do not copy the entire `gate3_challenger_b` namespace into the selected canonical package.

Where a B utility is direct-adopted, its provenance should be recorded in the selected candidate change log. Where a B test is test-only, the canonical test must be rewritten under `tests/gate3/` against selected A-based behavior.
```

### 3.4 Mandatory instruction files read

- `<worktree>/AGENTS.md` (186 lines; read; workspace guidance).
- `<worktree>/src/gate3/AGENTS.md` (17 lines) — line 16: `Candidate B may be used only according to the execution contract's DIRECT/ADAPT/TEST_ONLY/REJECT map.`
- `<worktree>/tests/gate3/AGENTS.md` (15 lines) — line 10: `Preserve the exact historical B2 wrong-byte-with-real-wrong-digests regression as normative.`; line 11: `Candidate-B B2 and M-8 contributions classified TEST_ONLY are supplementary; they do not create a second authority path.`
- Contract §4 FR-02/FR-05/FR-06/FR-07/FR-08 required-result and acceptance text (lines 60–64, 78–82, 84–88, 90–94, 96–100).

## 4. B provenance facts

### 4.1 Exact commands run (controller worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`)

```
git diff --stat 50fa58344c77188cb240b77e49a7c974c6a5b2cc 5a983d1487a879751b594fb59d53a317614d8092
git diff --name-status 50fa58344c77188cb240b77e49a7c974c6a5b2cc 5a983d1487a879751b594fb59d53a317614d8092
git diff --numstat 50fa58344c77188cb240b77e49a7c974c6a5b2cc 5a983d1487a879751b594fb59d53a317614d8092
git diff --numstat 8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0 5a983d1487a879751b594fb59d53a317614d8092
git diff --stat 5a983d1487a879751b594fb59d53a317614d8092 50fa58344c77188cb240b77e49a7c974c6a5b2cc   # A->B is mostly deletions
git diff --stat 50fa58344c77188cb240b77e49a7c974c6a5b2cc 5a983d1487a879751b594fb59d53a317614d8092 -- src/gate3 tests/gate3 schemas/gate3 scripts
git show 5a983d1487a879751b594fb59d53a317614d8092:<path>
git grep -in "cold\|unhash\|list/dict" 5a983d1487a879751b594fb59d53a317614d8092 -- src/gate3_challenger_b tests/gate3_challenger_b docs/experiments/gate3-cross-audit
```

### 4.2 B-vs-mandated-base diffstat — verbatim output (1085 insertions, 0 deletions, 17 files)

```
 .../gate3-cross-audit/CHALLENGER_B_FINDINGS.md     | 167 ++++++++++++++++++++
 .../gate3-cross-audit/CHALLENGER_B_SCOPE.md        |  74 +++++++++
 .../gate3-cross-audit/ROLE_ASSIGNMENT.md           |  53 +++++++++
 src/gate3_challenger_b/__init__.py                 |   7 +
 src/gate3_challenger_b/discriminating.py           | 107 +++++++++++++
 src/gate3_challenger_b/ingress.py                  |  54 +++++++
 src/gate3_challenger_b/measurement.py              | 175 +++++++++++++++++++++
 src/gate3_challenger_b/receipt.py                  |  55 ++++++++
 src/gate3_challenger_b/runmanifest.py              |  42 +++++
 tests/__init__.py                                  |   0
 tests/gate3_challenger_b/__init__.py               |   0
 tests/gate3_challenger_b/helpers.py                |  63 ++++++++
 tests/gate3_challenger_b/test_discriminating.py    |  78 +++++++++
 tests/gate3_challenger_b/test_ingress.py           |  41 +++++
 tests/gate3_challenger_b/test_measurement.py       |  82 ++++++++++
 tests/gate3_challenger_b/test_receipt.py           |  61 ++++++++
 tests/gate3_challenger_b/test_runmanifest.py       |  26 +++
 17 files changed, 1085 insertions(+)
```

`git diff --name-status` for the same pair is 17 × `A` (all additions; no modification, no deletion). Every added path is a B-namespace path or a B audit doc.

### 4.3 Phase-1 boundary fact (important for the root)

`git diff --stat 50fa58344c77188cb240b77e49a7c974c6a5b2cc 5a983d1487a879751b594fb59d53a317614d8092 -- src/gate3 tests/gate3 schemas/gate3 scripts`
returned **no output**: Candidate B touches **zero** canonical Gate-3 production, test, schema, or script paths. All B material lives under `src/gate3_challenger_b/`, `tests/gate3_challenger_b/`, and `docs/experiments/gate3-cross-audit/`.

### 4.4 Actual git topology (corrects the prompt's parent SHA)

```
5a983d1487a879751b594fb59d53a317614d8092 8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0
8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0 50fa58344c77188cb240b77e49a7c974c6a5b2cc
6d954fd311031939acd3047fb7a456a26bc0cd88 5a983d1487a879751b594fb59d53a317614d8092
```

- The **literal first parent of `5a983d1` is `8bd7039`** ("assign independent challenger role"), whose only parent is
  `50fa583`. The prompt's "parent `50fa583`" is B's **authority base**. The mandated `50fa583 → 5a983d1`
  diff therefore also includes `8bd7039`'s documentation-only `ROLE_ASSIGNMENT.md` (53 lines), which is not
  a B contribution to port.
- `origin/experiment/gate3-challenger-b-v1` tip is **`6d954fd`**, a documentation-only descendant of
  `5a983d1` adding `docs/experiments/gate3-cross-audit/CHALLENGER_B_FREEZE.md` (133 lines). That doc names
  `5a983d1` as the frozen implementation SHA and adds no code/test/finding change.
- B-own material (relative to `8bd7039`) = exactly 16 files, `1032` additions, `0` deletions
  (`git diff --numstat 8bd7039 5a983d1` summed). **Discrepancy recorded:** B's own freeze doc line 48
  claims "`803` additions and `0` deletions across those 16 files"; the local git computation gives
  `1032/0` for the same 16-file set. The file list is identical; only B's stated addition count is
  non-reproducible. Do not repeat `803` as fact.
- B's own frozen test claim: 23 tests passed (`test_runmanifest` 2 + `test_ingress` 3 + `test_receipt` 5 +
  `test_measurement` 6 + `test_discriminating` 7 = 23). Sandbox Linux/Python 3.13.5 only; target
  Mac/Python 3.14.7 `RUNTIME_REVALIDATION_REQUIRED` (B findings lines 121–129; freeze doc lines 54–60).

### 4.5 Complete verbatim B source for the nine contributions (read at `5a983d1`)

All line numbers in sections 5–8 are line numbers of the file **as committed at `5a983d1`**
(`git show 5a983d1:<path> | nl -ba`). B files were read in full: `runmanifest.py` (42), `receipt.py` (55),
`ingress.py` (54), `discriminating.py` (107), `measurement.py` (175), `helpers.py` (63),
`test_runmanifest.py` (26), `test_ingress.py` (41), `test_receipt.py` (61), `test_measurement.py` (82),
`test_discriminating.py` (78).

## 5. DIRECT extractions

### D1 — atomic run-manifest persistence primitive (FR-08)

**B source:** `src/gate3_challenger_b/runmanifest.py:11-29` (module docstring/imports lines 1–8).

**VERBATIM (lines 1–29):**

```python
"""Durable run-manifest persistence helpers for Challenger B."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile


def persist_run_manifest(manifest: dict, path: str | Path) -> str:
    """Atomically persist canonical JSON and return the digest of the persisted bytes."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=target.name + ".", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    return hashlib.sha256(target.read_bytes()).hexdigest()
```

**Candidate-A host:** `src/gate3/runmanifest.py::build_run_manifest` (lines 4–8). A currently writes
non-atomically in **two** places that must be replaced by this primitive:

- `src/gate3/runmanifest.py:7` — `d=pathlib.Path(out_dir);d.mkdir(parents=True,exist_ok=True);(d/"run-manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True))`
- `scripts/run-gate3-suite.sh:35` — `pathlib.Path('docs/gate3/run-manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True))`

The authoritative runner (`scripts/run-gate3-suite.sh`, which calls `build_run_manifest` at line 34) is the
only runnable host; `src/gate3/receipt.py` (FR-07) must later consume the persisted bytes.

**Exact adaptation delta:**

1. Port `persist_run_manifest` body essentially verbatim into `src/gate3/runmanifest.py` (stdlib only:
   `hashlib/json/os/tempfile/pathlib` — already the A style). Keep the returned persisted-byte digest.
2. Have `build_run_manifest(out_dir=...)` write **only** through `persist_run_manifest` and expose the
   returned digest (e.g. return `(m, digest)` or add `m["run_manifest_sha256"]`) so the runner can record it.
3. Replace `scripts/run-gate3-suite.sh:35` with the primitive; the runner must also stop double-writing the
   manifest (line 34 `out_dir=E` plus line 35 duplicates the write).
4. **Added digest-recompute coverage (matrix constraint):** FR-08 acceptance is "persisted manifest digest
   independently recomputes" and "fresh-process read-back resolves all referenced artifacts". Cover:
   (a) `sha256(Path(path).read_bytes()) == persist_run_manifest(...)` return value;
   (b) after tampering one byte of the persisted file, the recomputed digest differs (mutation detection);
   (c) a fresh process re-reads and re-parses the persisted bytes. B's own test is insufficient — it asserts
   only `len(digest) == 64` (see T-note below), which cannot detect a wrong digest.
5. `schemas/gate3/run_manifest.json` is `"additionalProperties": false` with **no** digest property
   (lines 3, 60–70). If the digest is stored inside the manifest, FR-10 must extend the schema; otherwise
   store it as a sidecar (`run-manifest.sha256`) and keep the manifest schema unchanged. This is a real
   fork in the port; do not silently violate `additionalProperties`.

**B's insufficient test (verbatim, `tests/gate3_challenger_b/test_runmanifest.py:11-22`):**

```python
    def test_manifest_is_persisted_and_digest_matches_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'docs/gate3/run-manifest.json'
            digest = persist_run_manifest({'run_id': 'r1', 'status': 'PASS'}, path)
            self.assertTrue(path.is_file())
            self.assertEqual(json.loads(path.read_text()), {'run_id': 'r1', 'status': 'PASS'})
            self.assertEqual(len(digest), 64)

    def test_durable_staging_set_always_includes_run_manifest(self):
        paths = durable_artifact_paths('docs/gate3/run-manifest.json', ['docs/gate3/evidence/verification-report.json'])
        self.assertEqual(paths[0], 'docs/gate3/run-manifest.json')
        self.assertIn('docs/gate3/evidence/verification-report.json', paths)
```

**Portability verdict: `NEEDS_ADAPTATION`.** The primitive body is byte-portable; the FR-08 acceptance
(digest recompute + fresh-process read-back + runner consumption + schema decision) is not satisfied by
B's code or B's test.

### D2 — durable-artifact-path helper (FR-08)

**B source:** `src/gate3_challenger_b/runmanifest.py:32-42`.

**VERBATIM (lines 32–42):**

```python
def durable_artifact_paths(run_manifest_path: str | Path, evidence_paths) -> list[str]:
    """Return the explicit staging set, with the run manifest load-bearing and first."""
    manifest = str(run_manifest_path)
    seen = {manifest}
    out = [manifest]
    for p in evidence_paths:
        s = str(p)
        if s not in seen:
            out.append(s)
            seen.add(s)
    return out
```

**Candidate-A host:** no such function exists. Minimal host = new function in
`src/gate3/runmanifest.py`, consumed by the authoritative runner `scripts/run-gate3-suite.sh`
(staging block lines 26–36) and by `scripts/make-gate3-receipt.py` (evidence dir, lines 15–22).

**Exact adaptation delta:**

1. Port the function into `src/gate3/runmanifest.py`; keep manifest-first dedup semantics. Do **not** copy
   B's separate module (`src/gate3_challenger_b/runmanifest.py` must not be added to A — §12.4).
2. The runner must build the staging set from the **actual persisted** A evidence paths, at minimum:
   `docs/gate3/run-manifest.json`, `docs/gate3/evidence/lease-evidence.json`,
   `docs/gate3/evidence/verification-report.json`, `docs/gate3/evidence/container-measurement.json`,
   `docs/gate3/evidence/discriminating-vfr-report.json`, `docs/gate3/evidence/receipt.json`,
   `docs/gate3/implementation-receipt.md` (names taken from `scripts/run-gate3-suite.sh:7,34` and
   `scripts/make-gate3-receipt.py:15,19,21`). B's function returns caller-supplied strings only.
3. **"Evidence only after the authoritative runner consumes it" (matrix constraint):** the helper is a pure
   string-set builder; it is not evidence. FR-08 closure additionally requires the runner to (a) stage/copy
   those artifacts so a fresh process can resolve them, (b) include their digests in the load-bearing
   digest inventory, and (c) prove fresh-process read-back. B explicitly disclaims this: findings doc
   line 96 — "Actual canonical runner/staging integration is **not implemented by this challenger**".
4. Adaptation gap in B worth fixing while porting: B does not validate existence, does not digest the
   staged paths, and does not deduplicate by resolved absolute path (two spellings of the same file yield
   two entries).

**Portability verdict: `NEEDS_ADAPTATION`.** Utility body is portable; "evidence" status depends entirely on
authoritative-runner consumption that B does not implement.

## 6. ADAPT extractions

### A1 — fail-closed `ctts` behavior (FR-02)

**B source:** `src/gate3_challenger_b/measurement.py:103-112` (inside `_timing_from_track`). Verbatim:

```python
    stbls = _children(blob, minf_start, minf_end, b"stbl")
    if len(stbls) != 1:
        return None
    stts_boxes = _children(blob, *stbls[0], b"stts")
    if len(stts_boxes) != 1:
        return None
    if _children(blob, *stbls[0], b"ctts"):
        raise ValueError("ctts composition offsets require presentation-PTS support")
    sample_deltas = _parse_stts(blob, *stts_boxes[0])
    return timescale, duration, sample_deltas
```

**B test (verbatim, `tests/gate3_challenger_b/test_measurement.py:35-46`):**

```python
    def test_ctts_composition_offsets_fail_closed_until_presentation_pts_are_supported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'reordered.mp4'
            deltas = [40, 40, 40]
            ctts_payload = fullbox() + (1).to_bytes(4, 'big') + (3).to_bytes(4, 'big') + (1).to_bytes(4, 'big')
            stbl = box(b'stbl', stts(deltas) + box(b'ctts', ctts_payload))
            minf = box(b'minf', stbl)
            mdia = box(b'mdia', mdhd(1000, sum(deltas)) + minf)
            trak = box(b'trak', mdia)
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', trak))
            with self.assertRaisesRegex(ValueError, 'ctts'):
                measure_iso_bmff_timing(p)
```

**Candidate-A host:** `src/gate3/container.py::parse_iso_bmff_timing` (lines 35–51), inside the per-trak
stbl scan; A's `_parse_stts` (lines 26–30) consumes `stts` only. A contains **no** occurrence of `ctts`
(verified by `grep -rn "ctts" src/gate3 tests/gate3 scripts schemas` → only this FR text absent; zero code
matches). Related unused A support: `src/gate3/ordinal.py::dts_evidence_required` (line 10) exists but is
never called anywhere in A.

**Exact adaptation delta:**

1. In `parse_iso_bmff_timing`, after locating `mdia/minf/stbl` (`_find_path(raw,[b"mdia",b"minf",b"stbl",b"stts"],a,b)`
   at line 41), also locate the `stbl` box start and check for a sibling `ctts` box. B's check operates on
   the stbl payload range; A's `_boxes(raw,start,end)` works the same way.
2. Choose the canonical refusal shape for A. A's container currently raises bare `ValueError` strings
   (lines 37, 43, 45). `refinement.recompute_tail` catches `(OSError, ValueError)` and maps to
   `TAIL_CONTAINER_UNMEASURABLE` (lines 18–19), so an exception is *caught*; but FR-02 requires
   "unsupported `ctts` … fail closed", and FR-01 requires binding-eligible C2 to derive from named bytes.
   The canonical form should be a deterministic refusal that is distinguishable from "unparseable file";
   either return a typed blocker (e.g. `{"blocked":"CTTS_COMPOSITION_OFFSETS_UNSUPPORTED"}`) or raise a
   dedicated exception that `refine()`/`recompute_tail` translates to that explicit blocker code.
3. Keep decode-order (`stts` cumulative sum) from being labelled presentation PTS whenever `ctts` exists;
   do not "fix" this by ignoring `ctts`. Never pick `ctts` support partially: contract says fail closed
   "unless deterministic support is implemented".
4. New A fixture(s) + catalog: add a `ctts`/reordered recipe to `src/gate3/fixturegen.py::RECIPES`
   (lines 43–48), an entry in `tests/gate3/fixtures/catalog.json`, and tests in
   `tests/gate3/test_container_timing.py` (class `T`, currently lines 6–28) plus a refinement-level
   blocker test in `tests/gate3/test_refinement.py`. A's `build_mp4` (fixturegen lines 37–42) has no
   `ctts` support, so the fixture generator needs a new optional `ctts_offsets` parameter or a dedicated
   builder.
5. Independent verifier implications: `src/gate3/verify.py::_re_derive` (lines 7–21) re-parses the same
   container, so it inherits the refusal; assert the verifier reports `DISAGREE`/identity failure rather
   than silently agreeing on decode-order PTS.

**Portability verdict: `NEEDS_ADAPTATION`** (refusal semantics are the portable part; B's blanket
`ValueError` string must become an A-shaped deterministic blocker, and A fixtures/generator/tests do not
exist yet).

### A2 — fail-closed edit-list origin behavior (FR-02, "support only when deterministic mapping exists")

**B source:** `src/gate3_challenger_b/measurement.py:90-96`. Verbatim:

```python
def _timing_from_track(blob: bytes, trak_start: int, trak_end: int):
    if _children(blob, trak_start, trak_end, b"edts"):
        raise ValueError("edit-list origin mapping is unsupported by Challenger B")
    mdias = _children(blob, trak_start, trak_end, b"mdia")
    if len(mdias) != 1:
        return None
    mdia_start, mdia_end = mdias[0]
```

**B test (verbatim, `tests/gate3_challenger_b/test_measurement.py:57-69`):**

```python
    def test_edit_list_fails_closed_until_origin_mapping_is_supported(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'edit-list.mp4'
            deltas = [40, 40, 40]
            elst_payload = fullbox() + (0).to_bytes(4, 'big')
            edts = box(b'edts', box(b'elst', elst_payload))
            stbl = box(b'stbl', stts(deltas))
            minf = box(b'minf', stbl)
            mdia = box(b'mdia', mdhd(1000, sum(deltas)) + minf)
            trak = box(b'trak', edts + mdia)
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', trak))
            with self.assertRaisesRegex(ValueError, 'edit-list'):
                measure_iso_bmff_timing(p)
```

**Candidate-A host:** `src/gate3/container.py::_parse_elst` (lines 31–34) called from
`parse_iso_bmff_timing` line 50; A already implements a deterministic **single-segment** mapping and
materializes `media_time_offset` / `presentation_origin_ticks`:

```python
def _parse_elst(raw,a):
    p=_parse_full_header(raw,a);n=struct.unpack_from(">I",raw,p)[0];p+=4
    if n<1:return 0
    _seg,media_time=struct.unpack_from(">Ii",raw,p);return media_time
```
```python
    el=_find_path(raw,[b"edts",b"elst"],a,b);origin=_parse_elst(raw,el[0]) if el else 0
```

A's own test asserts the deterministic case must keep working:
`tests/gate3/test_container_timing.py::T.test_origin` (lines 15–18) asserts
`parse_iso_bmff_timing(origin_nonzero)['media_time_offset'] == 125`, and `origin_nonzero` is a real recipe
(`fixturegen.py:48`, `media_time_offset=125`).

**Exact adaptation delta:**

1. **Do not port B's blanket `if edts: raise`.** B refuses all edit lists; A's `origin_nonzero`
   deterministic mapping is retained Candidate-A substrate (reconciliation §6 "measured-span-primary T7 …"
   retain map; FR-02 acceptance "supported intra-only fixture binds correctly"). A blanket refusal would
   break `test_origin` and remove working behavior.
2. Port only the **safety boundary**: refuse when no deterministic mapping exists. Concretely, in A's
   `_parse_elst`/call site:
   - `n < 1` (empty edit list) currently `return 0` — this is the actual A defect: B's fixture is exactly
     `entry_count = 0`, and A silently treats it as origin 0. Make it a deterministic refusal
     (`EDIT_LIST_ORIGIN_UNSUPPORTED` / equivalent blocker).
   - `n > 1` (multi-segment edit list) — A currently reads only segment 0 and ignores the rest; refuse.
   - `media_time < 0` (empty edit / `-1` sentinel that shifts presentation origin) — refuse; A currently
     propagates the negative integer as `media_time_offset`/`presentation_origin_ticks`.
   - single segment with `media_time >= 0` — keep accepted and mapped exactly as today.
3. Keep `parse_iso_bmff_timing`'s returned keys stable (FR-10 record shapes and
   `tests/gate3/test_m3_origin_and_rate.py` consume `media_time_offset`); add the blocker through the same
   deterministic mechanism chosen in A1, not a second mechanism.
4. New fixture for the unsupported form (empty and/or multi-segment elst) + catalog entry; tests in
   `tests/gate3/test_container_timing.py`, refined-blocker test in `tests/gate3/test_refinement.py`, and a
   verifier-disagreement test in `tests/gate3/test_verify.py`. `fixturegen._elst` (line 16) hard-codes
   `struct.pack(">I",1)` (single segment), so the generator needs a new parameter.
5. Note the FR-02 acceptance wording: "reordered/unsupported fixture either derives presentation/DTS
   evidence correctly or returns a deterministic blocker". A blocker is acceptable; fabrication is not.

**Portability verdict: `NEEDS_ADAPTATION`** (safety boundary portable; B's scope is too broad for A —
A must refuse only the non-deterministic forms).

### A3 — ambiguous multi-timing-track fail-closed behavior (FR-02, "bind to explicit selected stream")

**B source:** `src/gate3_challenger_b/measurement.py:123-133` (inside `measure_iso_bmff_timing`). Verbatim:

```python
    trak_boxes = _children(blob, *moovs[0], b"trak")
    timing_tracks = []
    for trak_ordinal, (s, e) in enumerate(trak_boxes):
        timing = _timing_from_track(blob, s, e)
        if timing is not None:
            timing_tracks.append((trak_ordinal, timing))
    if not timing_tracks:
        raise ValueError("no timing-bearing track with mdhd+stts")
    if len(timing_tracks) != 1:
        raise ValueError("multiple timing-bearing tracks require an explicit stream selector")
    stream_index, (timescale, declared_duration, sample_deltas) = timing_tracks[0]
```

**B test (verbatim, `tests/gate3_challenger_b/test_measurement.py:48-55`):**

```python
    def test_multiple_timing_tracks_fail_closed_without_an_explicit_stream_selector(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'multi.mp4'
            t0 = timing_track(1000, [40, 40, 40])
            t1 = timing_track(1000, [50, 50, 50])
            p.write_bytes(box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', t0 + t1))
            with self.assertRaisesRegex(ValueError, 'multiple timing-bearing tracks'):
                measure_iso_bmff_timing(p)
```

**Candidate-A host:** `src/gate3/container.py::parse_iso_bmff_timing` (lines 38–44). A's current code is a
silent first-wins failure mode:

```python
    traks=[x for x in _boxes(raw,moov[0],moov[1]) if x[0]==b"trak"]
    timing=[]
    for idx,(_t,a,b,_p) in enumerate(traks):
        md=_find_path(raw,[b"mdia",b"mdhd"],a,b);st=_find_path(raw,[b"mdia",b"minf",b"stbl",b"stts"],a,b)
        if md and st:timing.append((idx,a,b,md,st))
    if not timing:raise ValueError("no timing-bearing trak")
    stream_index,a,b,md,st=timing[0];ts,dur=_parse_mdhd(raw,md[0]);deltas=_parse_stts(raw,st[0])
```

Related A surfaces that must stay consistent: `refinement.refine(..., stream_index=...)` (line 37) and
`refinement.recompute_tail` stream comparison (lines 23–24); `verify._re_derive` stream comparison
(line 13); `receipt.measurement_record` (`stream_index`, `stream_count`, line 14);
`receipt.verify_verifier_report` stream check (lines 26–28).

**Exact adaptation delta:**

1. **B does not actually implement an explicit selector.** `measure_iso_bmff_timing(container_path)` has no
   selector parameter; the message "require an explicit stream selector" is aspirational. A must implement
   the real thing: `parse_iso_bmff_timing(path, *, selected_stream_index=None)` (or equivalent), threaded
   from the refinement request/`stream_index` at the call sites
   (`refinement.recompute_tail:17`, `verify._re_derive:12`, `discriminating.classify_container:12`,
   `tests/gate3/...`).
2. Refuse when more than one timing-bearing trak exists and no explicit selected stream is supplied; refuse
   when the supplied selector matches no timing-bearing trak; accept the single unambiguous case.
3. Add the FR-02 requirement B omits: the selection must be an explicit selected **video** stream. A's
   trak scan does not inspect `hdlr` (fixturegen builds `hdlr` `vide` at line 18); either require the
   selected trak's handler to be `vide`, or record the selection derivation explicitly. B has no handler
   check at all.
4. Fix A's identity semantics while here: `stream_index` is the **trak ordinal** while `stream_count` is
   `len(timing)` (timing-bearing traks only). With any non-timing trak these disagree in meaning; FR-02
   requires canonical selected-stream identity. Decide one canonical convention (trak ordinal vs
   timing-bearing index), encode it in the returned derivation string
   (`stream_identity_derivation`, currently hard-coded `"first_timing_bearing_trak_in_moov_order"` at
   line 51), and use the same convention in `receipt`/`verify`/`refinement`.
5. Fixtures/tests: new multi-timing-track recipe + catalog entry (`test_catalog.py` requires recipe
   membership), tests in `tests/gate3/test_container_timing.py`, a refinement-level
   `STREAM_INDEX_*` blocker test in `tests/gate3/test_refinement.py`, and a receipt-level
   stream-mismatch test in `tests/gate3/test_receipt.py`. A's `fixturegen.make_mp4` currently emits a
   single trak only (lines 37–42).

**Portability verdict: `NEEDS_ADAPTATION`** (B's fail-closed posture is portable; the explicit
selected-stream binding, the video-handler constraint, and A's stream-identity convention are new work).

### A4 — receipt digest/subject/observation/stream equality checks (FR-07, behind full attestation and exact run/candidate binding)

**B source:** `src/gate3_challenger_b/receipt.py:5-14` (`_named_input_digests`) and `:38-54` (the
digest/subject/observation/stream equality block). Verbatim:

```python
def _named_input_digests(values) -> set[str]:
    out: set[str] = set()
    for value in values or []:
        if isinstance(value, str):
            out.add(value)
        elif isinstance(value, dict):
            for key in ("sha256", "source_bytes_sha256", "digest"):
                if isinstance(value.get(key), str):
                    out.add(value[key])
    return out
```

```python
    if subject_ref not in (att.get("subject_assertion_refs") or []):
        errors.append("SUBJECT_NOT_ATTESTED")
    measured_digest = measurement.get("source_bytes_sha256")
    if measured_digest != source_digest:
        errors.append("MEASUREMENT_DIGEST_MISMATCH")
    if source_digest not in _named_input_digests(att.get("named_inputs")):
        errors.append("SOURCE_DIGEST_NOT_NAMED_BY_ATTESTATION")
    matching = [o for o in (att.get("observations") or [])
                if isinstance(o, dict) and o.get("refinement_id") == subject_ref]
    if not matching:
        errors.append("SUBJECT_OBSERVATION_MISSING")
    else:
        for obs in matching:
            if obs.get("measured_source_digest") != measured_digest:
                errors.append("ATTESTATION_DIGEST_DISAGREES_WITH_MEASUREMENT")
            if obs.get("measured_stream_index") != measurement.get("stream_index"):
                errors.append("MEASUREMENT_STREAM_INDEX_DISAGREES_WITH_ATTESTATION")
    return not errors, errors
```

**B tests for the permitted subset (verbatim, `tests/gate3_challenger_b/test_receipt.py:29-40`):**

```python
    def test_measurement_stream_index_must_match_attestation_measurement(self):
        measurement = copy.deepcopy(MEASUREMENT)
        measurement['stream_index'] = 7
        ok, errors = bind_receipt_evidence(verifier_report=copy.deepcopy(REPORT), measurement=measurement, subject_ref='ref1', source_digest=DIGEST)
        self.assertFalse(ok)
        self.assertIn('MEASUREMENT_STREAM_INDEX_DISAGREES_WITH_ATTESTATION', errors)

    def test_wrong_subject_and_digest_fail_closed(self):
        ok, errors = bind_receipt_evidence(verifier_report=copy.deepcopy(REPORT), measurement=copy.deepcopy(MEASUREMENT), subject_ref='other', source_digest='b' * 64)
        self.assertFalse(ok)
        self.assertIn('SUBJECT_NOT_ATTESTED', errors)
        self.assertIn('MEASUREMENT_DIGEST_MISMATCH', errors)
```

**Candidate-A host:** `src/gate3/receipt.py::verify_verifier_report` (lines 15–29) and
`::build_receipt` (lines 30–46); attestation produced by
`src/gate3/verify.py::build_verifier_attestation_from_re_derivation` (line 30) and validated by
`src/gate3/evidence.py::is_verifier_produced` (lines 7–14) /
`::attestation_covers` (lines 16–17).

A's current equivalents and gaps:

- subject: A already has it — `receipt.py:23` `if subject_ref not in att["subject_assertion_refs"]: errors.append("SUBJECT_NOT_COVERED")`.
- named digest: A checks `att.get("named_input_digest")!=source_content_digest` → `NAMED_INPUT_DIGEST_MISMATCH` (`receipt.py:24`).
- observation digest equality: **absent in A**. A never compares
  `observation["measured_source_digest"]` to the persisted measurement digest.
- observation stream equality: **partial in A** — `receipt.py:26-28` checks only `obs[0]`'s
  `measured_stream_index` and only when `stream_index is not None`.
- measurement-vs-caller digest equality: **absent in A** — `build_receipt` derives
  `measured_sha` from the measurement file and passes it as the attestation digest
  (`receipt.py:32-33`), so a caller-supplied digest can never disagree; B's
  `MEASUREMENT_DIGEST_MISMATCH` closes that.

**Exact adaptation delta:**

1. Add to `verify_verifier_report` (or a helper it calls): iterate **all** matching observations, not
   `obs[0]`, and require `obs["measured_source_digest"] == measurement["source_bytes_sha256"]`
   (`ATTESTATION_DIGEST_DISAGREES_WITH_MEASUREMENT`) and
   `obs["measured_stream_index"] == measurement["stream_index"]`
   (`MEASUREMENT_STREAM_INDEX_DISAGREES_WITH_ATTESTATION`). A's attestation already emits both fields
   (`verify.py:21`), so this is a pure consumer change.
2. Adapt `_named_input_digests` to A's attestation shape. A's schema
   (`schemas/gate3/verifier_attestation.json`) declares `named_inputs` as `array of string` (paths) and a
   single `named_input_digest` string. B's helper scans for digest-bearing dict records. Either
   (a) check against `att["named_input_digest"]` (already done) and additionally accept digest-shaped
   entries if FR-06 later widens `named_inputs` to objects, or (b) have FR-06/FR-10 widen the attestation
   record and then use B's helper. **Do not** change the schema silently here.
3. Keep the whole block **behind full attestation validation**: run it only after
   `evidence.is_verifier_produced(att)` succeeds (A does call it at `receipt.py:22`) and after
   `gate3.verify.mandatory_checks_passed(report)` (A recomputes from the `checks` list, `receipt.py:18-20`).
   B's version decides from a caller-supplied `mandatory_checks_passed` boolean — that must not be ported
   (R3-adjacent; see §8).
4. **Exact run/candidate binding (FR-07, the matrix constraint):** A still trusts the caller
   `candidate_sha`/`passed` (`receipt.py:30`, `:38` gate `NO_TESTS_PASSED`). A4 is only admissible once the
   receipt consumes the persisted run manifest for the exact selected candidate SHA/attempt and derives
   completeness/success from it; the equality checks above must be evaluated inside that binding, not
   before it. Also required by FR-07 acceptance: the exact B2 wrong-byte attack must be blocked through the
   real `build_receipt` call path (`tests/gate3/test_receipt.py`).
5. Test host: rewrite B's two tests above as `tests/gate3/test_receipt.py` functions targeting
   `gate3.receipt.build_receipt`/`verify_verifier_report` with A's persisted evidence
   (`verification-report.json`, `container-measurement.json`, `lease-evidence.json`,
   `discriminating-vfr-report.json`) built by A's fixture generator.

**Portability verdict: `NEEDS_ADAPTATION`** (semantics portable, but the named-input shape and the
subsequent run/candidate binding differ; two of the four checks must be newly written for A).

## 7. TEST_ONLY extractions

### T1 — B2 adversarial matrix (FR-07; supplement A's stronger normative historical regression)

**B source:** `tests/gate3_challenger_b/test_discriminating.py` — class `TestDiscriminatingVfr` (lines
10–74). Verbatim (lines 10–74):

```python
class TestDiscriminatingVfr(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.control = d / 'control.mp4'
        self.fixture = d / 'fixture.mp4'
        make_mp4(self.control, timescale=25, sample_deltas=[13, 12, 13, 12, 13, 12, 13, 12])
        make_mp4(self.fixture, timescale=1000, sample_deltas=[40, 40, 80, 120, 40, 40])

    def tearDown(self):
        self.tmp.cleanup()

    def test_honest_chain_passes_and_fixture_discriminator_is_mandatory(self):
        report = build_discriminating_report(self.control, self.fixture)
        self.assertIn('fixture_is_discriminating', REQUIRED_CHECKS)
        self.assertEqual(report['checks']['fixture_is_discriminating']['result'], 'PASS')
        ok, errors, remeasured = verify_discriminating_report(report, self.control, self.fixture)
        self.assertTrue(ok, errors)
        self.assertEqual(remeasured['control']['vfr'], 'false')
        self.assertEqual(remeasured['fixture']['vfr'], 'true')

    def test_exact_attack_tamper_only_vfr_strings_with_real_digests_fails(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['control']['vfr'] = 'true'
        report['fixture']['vfr'] = 'false'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT', errors)
        self.assertIn('REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT', errors)

    def test_expected_values_over_wrong_bytes_fail(self):
        report = build_discriminating_report(self.control, self.fixture)
        ok, errors, _ = verify_discriminating_report(report, self.control, self.control)
        self.assertFalse(ok)
        self.assertIn('MEASURED_FIXTURE_IS_NOT_VFR', errors)
        self.assertIn('FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)

    def test_invented_digests_fail(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['control']['source_bytes_sha256'] = '0' * 64
        report['fixture']['source_bytes_sha256'] = 'f' * 64
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('CONTROL_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)
        self.assertIn('FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES', errors)

    def test_absent_paths_fail_closed(self):
        report = build_discriminating_report(self.control, self.fixture)
        ok, errors, _ = verify_discriminating_report(report, None, self.fixture)
        self.assertFalse(ok)
        self.assertEqual(errors, ['DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED'])

    def test_every_required_report_check_must_itself_be_pass(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['checks']['control_is_cfr']['result'] = 'FAIL'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_REQUIRED_CHECK_NOT_PASS: control_is_cfr', errors)

    def test_tampered_mandatory_discriminator_check_fails_even_when_bytes_are_good(self):
        report = build_discriminating_report(self.control, self.fixture)
        report['checks']['fixture_is_discriminating']['result'] = 'FAIL'
        ok, errors, _ = verify_discriminating_report(report, self.control, self.fixture)
        self.assertFalse(ok)
        self.assertIn('REPORTED_FIXTURE_DISCRIMINATOR_NOT_PASS', errors)
```

**Exact B test file / function names:**

| B test file | B test function |
| --- | --- |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_honest_chain_passes_and_fixture_discriminator_is_mandatory` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_exact_attack_tamper_only_vfr_strings_with_real_digests_fails` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_expected_values_over_wrong_bytes_fail` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_invented_digests_fail` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_absent_paths_fail_closed` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_every_required_report_check_must_itself_be_pass` |
| `tests/gate3_challenger_b/test_discriminating.py` | `TestDiscriminatingVfr.test_tampered_mandatory_discriminator_check_fails_even_when_bytes_are_good` |

**Candidate-A test host:** `tests/gate3/test_m3_discriminating_vfr.py` (class `T`), which already holds the
**normative** historical regression that must never be replaced —
`T.test_expected_classification_asserted_over_wrong_bytes_is_rejected_even_with_real_digests` (lines
37–62), plus `test_only_reported_vfr_strings_tampered_is_rejected` (25–35),
`test_invented_digests_are_rejected_against_real_bytes` (64–76),
`test_paths_are_required_fail_closed` (78–83). FR-07 acceptance additionally requires the attack to be
blocked through the real receipt call path, so supplementary cases also belong in
`tests/gate3/test_receipt.py`.

**Portability: `NEEDS_ADAPTATION` — every test must be rewritten against A's fixtures and report shape**
(reconciliation §12.4: "the canonical test must be rewritten under `tests/gate3/` against selected
A-based behavior"). Concretely incompatible:

- B helper `make_mp4(path, timescale=..., sample_deltas=[...])` (`tests/gate3_challenger_b/helpers.py:47-63`)
  vs A `generate_fixture(recipe_name, out_dir, out_name=...)` (`src/gate3/fixturegen.py:49-53`). A recipes:
  `cfr_4s_shape`, `cfr_30000_1001`, `vfr_nonuniform`, `revision_reencode`, `origin_nonzero`.
- B report keys `report['control']` / `report['fixture']` and `checks` as a dict of
  `{"result": ...}`; A report keys `control_measurement` / `fixture_measurement` /
  `control_source_sha256` / `fixture_source_sha256` and `checks` as a **list** of
  `{"check": ..., "result": ...}` (`src/gate3/discriminating.py:23-24`, verified at `:47-49`).
- B `verify_discriminating_report(report, control_path, fixture_path)` (positional) vs A
  `verify_discriminating_report(report, *, expected_run_attempt=None, control_path=None, fixture_path=None)`
  (`src/gate3/discriminating.py:32`) — A also has the `WRONG_RUN_ATTEMPT` check B lacks.
- A `REQUIRED_CHECKS` has five entries (`control_measured_from_bytes`, `fixture_measured_from_bytes`,
  `control_is_cfr`, `fixture_is_vfr`, `fixture_is_discriminating`); B has three. B's
  `REQUIRED_CHECKS`/report do not include the `..._measured_from_bytes` checks.

**Value map (what is genuinely supplementary vs already normative in A):**

| B test | A status | Action |
| --- | --- | --- |
| honest chain + mandatory discriminator | A has `test_honest_chain_is_accepted_and_fixture_is_mandatorily_discriminating` | duplicate; optional |
| tampered VFR strings with real digests | A has stronger normative variant (two real CFR fixtures with real digests) | **keep A's; do not replace** |
| expected values over wrong bytes | A normative `test_expected_classification_asserted_over_wrong_bytes_is_rejected_even_with_real_digests` is stronger (different wrong fixtures, real digests) | **keep A's; B's same-path variant is weaker** |
| invented digests | A `test_invented_digests_are_rejected_against_real_bytes` covers it | duplicate |
| absent path | A `test_paths_are_required_fail_closed` covers it | duplicate |
| `test_every_required_report_check_must_itself_be_pass` | **no A equivalent** | **genuine supplement** (`test_mandatory_report_check_tamper_is_rejected`) |
| `test_tampered_mandatory_discriminator_check_fails_even_when_bytes_are_good` | **no A equivalent** | **genuine supplement** (mandatory discriminator must be re-derived, not merely re-read) |

### T2 — naive-FPS-vs-enumerated-PTS discriminator (FR-02; fixture diagnostic only)

**B source:** `src/gate3_challenger_b/discriminating.py:15-36` — `_naive_vs_lookup_discriminates`.
Verbatim:

```python
def _naive_vs_lookup_discriminates(measurement: dict, nominal_fps: Fraction = Fraction(25, 1)):
    """Prove at least one measured instant defeats seconds×nominal-FPS frame inference."""
    pts = tuple(measurement["pts_ticks"])
    timescale = measurement["media_timescale"]
    if len(pts) < 2 or timescale <= 0:
        return False, {"reason": "INSUFFICIENT_MEASURED_PTS"}
    probes: set[int] = set(pts)
    for a, b in zip(pts, pts[1:]):
        if b > a:
            probes.add((a + b) // 2)
    for probe in sorted(probes):
        naive = (probe * nominal_fps.numerator) // (timescale * nominal_fps.denominator)
        correct = bisect_right(pts, probe) - 1
        if correct >= 0 and naive != correct:
            return True, {
                "probe_tick": probe,
                "nominal_fps": {"numerator": nominal_fps.numerator, "denominator": nominal_fps.denominator},
                "naive_ordinal": naive,
                "correct_ordinal": correct,
                "frame_count": len(pts),
            }
    return False, {"reason": "NO_DEFEATING_PROBE_FOUND", "frame_count": len(pts)}
```

**B tests that exercise it** (`tests/gate3_challenger_b/test_discriminating.py`):

- `TestDiscriminatingVfr.test_honest_chain_passes_and_fixture_discriminator_is_mandatory` (lines 22–29) —
  asserts `report['checks']['fixture_is_discriminating']['result'] == 'PASS'`.
- `TestDiscriminatingVfr.test_tampered_mandatory_discriminator_check_fails_even_when_bytes_are_good`
  (lines 69–74).

**NOT_OBSERVED:** B has **no dedicated unit test** for the all-probe sweep itself (no test calls
`_naive_vs_lookup_discriminates` directly or asserts `probe_tick`/`naive_ordinal`/`correct_ordinal`).
Searched: every function name in `tests/gate3_challenger_b/test_discriminating.py` (7 tests, listed in T1)
and `git grep -n "_naive_vs_lookup_discriminates" 5a983d1` (definition only, no direct test call).

**Candidate-A host:** A already has the function, in a **narrower** form —
`src/gate3/discriminating.py::_naive_vs_lookup_discriminates(path)` (lines 14–20):

```python
def _naive_vs_lookup_discriminates(path):
    m=parse_iso_bmff_timing(path);t=PtsTable(TimeBase(1,m["media_timescale"]),m["pts_ticks"])
    # Compare a late point inside the final sample. Nominal-25-fps arithmetic is intentionally only
    # an adversarial comparator; it NEVER supplies a source-frame binding.
    target_ticks=max(0,m["duration_ts"]-1);target_ms=target_ticks*1000//m["media_timescale"];naive=target_ms*25//1000
    tick=t.covering_tick(target_ticks);correct=t.ordinal_of(tick) if tick is not None else None
    return (correct is not None and naive!=correct),{"target_ticks":target_ticks,"naive_ordinal":naive,"correct_ordinal":correct,"frame_count":len(t.ticks)}
```

A's test coverage is indirect: `tests/gate3/test_m3_discriminating_vfr.py::T.test_honest_chain_is_accepted_and_fixture_is_mandatorily_discriminating` (lines 14–23) asserts `fixture_is_discriminating == 'PASS'`.

**Exact test file name / function names to add in A (per the matrix "fixture diagnostic only"):**

- New `tests/gate3/test_container_timing.py` (class `T`) function, e.g.
  `test_naive_fps_inference_is_defeated_by_enumerated_pts_on_vfr_fixture`, asserting the helper returns a
  defeating probe with explicit `probe_tick`/`naive_ordinal`/`correct_ordinal` on the A
  `vfr_nonuniform` recipe.
- Keep `tests/gate3/test_m3_discriminating_vfr.py::T.test_honest_chain_is_accepted_and_fixture_is_mandatorily_discriminating`
  as the integration-level coverage; add nothing that replaces it.

**Portability: `NEEDS_ADAPTATION`.**

- Signature/shape: B takes a `measurement` dict and returns `(bool, dict)`; A takes a path and returns the
  same tuple shape but with different detail keys (`target_ticks` vs `probe_tick`/`nominal_fps`).
- B's sweep is stronger (all PTS + all midpoints, `nominal_fps` parameterized as a `Fraction`); A's probes
  only the final sample window (`duration_ts - 1`) with hard-coded 25 fps. The adaptation is to generalize
  **A's** helper to B's all-probe sweep and optional `nominal_fps` parameter while keeping A's path
  signature and A's existing safety comment.
- **Hard constraint:** the naive ordinal must never populate `source_frame` or any binding domain; nominal
  FPS is never source truth (FR-02; contract §2/§5 "fixture diagnostic only"). B's return detail contains
  `naive_ordinal` — it may only appear in test/diagnostic detail dicts, never in a C2 record.
- B's helper lives in a REJECTed module (R1); only the algorithm/test moves into `src/gate3/discriminating.py`
  and `tests/gate3/`.

### T3 — M-8 mutation battery (+ Cold list/dict enum extension) (FR-05)

**B source:** `tests/gate3_challenger_b/test_ingress.py` (whole file, 41 lines). Verbatim (lines 7–37):

```python
BASE = {
    'start': 1, 'end': 5, 'evidence_assertion_refs': ['e1'], 'provider_status': 'SUCCESS',
    'config_digest': 'cfg-top',
    'invocation_provenance': {'method_kind': 'deterministic', 'tool': 'probe', 'derivation': 'pts', 'config_digest': 'cfg-inv'},
}


class TestM8IngressConstraints(unittest.TestCase):
    def test_honest_baseline_is_accepted(self):
        self.assertEqual(validate_m8_constraints(copy.deepcopy(BASE)), [])

    def test_six_reproduced_mutations_fail_without_exceptions(self):
        cases = []
        x = copy.deepcopy(BASE); x['invocation_provenance']['method_kind'] = 'bogus'; cases.append((x, 'INVOCATION_METHOD_KIND_INVALID'))
        x = copy.deepcopy(BASE); x['provider_status'] = None; cases.append((x, 'PROVIDER_STATUS_NULL'))
        x = copy.deepcopy(BASE); x['invocation_provenance'] = {}; cases.append((x, 'INVOCATION_PROVENANCE_METHOD_KIND_INVALID'))
        x = copy.deepcopy(BASE); x['evidence_assertion_refs'] = [1, 2]; cases.append((x, 'EVIDENCE_ASSERTION_REF_NOT_STRING'))
        x = copy.deepcopy(BASE); x['start'] = '1'; x['end'] = '5'; cases.append((x, 'START_NOT_INTEGER'))
        x = copy.deepcopy(BASE); x['config_digest'] = 123; cases.append((x, 'CONFIG_DIGEST_NOT_STRING'))
        for raw, expected in cases:
            with self.subTest(expected=expected):
                try:
                    errors = validate_m8_constraints(raw)
                except Exception as exc:
                    self.fail(f'validator raised {type(exc).__name__}: {exc}')
                self.assertTrue(errors)
                self.assertTrue(any(e.startswith(expected) for e in errors), errors)

    def test_bool_endpoints_are_not_accepted_as_integers(self):
        raw = copy.deepcopy(BASE); raw['start'] = True
        self.assertTrue(any(e.startswith('START_NOT_INTEGER') for e in validate_m8_constraints(raw)))
```

**Exact B test file / function names:**

| B test file | B test function |
| --- | --- |
| `tests/gate3_challenger_b/test_ingress.py` | `TestM8IngressConstraints.test_honest_baseline_is_accepted` |
| `tests/gate3_challenger_b/test_ingress.py` | `TestM8IngressConstraints.test_six_reproduced_mutations_fail_without_exceptions` |
| `tests/gate3_challenger_b/test_ingress.py` | `TestM8IngressConstraints.test_bool_endpoints_are_not_accepted_as_integers` |

**Cold list/dict enum cases — `NOT_OBSERVED` in B.** Searched
`git grep -in "cold\|unhash\|list/dict" 5a983d1487a879751b594fb59d53a317614d8092 -- src/gate3_challenger_b tests/gate3_challenger_b docs/experiments/gate3-cross-audit`:
only hit is `CHALLENGER_B_SCOPE.md:17` ("Cold Auditor reports"), i.e. the auditor, not a mutation case.
`tests/gate3_challenger_b/test_ingress.py` contains no `provider_status=[...]`/`{...}` or
`method_kind=[...]`/`{...}` case. The "extend with Cold list/dict enum cases" half of the matrix entry is
therefore **new A-side test work**, not a B port.

**Candidate-A test host:** `tests/gate3/test_ingress.py` (class `T`, lines 13–53): existing
`test_m8_closed_vocabularies_are_enforced` (17–20), `test_config_digest_wrong_type_rejects_without_typeerror`
(22–23), `test_interval_endpoints_must_be_integers` (25–30), `test_evidence_assertion_refs_must_be_string_list`
(32–35), `test_provider_status_present_but_none_is_rejected` (37–40),
`test_incomplete_or_invalid_method_provenance_is_rejected` (42–53). Canonical production host:
`src/gate3/ingress.py::validate_candidate` / `reject_predicate` / `_valid_provenance` (lines 83–100, 42–70,
33–36).

**Portability: `NEEDS_ADAPTATION`.** Every B assertion must be rewritten because the A surface is
different (reconciliation §12.4; FR-05 "preserve A's canonical ingress model"):

- B calls `validate_m8_constraints(raw)` returning `list[str]`; A calls `validate_candidate(raw)` returning
  `{"disposition": "REJECTED"|"DOWNGRADED"|"ADMITTED", "reason_codes": [...], "downgrades": [...], "record": ...}`.
- Field shape: B's provenance lives at top-level `invocation_provenance`; A accepts the same key as an
  optional field (`A1_OPTIONAL_FIELDS`, ingress line 22) but its canonical model records provenance under
  `method` → `_recorded_provenance` (lines 28–31). A's BASE fixture must supply the full A1 required set
  (`A1_REQUIRED_FIELDS`, lines 21/44).
- Reason codes differ: B `INVOCATION_METHOD_KIND_INVALID` / `INVOCATION_PROVENANCE_METHOD_KIND_INVALID` /
  `PROVIDER_STATUS_NULL` / `START_NOT_INTEGER` / `EVIDENCE_ASSERTION_REF_NOT_STRING` vs A
  `INVOCATION_PROVENANCE_INVALID` / `PROVIDER_STATUS_OUTSIDE_CANONICAL_SET` /
  `INTERVAL_ENDPOINTS_NOT_INTEGERS` / `EVIDENCE_ASSERTION_REFS_NOT_STRING_LIST`.
- B's `start`/`end` are small ints with no half-open/degenerate checks; A additionally requires
  `end > start` and `endpoint_semantics == "half_open"` (lines 48–51).
- FR-05's second half (Stage-attempt idempotency in `observation_group_key`, ingress lines 24–26, 93) has
  **no** B counterpart; it is A-new work and needs its own RED.

**Cold-extension verdict (evidence-backed, observed on this lane's A substrate at `ce42080`, python 3.14.7,
`PYTHONDONTWRITEBYTECODE=1`, CWD `/tmp`, `PYTHONPATH=<worktree>/src`):** A's tuple-based validator already
dispositions these deterministically — no production change needed, so these are regression guards, not a
RED→GREEN repair:

```
provider_status=list -> REJECTED ['PROVIDER_STATUS_OUTSIDE_CANONICAL_SET']
provider_status=dict -> REJECTED ['PROVIDER_STATUS_OUTSIDE_CANONICAL_SET']
method_kind=list -> REJECTED ['INVOCATION_PROVENANCE_INVALID']
method_kind=dict -> REJECTED ['INVOCATION_PROVENANCE_INVALID']
python 3.14.7
```

And the confirmed REJECT-side defect of B's validator (R2), demonstrated with the same values against B's
set-based constants:

```
provider_status=list -> RAISED TypeError cannot use 'list' as a set element (unhashable type: 'list')
provider_status=dict -> RAISED TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
method_kind=list -> RAISED TypeError cannot use 'list' as a set element (unhashable type: 'list')
method_kind=dict -> RAISED TypeError cannot use 'dict' as a set element (unhashable type: 'dict')
```

If the root requires a RED for FR-05, take it from the canonical host's real gap (Stage-attempt
idempotency in `observation_group_key`), not from a Cold case that A already passes.

## 8. REJECT boundary (recorded only so an accidental widening is detectable)

### R1 — B2 implementation as a parallel canonical authority path

**Must NOT be ported (any part):**

- `src/gate3_challenger_b/measurement.py` — entire module, lines 1–175:
  `_iter_boxes` (16–39), `_children` (42–43), `_parse_mdhd` (46–63), `_parse_stts` (66–87),
  `_timing_from_track` (90–112), `measure_iso_bmff_timing` (115–152), `classify_vfr` (155–175).
- `src/gate3_challenger_b/discriminating.py` — entire module, lines 1–107:
  `_classification_record` (39–48), `build_discriminating_report` (51–63),
  `verify_discriminating_report` (66–107), plus `EXPECTED_CONTROL_VFR` / `EXPECTED_FIXTURE_VFR` /
  `REQUIRED_CHECKS` (10–12).
- `src/gate3_challenger_b/__init__.py` (7 lines) — do not copy the namespace (§12.4).
- `tests/gate3_challenger_b/helpers.py` — entire module (63 lines): a second synthetic ISO-BMFF builder
  (`box`, `fullbox`, `mdhd`, `stts`, `timing_track`, `make_mp4`) competing with A's canonical
  `src/gate3/fixturegen.py`. A's fixtures/catalog are the single synthetic-media authority.
- `tests/gate3_challenger_b/__init__.py`, `tests/__init__.py` — empty namespace markers (adding
  `tests/__init__.py` to A would change test discovery semantics).

**A canonical hosts that must remain single-source:** `src/gate3/container.py::parse_iso_bmff_timing`,
`src/gate3/temporal.py::classify_vfr`, `src/gate3/discriminating.py`,
`src/gate3/fixturegen.py::{build_mp4,generate_fixture,RECIPES}`.

**Detector:** any new `src/gate3_challenger_b/` path in A, or any second definition of
`measure_iso_bmff_timing` / `parse_iso_bmff_timing` / `classify_vfr` outside `src/gate3/`, is an
accidental widening of R1.

### R2 — current B M-8 validator unchanged

**Must NOT be ported (unchanged):** `src/gate3_challenger_b/ingress.py` — entire module, lines 1–54:
`METHOD_KINDS = {...}` / `PROVIDER_STATUSES = {...}` set constants (4–5), `_is_int` (8–9),
`_nonempty_string` (12–13), `validate_m8_constraints` (16–54). The set-membership tests at lines
36 (`provider_status not in PROVIDER_STATUSES`) and 46 (`method_kind not in METHOD_KINDS`) raise
`TypeError` on unhashable list/dict enum shapes (demonstrated in T3 above), which is exactly the FR-05
acceptance failure. A's canonical host is `src/gate3/ingress.py::validate_candidate` / `reject_predicate`
(tuple-based, already deterministic). B's test battery may be ported (T3), its validator may not.

**Detector:** a `set`-based closed-vocabulary membership test inside `src/gate3/ingress.py`, or a new
`validate_m8_constraints` symbol, is an accidental widening of R2.

### R3 — report-level verifier-independence authority channel

**Must NOT be ported (as a report-level channel):**

- `src/gate3_challenger_b/receipt.py::bind_receipt_evidence` lines **21-37**, specifically:
  - lines 21–22: `verifier_report.get("mandatory_checks_passed") is not True` → a caller-authored pass
    scalar deciding the verdict;
  - lines 23–30: `verifier_entry_point_id` / `producing_entry_point_ids` read from the **outer report**
    (not the validated attestation) to decide distinctness;
  - lines 34–37: `att.get("agreement")` / `att.get("independent_of_producer")` consumed from a
    caller-authored report whose only attestation gate is `isinstance(att, dict)` (line 32) — i.e. no
    `is_verifier_produced` validation.
- `src/gate3_challenger_b/discriminating.py::verify_discriminating_report` lines 94–101 — the
  report-declared `checks` dict deciding PASS.
- `tests/gate3_challenger_b/test_receipt.py::TestReceiptBinding.test_independence_flag_cannot_override_same_entry_point_identity`
  (lines 42–48) and `::test_non_agree_or_self_asserted_independence_cannot_claim` (lines 50–57) — must not
  be ported as report-level tests. The equivalent guarantee already exists **attestation-bound** in
  `src/gate3/evidence.py::is_verifier_produced` line 13
  (`if a["verifier_entry_point_id"] in a["producing_entry_point_ids"]: return False`) and
  `::may_consume_for_pass` (19–20).

**Boundary rule for the root:** independence and entry-point distinctness may be evaluated **only** from
the validated attestation object after `gate3.evidence.is_verifier_produced(att)` is true; never from a
top-level report field/flag. Attestation-bound distinctness is REQUIRED (not rejected); report-level
independence is REJECTED.

**Detector:** any receipt/verifier code path where `independent_of_producer`, `agreement`,
`mandatory_checks_passed`, or entry-point identity is read without a preceding
`evidence.is_verifier_produced(att)` / `gate3.verify.mandatory_checks_passed(report)` recomputation is an
accidental widening of R3.

## 9. NOT_OBSERVED / not-found items

1. **Cold list/dict enum mutation cases in B — `NOT_OBSERVED`.**
   Searched: full read of `tests/gate3_challenger_b/test_ingress.py` (41 lines; three test functions, none
   with list/dict shapes) and
   `git grep -in "cold\|unhash\|list/dict" 5a983d1487a879751b594fb59d53a317614d8092 -- src/gate3_challenger_b tests/gate3_challenger_b docs/experiments/gate3-cross-audit`
   (only hit: `CHALLENGER_B_SCOPE.md:17` referring to the Cold *Auditor*, not a mutation). The matrix's
   "extend with Cold list/dict enum cases" is A-side new test coverage.
2. **Dedicated B unit test for the all-probe naive-FPS discriminator — `NOT_OBSERVED`.**
   Searched: all 7 test functions in `tests/gate3_challenger_b/test_discriminating.py` (enumerated in §7 T1)
   and `git grep -n "_naive_vs_lookup_discriminates" 5a983d1` (definition at
   `discriminating.py:15`; no direct test call). The helper is the T2 contribution; only indirect coverage
   exists.
3. **B implementation of an explicit stream selector — `NOT_OBSERVED`.**
   B's error message says "require an explicit stream selector"
   (`measurement.py:132`), but `measure_iso_bmff_timing(container_path)` (line 115) accepts no selector
   parameter and `_timing_from_track` (line 90) has none. Searched: full read of `measurement.py` and
   `git grep -n "selector\|selected_stream" 5a983d1`.
4. **B `CHALLENGER_B_FREEZE.md` at the specified head `5a983d1` — `NOT_OBSERVED` (present one commit later).**
   `git ls-tree --name-only 5a983d1 docs/experiments/gate3-cross-audit/` returns only
   `CHALLENGER_B_FINDINGS.md`, `CHALLENGER_B_SCOPE.md`, `ROLE_ASSIGNMENT.md`. The freeze doc exists at
   `6d954fd` (origin branch tip, documentation-only descendant of `5a983d1`), which names `5a983d1` as the
   frozen implementation SHA. No code/test material exists in `6d954fd`.
5. **"report-level verifier independence logic" as a distinct B module/symbol — `NOT_OBSERVED`.**
   Searched: full read of `receipt.py`, `discriminating.py`, `evidence`-equivalent surfaces; B has no
   `evidence.py`. The logic exists **inside** `receipt.bind_receipt_evidence` lines 21–37 and
   `discriminating.verify_discriminating_report` lines 94–101 (recorded in §8 R3 with exact paths).
6. **B material for other FRs — `NOT_OBSERVED` (absent by design, not missing evidence).**
   B has no implementation of: tail uncertainty (FR-03), T10 mapping (FR-04), verifier attestation
   provenance/self-check (FR-06), persisted run-manifest consumption by the receipt or unique
   attempt/idempotency identity (FR-07/FR-08), resource consistency/stale lease (FR-09), schemas (FR-10),
   plan chain (FR-11), Match comparability (FR-12), no-overlap (FR-13), technical QC (FR-14), render
   round-trip/E2E (FR-15). Reconciliation §7 confirms "none" for FR-03/FR-04 and "tests only" for FR-05.
7. **B's stated 803 additions — not reproducible.**
   `git diff --numstat 8bd7039 5a983d1` sums to 16 files / 1032 additions / 0 deletions; the mandated
   `50fa583 → 5a983d1` diff is 17 files / 1085 additions (the extra 53 lines are `ROLE_ASSIGNMENT.md`).
   B's freeze doc line 48 says `803`; recorded as an observed discrepancy, not used as evidence.
8. **No protected media / provider / network use by this lane.** Candidate B code was read via `git show`
   only; no B branch checkout, no reset/clean/force, no push, no writes outside this memo.

## 10. Handoff

| Field | Value |
| --- | --- |
| Status | `EXTRACTION_COMPLETE` |
| Lane | `L11-candidate-b-extraction` on `disc/L11-candidate-b-extraction` |
| Base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| B head extracted | `5a983d1487a879751b594fb59d53a317614d8092` (origin tip `6d954fd`, docs-only) |
| B diff base | `50fa58344c77188cb240b77e49a7c974c6a5b2cc` (authority base; literal parent of `5a983d1` is `8bd7039`) |
| Memo path | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L11-candidate-b-extraction.md` |
| Changed paths | this memo only |
| Memo commit SHA | reported in the lane handoff message |

**Per-contribution portability verdicts**

| ID | Contribution | Verdict |
| --- | --- | --- |
| D1 | atomic run-manifest persistence primitive | `NEEDS_ADAPTATION` (body portable; digest-recompute + runner/schema wiring required) |
| D2 | durable-artifact-path helper | `NEEDS_ADAPTATION` (body portable; evidence only after authoritative runner consumes it) |
| A1 | fail-closed `ctts` | `NEEDS_ADAPTATION` (A has zero `ctts` handling; blocker shape + fixtures new) |
| A2 | fail-closed edit-list origin | `NEEDS_ADAPTATION` (refuse only non-deterministic forms; A's `origin_nonzero` mapping must stay) |
| A3 | ambiguous multi-timing-track fail-closed | `NEEDS_ADAPTATION` (B has no real selector; A must bind explicit selected video stream) |
| A4 | receipt digest/subject/observation/stream equality | `NEEDS_ADAPTATION` (A named-input shape differs; two checks absent; must sit behind run/candidate binding) |
| T1 | B2 adversarial matrix | `NEEDS_ADAPTATION` (rewrite against A fixtures/report shape; A's normative regression stays) |
| T2 | naive-FPS-vs-enumerated-PTS discriminator | `NEEDS_ADAPTATION` (generalize A's helper; diagnostic only; never source truth) |
| T3 | M-8 mutation battery (+ Cold list/dict) | `NEEDS_ADAPTATION` (rewrite against `validate_candidate`; Cold cases are A-new regression guards) |
| R1 | B2 parallel authority | `NOT_PORTABLE` (REJECT) |
| R2 | current B M-8 validator | `NOT_PORTABLE` (REJECT; `TypeError` on list/dict demonstrated) |
| R3 | report-level verifier independence | `NOT_PORTABLE` (REJECT; independence stays attestation-bound) |

**Key facts the root needs next**

1. All 9 non-REJECT contributions exist in B and are individually locatable; **no extraction item is
   `NOT_OBSERVED` except the three explicitly listed** (T3 Cold cases, T2 dedicated test, A3 B-side
   selector implementation).
2. `git diff 50fa583 5a983d1 -- src/gate3 tests/gate3 schemas/gate3 scripts` is empty: **zero** canonical
   A paths are touched by B. Every port is a deliberate, bounded insertion.
3. Highest-value genuine A additions B supplies: the two T1 supplementary report-check tamper cases, the
   all-probe T2 sweep, the Cold T3 cases (A already passes), and the D1/D2 primitives.
4. B's blanket edit-list refusal (A2) and its missing selector parameter (A3) are the two places where
   naive copying would either regress A (`test_origin`) or reproduce a non-implementation.
5. Recommended port order (dependency-honest): R-boundary guards first, then D1/D2 (FR-08, no deps),
   A1–A3 (FR-02, after FR-01 named-byte authority), T3 (FR-05), T2 (FR-02 diagnostic), A4 (FR-07, after
   FR-06/FR-08/FR-09/FR-14/FR-15), T1 (FR-07 certification surface).
