# FINAL-FIX-REREVIEW — Gate-2 one-shot read-only re-review of the five whole-branch blockers

**Lane:** `FINAL-FIX-REREVIEW` · **Run:** `run-20260913-gate2-exec` · **Mode:** `REVIEW_ONLY`
**Pinned range:** `0ea081a425e7e705e2c297c95ded4cec0521aaf9` (before) .. `88bff2e1be00bf3717a48c00a3529cabce3d16b5` (`IMPLEMENTATION_CANDIDATE_SHA`)
**Re-issued receipts:** `2f6cce8af67807c1c72f963de37e55481f28a0c1`
**Authority blobs:** `APPROVED_DESIGN_BLOB_SHA=0fee9ae94c1640e665edd98ac11305838fd099ec`,
`DELIVERED_PLAN_BLOB_SHA=a4a8e3300a20412397b378b79cbdc613a3cce76b`,
`SHARED_CONTRACT_BLOB=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`

---

## 0. MANDATORY LANE PREFLIGHT TUPLE (each field command-verified)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=0ea081a425e7e705e2c297c95ded4cec0521aaf9
head_sha=594bc880f9f84fa8d1960eebab5175d031bf18ed
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-exec/lanes/FINAL-FIX-REREVIEW.md
```

Commands and observed output:

```
$ pwd                                      -> /Users/yusuf/Repos/video-intelligence-pipeline-gate2
$ git rev-parse --show-toplevel            -> /Users/yusuf/Repos/video-intelligence-pipeline-gate2
$ git rev-parse --abbrev-ref HEAD          -> controller/gate2/portfolio-v1
$ git rev-parse HEAD                       -> 594bc880f9f84fa8d1960eebab5175d031bf18ed
$ git rev-parse 0ea081a425e7e705e2c297c95ded4cec0521aaf9 -> 0ea081a4… (base)
$ git worktree list | grep gate2
/Users/yusuf/Repos/video-intelligence-pipeline-gate2   594bc88 [controller/gate2/portfolio-v1] locked
$ git rev-parse origin/controller/gate2/portfolio-v1 -> 594bc880f9f84fa8d1960eebab5175d031bf18ed
$ git status --porcelain=v1                -> ?? .agents/   (only)
```

`head_sha` observed is `594bc88` (two documentation-only commits after the pinned candidate:
`2f6cce8` receipts, `594bc88` run evidence/ledger). `origin/controller/gate2/portfolio-v1` equals it
in the **locally known** tracking ref; no fetch was run (network prohibited).

Authority blobs re-verified by content address, not by name:

```
$ for b in 0fee9ae9… a4a8e330… c0b665d7…; do git cat-file -t $b; done   -> blob blob blob
$ git cat-file blob c0b665d70b311dd98b7ff9f4f564b2d5750ed17b | shasum -a 256
87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa  -
```

**Isolation.** Every reviewed byte was read with `git show <sha>:<path>` or from
`git archive 88bff2e… | tar -x -C /tmp/g2rr` (HEAD extraction: `/tmp/g2rr_head`; mutants under
`/tmp/g2probe`). No test ran inside the worktree; no repository file was written except this memo;
no git mutation; no network; no install. Probes ran as
`cd /tmp/g2rr && PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 /tmp/g2probe/probe.py`.

Range shape:

```
$ git log --oneline 0ea081a4..88bff2e1
88bff2e fix(gate2): final fix cycle for the whole-branch review blockers B1-B5
$ git diff --name-status 0ea081a4 88bff2e1     -> 13 files, 667 insertions / 29 deletions
$ git diff --name-only 88bff2e1 2f6cce8a | grep -v '^docs/'   -> (empty)
$ git diff --stat 88bff2e1 2f6cce8a
3 files changed, 52 insertions(+), 35 deletions(-)   # exactly the three receipts
```

---

## 1. B1 / `M2-9` — **PASS** (closed and non-vacuous; two non-blocking comments)

### 1a. The key is derived from the SEALED protocol's own declared bounds

`git show 88bff2e1:src/gate2/evidence.py` L294–313:

```python
    # M2-9 - the meta-guard is decided from the SEALED protocol's own declared
    # bounds, and requires the independent certifier's written confirmation that
    # the protocol can return the clean negative (design section 9.6).  A sealed
    # protocol that declares no bound therefore fails this key.
    try:
        sealed_for_guard = _sealed_protocol()
        declared = dict(sealed_for_guard.inputs.experiment_bounds)
        guard = check_clean_negative_reachable(
            declared_dispositions=[member.value for member in Disposition],
            bounds=declared,
            observations_are_complete=bool(declared))
        confirmation = repo_root / METAGUARD_CONFIRMATION_PATH
        signed_off = False
        if confirmation.is_file():
            text = confirmation.read_text(encoding="utf-8")
            signed_off = all(phrase in text for phrase in
                             ("BR-1", "NO_DEFICIT_OBSERVED", "independent"))
        evidence["metaguard_reachable"] = bool(guard.reachable and signed_off)
    except Exception:
        evidence["metaguard_reachable"] = False
```

The former literal call (`bounds={"duplicate_work_count": 0}, observations_are_complete=True`) is gone;
`bounds` now comes from `sealed.inputs.experiment_bounds` and `observations_are_complete=bool(declared)`,
and `guard.reachable` is conjoined with the confirmation. The guard itself fails closed on empty
bounds (`git show 88bff2e1:src/gate2/metaguard.py` L29–31):

```python
    if not bounds:
        return MetaGuardResult(False,
                               "no experiment-local bound is declared, so the negative is vacuous")
```

### 1b. Falsifiability — empty `experiment_bounds` on a sealed protocol

```
sealed experiment_bounds = {'duplicate_work_count': 0} freeze 3bf8a3346bdef002
stripped bounds          = {} freeze 4dafd02f4cc38ab8
guard WITH sealed bounds : MetaGuardResult(reachable=True, reason=None)
guard EMPTY sealed bounds: MetaGuardResult(reachable=False, reason='no experiment-local bound is declared, so the negative is vacuous')
preconditions sealed     : PreconditionResult(met=('P1'..'P8'), unmet=())
preconditions stripped   : PreconditionResult(met=('P1','P2','P3','P4','P6','P7','P8'), unmet=('P5',))
collect_evidence metaguard_reachable = True
```

`stripped` was produced with `replace(sealed.inputs, experiment_bounds={}).seal()` — the empty bound is
re-sealed and changes the freeze digest. Removing the confirmation artifact in a temp root
(`/tmp/g2probe/no_conf`):

```
confirmation exists after removal: False
metaguard_reachable (no confirmation) = False
```

So `M2-9` is **False** for two independent real reasons (vacuous negative, missing confirmation), and
the maturity report reflects it: `drop metaguard_reachable -> M1_CONTRACTED failed=['M2-9']`.

### 1c. The confirmation's pinned implementation blob hashes equal the committed blobs of `88bff2e1`

`git rev-parse 88bff2e1:<path>` vs the hashes written in
`docs/gates/gate2/receipts/metaguard-certifier-confirmation.md` L244–250:

```
3e19975512d62d19bb24799fbbed14ade920c249  src/gate2/metaguard.py   == pinned
061d8b9bf2c32c3d7ba68cb7e70c6c99478a045e  src/gate2/decision.py    == pinned
d1df4428a6389d539af862a8ef28873e61f72569  src/gate2/evidence.py    == pinned
04ea5cd54eada4ac0d0610f8f4628a7c871987b7  src/gate2/protocol.py    == pinned
80422d593347b65d5012b9227a64099520059b51  src/gate2/runner.py      == pinned
```

All five match **exactly**, at `88bff2e1` and at `HEAD` (`594bc88`). The certifier's L1 "working-tree"
caveat is therefore factually resolved: the contents it certified are the committed candidate's
contents, so `M2-9` does not certify a wrong revision. (Corroborated by the ledger's own disposition of
L1 at `docs/agent-runs/run-20260913-gate2-exec/ledger.md:89`.)

### 1d. Comments

* **C-1 (M2-9 independence is a 3-substring prose gate).** Probe: a one-line file containing
  `BR-1 NO_DEFICIT_OBSERVED independent` makes the key True
  (`forged 1-line confirmation -> metaguard_reachable = True`). The presence of a written confirmation
  is inherent to §9.6, so this is not a defect of the wiring, but the check cannot detect a
  non-independent or fabricated confirmation. A stronger carrier is available and cheap: require a
  short structured block (certifier identity, the five pinned blob hashes, verdict) and recompute the
  five blob hashes inside `collect_evidence` rather than trusting the prose.
* **C-2 (the bound is asserted by the same module that checks it).** `_sealed_protocol()` hardcodes
  `experiment_bounds={"duplicate_work_count": 0}` while `config/gate2/default.json` declares three
  bounds (`duplicate_work_count`, `recovery_attempt_count`, `conservation_residual`). The seal makes
  tampering detectable and the empty case fails closed (1b), so this is bounded; deriving the guard's
  protocol from `config/gate2/default.json` would remove the duplication.

---

## 2. B2 / `M2-8` — **PASS** (real join, falsifiable; one comment)

`git show 88bff2e1:src/gate2/experiments.py` L63–99 adds the machine-readable map and the join:

```python
MECHANISM_CLOSURE: dict[str, str] = {
    "persistence": "T1", "cache": "T2", "queue": "T3", "scheduler": "T4",
    "retry-backoff": "T5", "lease": "T6", "vector-persistence": "T7",
    "drive-materialization": "T8", "proxy-lifecycle": "T9",
}

def mechanism_closure_conditions(closure=None, experiments=None) -> dict[str, dict[str, str]]:
    mapping = MECHANISM_CLOSURE if closure is None else closure
    registry = {e.experiment_id: e for e in (EXPERIMENTS if experiments is None else experiments)}
    records: dict[str, dict[str, str]] = {}
    for mechanism, experiment_id in mapping.items():
        experiment = registry.get(experiment_id)
        if experiment is None or not experiment.oracle:
            continue
        records[mechanism] = {"experiment_id": experiment_id, "oracle": experiment.oracle,
                              "licensed_on_fail": experiment.licensed_on_fail}
    return records
```

and `evidence.py` L283–290 consumes it:

```python
        from gate2.decision import MECHANISMS
        from gate2.experiments import mechanism_closure_conditions
        closure = mechanism_closure_conditions()
        mechanism_closure_complete = (
            set(closure) == set(MECHANISMS)
            and all(record["oracle"] for record in closure.values()))
```

The second conjunct no longer compares `MECHANISMS` against `REQUIRED_MEASURED_PATTERN`; it resolves
each mechanism's `experiment_id` through `EXPERIMENTS` and reads that experiment's `oracle`. The data
source is therefore different from the key set, i.e. a genuine join.

Falsifiability, each probe against the real function:

```
keys == MECHANISMS: True | n = 9
sample record: {"experiment_id": "T1", "oracle": "every interruption leaves a verifier-accepted state or an explicit gap", "licensed_on_fail": "persistence"}
incomplete map -> 'lease' present: False
blank T1 oracle -> 'persistence' present: False
blank ALL oracles -> n = 0
map to missing experiment -> 'persistence' present: False
map persistence->T9 (wrong but present) -> still passes: True
```

Dropping the key blocks `M2`: `drop branch_closure_recorded -> M1_CONTRACTED failed=['M2-8']`.

* **C-3 (the mapping's correspondence is asserted, not derived).** A *wrong but present* mapping still
  passes (`persistence`→`T9` above). The join proves "each mechanism names an existing experiment with a
  non-empty oracle", not "each mechanism is closed by the design's §10.1 experiment". A minimal
  strengthening: assert `MECHANISM_CLOSURE[m]` equals the experiment whose `licensed_on_fail` (or an
  explicit `closes` field) names `m`, which would also surface the two entries whose FAIL limb licenses
  nothing (`queue`→`T3` `NO_MECHANISM_MAPPED`, `drive-materialization`→`T8` `NOT_NEEDED_BY_GATE2`).

---

## 3. B3 / `M3-4` — **PASS** (derived from signals, falsifiable; two comments)

`git show 88bff2e1:src/gate2/discrimination.py` L106–116:

```python
def run_discrimination(case: DiscriminationCase) -> DiscriminationResult:
    """A case passes when the signals DERIVE its class and the false signals do not.

    The class is derived by ``gate2.decision.classify_signals``; it is never read
    from the case's declared label, so flipping a single signal symbol flips the
    result.
    """
    from gate2.decision import classify_signals
    positive_detected = classify_signals(case.positive_signals) is case.deficit_class
    false_rejected = classify_signals(case.false_signals) is not case.deficit_class
    return DiscriminationResult(case.case_id, positive_detected, false_rejected)
```

The old `all(bool(value) for value in case.positive_signals.values())` literal test is gone; the class
now comes from `decision.classify_signals` (`decision.py` L77–105, seven ordered rules).

Falsifiability, over the committed table:

```
errno8_as_capacity        declared=C1 derived_pos=C1 derived_false=None pos=True false_rej=True
cold_start_as_latency     declared=C2 derived_pos=C2 derived_false=None pos=True false_rej=True
expiry_as_data_loss       declared=C3 derived_pos=C3 derived_false=None pos=True false_rej=True
distinct_attempts_as_duplication declared=C4 derived_pos=C4 derived_false=None pos=True false_rej=True
cold_rebuild_as_recovery_time    declared=C5 derived_pos=C5 derived_false=None pos=True false_rej=True
invalidation_as_amplification    declared=C6 derived_pos=C6 derived_false=None pos=True false_rej=True
missing_carrier_as_missing_fact  declared=C7 derived_pos=C7 derived_false=None pos=True false_rej=True
flip coverage_complete -> derived: None
wrongly declared case positive_detected: False
```

The wrong-class case is a real `DiscriminationCase("wrong", DeficitClass.C1, …,
{"named_resource": False, "bounded": False}, …)`; its signals derive `None`, so `positive_detected` is
`False`. Dropping the key blocks at `M2`: `drop class_discrimination_complete -> M2_SCAFFOLDED
failed=['M3-4']`.

### 3b. The `errno=8` verdict is signal-derived, not a prose substring

`discrimination.py` L26–42:

```python
ERRNO8_SIGNALS: dict[str, object] = {
    "named_resource": False, "bounded": False,
    "coverage_complete": True, "resolver_errno": True,
}

def errno8_verdict(signals: Mapping[str, object] | None = None) -> str:
    from gate2.decision import DeficitClass, classify_signals
    observed = ERRNO8_SIGNALS if signals is None else signals
    return "CAPACITY" if classify_signals(observed) is DeficitClass.C1 else "NOT_CAPACITY"
```

```
errno8_verdict default: NOT_CAPACITY | named+bounded: CAPACITY
```

### 3c. Comments

* **C-4 (`decide()` does not consume `classify_signals`).** `classify_signals` is called only by
  `run_discrimination` and `errno8_verdict`; `decide()` (L142+) still takes `classification` as a
  caller-supplied sealed input. This is design-faithful (the class mapping is input `I6`), and it means
  the `classify_signals` precedence **cannot** bypass `decide`'s ambiguity rule — `decide` never sees
  it. Verified: `"classify_signals" in ...split('def decide')[1]` → `False`.
* **C-5 (precedence is real but latent).** `classify_signals` is first-match-wins, so a signal set
  satisfying two rules silently yields the earlier class
  (`{"named_resource","bounded","coverage_complete","absent","not_rebuildable","illegal_transition",
  "carrier_absent","fact_available"}` → `C1`). No committed case overlaps: every positive set
  satisfies exactly one rule and every false set satisfies none (programmatic overlap scan, quoted
  above). The latent ambiguity only matters if a caller ever feeds overlapping signals; an
  "at most one rule may match" assertion inside `classify_signals` would make it explicit.
* The prose assertion `assertIn("observability", case.distinguisher.casefold())`
  (`tests/gate2/unit/test_discrimination.py:25-28`) still exists but is no longer load-bearing for
  `M3-4`; the signal-derived tests at L30+ carry the criterion.

---

## 4. B4 / `M2-7` — **PASS** (whole-scope scan + scope attestation, all required probes fail closed; four comments)

`git show 88bff2e1:src/gate2/evidence.py` L66–143:

```python
GATE2_ARTIFACT_ROOTS: tuple[str, ...] = ("src/gate2", "schemas/gate2", "config/gate2",
                                         "tests/gate2")
GATE2_ARTIFACT_FILES: tuple[str, ...] = ("scripts/verify-gate2.sh",)
SCANNER_SELF = "src/gate2/evidence.py"
_MEDIA_ACCESS_PATTERN = (
    r"import\s+(?:cv2|ffmpeg|av|moviepy|imageio)\b"
    r"|subprocess\.[A-Za-z_]+\([^)]*ffmpeg"
    r"|open\([^)]*\"\.(?:mp4|mov|mxf|mkv|avi)\""
)
...
def _scan(root: Path, pattern: str, extra_files: tuple[Path, ...] = ()) -> bool:
    files = [p for p in gate2_artifacts(root) if str(p.relative_to(root)) != SCANNER_SELF]
    files.extend(extra_files)
    if not files:
        return False  # fail closed on an empty scope
...
def egress_attestation_matches_scope(repo_root: Path) -> bool:
    ...
    for counter in ("transmitted_bytes", "protected_or_real_media_reads",
                    "provider_or_cloud_calls", "model_downloads"):
        if document.get(counter) != 0:
            return False
    declared = set(document.get("scanned_artifact_scope", ()))
    actual = set(GATE2_ARTIFACT_ROOTS) | set(GATE2_ARTIFACT_FILES) | {
        "docs/gates/gate2/receipts"}
    return declared == actual
```

and the key is the conjunction (`evidence.py` L261–270):

```python
        evidence["local_only_zero_egress"] = bool(
            scan_egress_surface(repo_root)
            and scan_media_surface(repo_root)
            and egress_attestation_matches_scope(repo_root))
```

The old body — `for path in sorted((repo_root / "src/gate2").rglob("*.py"))` — is gone.

### 4b. Coverage and the required falsifiability probes

```
baseline egress/media/attest: True True True
scanned artifact count: 66           # src/gate2, schemas/gate2, config/gate2, tests/gate2,
                                     # scripts/verify-gate2.sh, docs/gates/gate2/receipts/*.md
network: 'import socket'                       DETECTED
network: 'from urllib import request'          DETECTED
media:   'import cv2'                          DETECTED
media:   subprocess ffmpeg list                DETECTED
media:   imageio.v3.imread                     DETECTED
media:   av.open                               DETECTED

plant a real file inside the scope (src/gate2/planted.py, "import socket\nimport cv2\n"):
egress/media on planted root: False False
collect_evidence local_only_zero_egress: False
```

Attestation removal and drift (`/tmp/g2probe/no_conf`, `/tmp/g2probe/stale`) and the verifier path:

```
no-attestation root: False
transmitted_bytes=12 -> False
scope list drift -> False
```

Independently re-run through the committed verifier wrapper
(`scripts/verify-gate2.sh`, which now calls `scan_egress_surface && scan_media_surface &&
egress_attestation_matches_scope`):

```
== Gate-2 whole-scope egress and media scan (M2-7) ==
PASS  no network or media access surface in the Gate-2 artifact scope, and the scope attestation matches
```

### 4c. The scanner's own module exclusion

`SCANNER_SELF = "src/gate2/evidence.py"` and the filter is exact string equality
(`str(p.relative_to(root)) != SCANNER_SELF`), so it excludes exactly one path and **cannot** hide a
surface in any other artifact. Probe of the bound: planting a real `import socket` at the top of
`evidence.py` in a scratch copy leaves the scan True and the key True
(`egress scan on self-planted root: True`, `collect_evidence local_only_zero_egress: True`). That
residual is not exploitable in any new way — a writer who can edit `evidence.py` can already make the
scanner return `True` — but it does mean the declared scope contains one unaudited file (see C-6).

### 4d. Comments

* **C-6 (the media pattern is materially incomplete and partly degenerate).** Probe results:

```
from cv2 import VideoCapture      media=False  *** MISSED ***
import decord                     media=False  *** MISSED ***
torchvision.io.read_video         media=False  *** MISSED ***
open("clip.mp4")                  media=False  *** MISSED ***
open('clip.mp4')                  media=False  *** MISSED ***
subprocess.run(["ffprobe", ...])  media=False  *** MISSED ***
from moviepy.editor import ...    media=False  *** MISSED ***
cv2.VideoCapture("a.mp4")         media=False  *** MISSED ***
open(".mp4")                      media=True   # the only form the third alternative matches
importlib.import_module("socket") media=False net=False  *** MISSED ***
```

The third alternative requires the opening quote to be immediately followed by `\.`, so the canonical
`open("clip.mp4")` never matches. The first alternative covers `import cv2` but no `from cv2 import …`
form, unlike the network pattern which anchors `^\s*(?:import|from)\s+`. *Minimal correction:* replace
the media alternative with a `from`-aware, quote-agnostic form, e.g.
`(?m)^\s*(?:import|from)\s+(?:cv2|av|moviepy|imageio|decord|torchvision|ffmpeg)\b` plus
`\bVideoCapture\b|\bVideoFileClip\b|\bread_video\b|\bffprobe\b` plus
`open\([^)]*["'][^"']*\.(?:mp4|mov|mxf|mkv|avi|webm)["']`; add
`importlib\.import_module\(|__import__\(` to the egress alternation. Non-blocking because, at the
certified revision, no such surface exists anywhere in the tree (whole-tree grep below), so `M2-7`'s
current value is correct — but the check's future falsification power is weaker than it claims.
* **C-7 (scope completeness is asserted against the code's own constant, not the artifact set).**
`egress_attestation_matches_scope` compares the JSON list with `GATE2_ARTIFACT_ROOTS | FILES |
{receipts}` — the same constants `gate2_artifacts()` walks. Probe: an artifact added *under* a listed
root fails closed (proved in 4b), but an artifact added *outside* every listed root is neither scanned
nor noticed:

```
(tmpo/"docs/gates/gate2/notes/evil.py").write_text("import socket\nimport cv2\n")
(require/gate2.lock).write_text("import socket\n")
egress/media/attest on out-of-root root: True True True
collect_evidence local_only_zero_egress: True
```

So the `basis` text in `config/gate2/egress-attestation.json` — "adding an artifact without extending
this list fails M2-7 closed" — holds only for artifacts added under the six listed roots. Enumerated
Gate-2 paths outside the declared scope at `88bff2e1`: `requirements/gate2.lock`,
`docs/gates/gate2/COORDINATOR_STATE.md`, `docs/agent-runs/run-20260913-gate2-wp{1,2}/**`,
`docs/superpowers/{plans,specs}/2026-09-13-gate2-*`. None is executable, so the material egress risk is
confined to paths that *are* scanned. *Minimal correction:* derive the actual scope from
`git ls-files` (filtered to `*gate2*`, excluding `docs/agent-runs` and the two authority docs) and
require the attestation list to equal that derived set, instead of the module constants.
* **C-8 (only `*.md` in `docs/gates/gate2/receipts` is read).** The declared root
`docs/gates/gate2/receipts` is scanned as `rglob("*.md")`, so a non-markdown file with the same
directory prefix would be in the declared scope but unread (harmless: it is skipped, not trusted).
* **C-9 (the scanner module is inside the declared scope but excluded from its own scan).** See 4c.
Either remove `src/gate2/evidence.py` from the declared scope and say so, or keep a self-scan with a
pattern that does not match its own literal (the current patterns do not self-match — the exclusion is
belt-and-braces, so documenting that would be clearer than an unexplained skip).

---

## 5. B5 / receipts — **PASS** (candidate SHA named, mappings machine-verified, deciding text added; one comment)

`git diff --name-status 88bff2e1 2f6cce8a`:

```
M  docs/gates/gate2/receipts/m2-scaffolded-receipt.md
M  docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md
M  docs/gates/gate2/receipts/scope-receipt.md
```

and `git diff --name-only 88bff2e1… 2f6cce8a | grep -v '^docs/'` is **empty** — `X..Y` is
documentation-only, exactly the three receipt files. (The later `594bc88` adds only
`docs/agent-runs/run-20260913-gate2-exec/**`.)

Both criterion receipts name the candidate:

```
$ git show HEAD:docs/gates/gate2/receipts/m2-scaffolded-receipt.md | sed -n 3p
**`CERTIFIED_CANDIDATE_SHA`:** `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
$ git show HEAD:docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md | sed -n 3p
**`CERTIFIED_CANDIDATE_SHA`:** `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
```

Mappings parsed out of the committed receipts and compared with `gate2.verify`:

```
m2-scaffolded-receipt.md      receipt==code: True | rows 9
m3-synthetic-ready-receipt.md receipt==code: True | rows 8
```

Every row now carries a third column that states what actually decides the criterion
(`| Criterion | Derived evidence key | What actually decides it |`), e.g.

```
| `M2-7` | `local_only_zero_egress` | the **whole Gate-2 artifact scope** has no network-import and no media-access surface, and `config/gate2/egress-attestation.json` declares zero counters and matches the audited scope |
| `M2-8` | `branch_closure_recorded` | all 13 fault classes are registered **and** every one of the nine mechanisms is joined to the experiment oracle that closes its branch (a blank oracle or incomplete map fails closed) |
| `M2-9` | `metaguard_reachable` | the meta-guard accepts the **sealed protocol's own** declared bounds (a protocol with no bound fails closed) **and** the independent certifier's written confirmation exists |
| `M3-4` | `class_discrimination_complete` | the deficit class is **derived from the signals** by `decision.classify_signals`; every `C1`–`C7` case derives to its declared class and its false-suggestion set derives to a different one |
```

The m2 receipt also pins the confirmation's five blobs and asserts they are "the blobs of
`CERTIFIED_CANDIDATE_SHA`" — independently verified in §1c to be true.

* **C-10 (ledger contradicts the receipts at HEAD).** `docs/agent-runs/run-20260913-gate2-exec/ledger.md`
  §2 says `CERTIFIED_CANDIDATE_SHA` = `88bff2e1…` (line 40) but §12 "Candidate versus bookkeeping
  identity" still says:

```
`CERTIFIED_CANDIDATE_SHA` = `0ea081a425e7e705e2c297c95ded4cec0521aaf9` — the SHA that produced the verified evidence.
```

  This is the same candidate/bookkeeping confusion BLOCKER-5 was raised against, in a document added
  after the receipts. *Minimal correction:* change the §12 SHA to `88bff2e1be00bf3717a48c00a3529cabce3d16b5`
  and describe `2f6cce8a`/`594bc88` as bookkeeping-only. Documentary; no criterion verdict changes.
  `scope-receipt.md` is *not* required to name the candidate (BLOCKER-5 named only the m2/m3 receipts)
  and its four required `M3-7` phrases are intact.

---

## 6. No new defect — falsification attempts on the fixes themselves

| Attempt | Result |
| --- | --- |
| Plant a network import inside the scope | key drops (4b) — no defect |
| Plant a media access (`import cv2`) | key drops (4b) — no defect |
| Plant `open("clip.mp4")` / `from cv2 import VideoCapture` / `import decord` / `torchvision` / `ffprobe` / `moviepy` | **missed** — C-6; not a blocker at this revision (no such surface exists) |
| Plant a network import in `evidence.py` itself | missed — C-9; bounded (writing the scanner already defeats the scan) |
| Add an artifact under an unlisted root | missed — C-7; six named roots do cover the executable Gate-2 set |
| Remove the M2-7 attestation / drift a counter / drift the scope list | all fail closed (4b) — no defect |
| Empty a mechanism's oracle / drop a mechanism from the closure map / point at a missing experiment | all drop the mechanism (§2) — no defect |
| Swap a closure mapping to a wrong-but-existing experiment | still passes — C-3 |
| Flip one positive signal (`coverage_complete`) on the C1 case | derived class becomes `None` (§3) — no defect |
| Declare a case with the wrong class | `positive_detected` is `False` (§3) — no defect |
| Feed two classes' signals at once | first-match wins (`C1`); unreachable from `decide`, which does not call `classify_signals` — C-5 |
| Are the new tests tautological? | No test is "cannot fail": each mutates real inputs and asserts a real predicate. Two are *weak*, not tautological — `test_m2_9_is_false_when_the_protocol_declares_no_experiment_local_bound` passes `bounds={}` **and** `observations_are_complete=False` (two causes, so it cannot isolate either; my §1b probe isolates both), and `test_m2_9_requires_the_independent_certifier_confirmation` only re-reads the file the check reads (my temp-root probe adds the missing end-to-end assertion). `test_m2_7_fails_when_the_scope_attestation_is_missing_or_stale` exercises only the missing-file branch, not a stale list. None of these is a defect; they are coverage gaps. |

Extra, non-blocker changes carried by the same commit, verified not to regress:

* `protocol._MECHANISM_PATTERN` widened from `\b…\b` to `(?<![A-Za-z0-9])…(?![A-Za-z])`. It is a
  fail-closed tightening: `lease_id`, `redis_url`, `nats_stream`, `sqlite3`, `qdrant_collection`,
  `sqlite_backend` now match where they previously did not (`lease`, `please lease`, `durable queue`,
  `vector service`, `drive materializer`, `proxy service` still match; `balance sheet` and
  `release notes` still do not). No committed fixture or protocol input is rejected as a result —
  the 233-test suite passes.
* `SealedProtocol.verify` now raises `ProtocolError` for a non-mapping payload, a non-mapping input
  value, and an unknown key (probed: all three raise; a valid subset verifies `True`).
* `faults._j` now rejects a chain that does not start at `AVAILABLE`, matching
  `model.recovery_predicates` R-6 (L251–255). The representative payload
  `{"chain": ["AVAILABLE", "CLEANED"]}` keeps its previous outcome (`ILLEGAL_TRANSITION`), so `M2-3`
  and the register are unchanged; the two readers of `LEGAL_RETENTION` now agree on well-formedness.
* `test_protocol_fixtures.py` renamed `test_all_five_fixtures_exist` →
  `test_all_six_fixtures_exist`, matching the six names the body already asserted.

---

## 7. Maturity — independently re-derived

Scratch extractions (`git archive <sha> | tar -x -C /tmp/g2rr`, `/tmp/g2rr_head`), Python 3.14.7,
matching `config/gate2/default.json` `runtime.observed_version`:

Candidate `88bff2e1`:

```
$ cd /tmp/g2rr && PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/gate2 -t .
Ran 233 tests in 0.491s
OK                                    # 233 "... ok" lines; exit 0
$ bash scripts/verify-gate2.sh
PASS gate2 suite / shared contract digest / Gate-0 surface digest / M2-6 / M2-7 / M3-8
PASS derived maturity is M3_SYNTHETIC_READY
Gate-2 verification complete          # VERIFIER_EXIT=0
```

HEAD `594bc88` (same, since only docs changed):

```
Ran 233 tests in 0.520s
OK
Gate-2 verification complete          # VERIFIER_EXIT_HEAD=0
```

`collect_evidence` over the committed candidate:

```
n keys = 17 | all true = True | false keys = []
maturity: M3_SYNTHETIC_READY | m2: True | m3: True | failed: []
  drop metaguard_reachable          -> M1_CONTRACTED failed=['M2-9']
  drop branch_closure_recorded      -> M1_CONTRACTED failed=['M2-8']
  drop class_discrimination_complete -> M2_SCAFFOLDED failed=['M3-4']
  drop local_only_zero_egress       -> M1_CONTRACTED failed=['M2-7']
```

All 17 criteria are true and each of the four re-fixed keys is load-bearing. `M4` is unreachable:

```
$ PYTHONPATH=src python3 -m gate2.cli maturity           -> "maturity": "M3_SYNTHETIC_READY",
                                                            "m4_ready": false, "mechanism_justified": false
$ PYTHONPATH=src python3 -m gate2.cli maturity --request-maturity M4_OUTCOME_GATED_READY
MaturityError: M4_OUTCOME_GATED_READY cannot be claimed: it requires a frozen authorized real
workload, a frozen upstream dependency set and a valid preregistered outcome protocol
exit=2
```

---

## 8. Prohibitions

```
$ git diff 0ea081a4 88bff2e1 | grep -E '^\+' | grep -E '^\+[[:space:]]*(import|from)[[:space:]]'
   -> only gate2.* and stdlib (dataclasses, pathlib, tempfile, re, json) imports; no socket/requests/
      urllib/http/aiohttp/httpx/cv2/media/provider import
$ git diff --name-status 0ea081a4 88bff2e1 -- requirements/     -> (empty; no dependency change)
$ git diff 0ea081a4 88bff2e1 -- src/ scripts/ config/ | grep -E '^\+' \
      | grep -inE 'M3_SYNTHETIC_READY|M4_|M2_SCAFFOLDED|production|provider|download|install'
   -> only the attestation JSON's counter names (provider_or_cloud_calls, model_downloads) and its
      no-network scope note; no maturity literal and no provider/model/install surface added to code
$ git grep -n 'adoption.*True\|adoption": true' 88bff2e1 -- src tests schemas config   -> (empty)
$ grep -rnE '^[[:space:]]*(import|from)[[:space:]]+(socket|requests|urllib|http|ftp…)' /tmp/g2rr (whole tree)
   -> only reference-pack/ (out of scope) and src/gate0/egress.py (frozen Gate-0, untouched)
```

No network, install, provider, model, media or mechanism-adoption surface was added; no maturity
claim was added to code.

---

## 9. Final verdict

**FIXES_CLOSED_WITH_COMMENTS** — no blockers.

| # | Blocker | Verdict |
| --- | --- | --- |
| 1 | B1 / `M2-9` | **PASS** (closed, non-vacuous, hashes match `88bff2e1`) |
| 2 | B2 / `M2-8` | **PASS** (real join, falsifiable) |
| 3 | B3 / `M3-4` | **PASS** (signal-derived, falsifiable, errno=8 signal-derived) |
| 4 | B4 / `M2-7` | **PASS** (whole-scope scan + enforced attestation, all required probes fail closed) |
| 5 | B5 / receipts | **PASS** (`CERTIFIED_CANDIDATE_SHA` named, 9/9 + 8/8 mappings match code, deciding text added, `X..Y` docs-only) |
| 6 | No new defect | No blocker; C-1…C-10 recorded |
| 7 | Maturity | 233 tests OK; `verify-gate2.sh` exit 0; 17/17 criteria true; `M3_SYNTHETIC_READY`; `M4` refused (exit 2) |
| 8 | Prohibitions | **PASS** |

Non-blocking comments, in priority order for any follow-up: **C-6** (media-pattern gaps and the
degenerate `open("….ext")` alternative), **C-7** (scope asserted against code constants, not the
derived artifact set), **C-10** (ledger §12 stale candidate SHA contradicting the receipts),
**C-3** (closure mapping correctness not derived), **C-1** (M2-9 confirmation is a 3-substring prose
gate), **C-5**/**C-4** (unexercised precedence; `decide` does not consume `classify_signals`),
**C-2**/**C-9**/**C-8** (bound duplication; scanner self-exclusion; `*.md`-only receipts root), and the
three weak-test coverage gaps in §6.

**Lane status:** `REVIEW_ONLY`, one file written (this memo), no repository file modified, no commit,
no network, no install, no test executed inside the worktree.
