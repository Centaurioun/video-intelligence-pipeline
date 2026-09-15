# Root Verification Evidence — Static Re-Certification 1

Raw command transcript for the root's independent verification at
`CERTIFICATION_SHA = 32eb36438149ed307f8044425005838bf0c2c1f3`, and again at the post-integration
tip `eb3176f27eccf6dd593fea56d8a91e7160fa6b15`.

Root worktrees used (both clean checkouts, neither is a certifier lane and neither is the selected
worktree):

- `32eb364`: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/root-verify`
  (branch `recert1/root-verify`, tree `b3967cb0178923f8962720b67e7fe0b07858c008` = `32eb364^{tree}`)
- `eb3176f`:
  `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/post-integration-verify`
  (branch `recert1/post-integration-verify`)

Every execution used a worktree-private `TMPDIR` so that the Gate-3 heavy lease
(`<TMPDIR>/gate3-heavy-lease.lock`, `MAX_CONCURRENCY = 1`) was lane-local and could not collide with
the three concurrent certifier lanes.

---

## A. Subject identity

```
$ git rev-parse HEAD
32eb36438149ed307f8044425005838bf0c2c1f3
$ git status --porcelain | wc -l
0
$ git rev-parse HEAD^{tree}
b3967cb0178923f8962720b67e7fe0b07858c008
$ git rev-parse 32eb36438149ed307f8044425005838bf0c2c1f3^{tree}
b3967cb0178923f8962720b67e7fe0b07858c008
```

Documentation-only proof of the relationship between `32eb364` and the reported docs tip `f7f809d`:

```
$ git merge-base --is-ancestor 32eb36438149ed307f8044425005838bf0c2c1f3 f7f809d && echo YES
YES
$ git diff --name-only 32eb36438149ed307f8044425005838bf0c2c1f3 f7f809d
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R9-receipt-attempt-binding.md
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/ledger.md
docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md
docs/gates/gate3/SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md
$ git diff --name-only 32eb36438149ed307f8044425005838bf0c2c1f3 f7f809d -- . ':(exclude)docs/' | wc -l
0
$ for p in src tests schemas scripts; do a=$(git rev-parse 32eb36438149ed307f8044425005838bf0c2c1f3:$p); b=$(git rev-parse f7f809d:$p); [ "$a" = "$b" ] && echo "IDENTICAL $p $a"; done
IDENTICAL src c6f62a48cdd8bc47a6d43045d5c64b5c41ac2cb7
IDENTICAL tests 9231ca23735fe2ce21c5fa3823b7a23914ec6121
IDENTICAL schemas 664886d8468a84095711d360c3de99ac613e3c24
IDENTICAL scripts b6507318296b1010f1bae705cef9f32d5ff154c1
```

Ancestry and absence checks:

```
$ git merge-base --is-ancestor b8af3378da7c9b84a07573f5c71ca03ae86f1087 32eb364… && echo "Candidate-A base is an ancestor"
Candidate-A base is an ancestor
$ git ls-tree -r --name-only 32eb364… | grep -i challenger_b | wc -l
0
$ git ls-tree -r --name-only 32eb364… tests/gate3 | grep -c 'test_.*\.py$'
65
```

Static inventory of `def test_` methods, computed from a `git archive` of the frozen tree (not from
the working directory):

```
modules: 65 def test_ methods: 486
```

Canonical shared contract:

```
$ git rev-parse 32eb364…:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
```

Static-check base and changed-path scope:

```
$ git diff --name-only f6b4df2638273bcf10140551573fd90b5110b0b9 32eb364… | wc -l
110
```

---

## B. Authoritative runner at `32eb364` (executed first, so the conditional evidence skip does not fire)

```
$ bash scripts/run-gate3-suite.sh ; echo "exit=$?"
exit=0
modules_executed        = 65
modules_expected        = 65
complete_suite_wall_clock_seconds = 5.09797712508589
attempt_id              = attempt-20260915T121748Z-17517-a13a02c1912ed5aa
idempotency_key         = gate3-synthetic-implementation-suite
candidate_revision      = 32eb36438149ed307f8044425005838bf0c2c1f3
manifest_path           = docs/gate3/run-manifest.json
manifest_sha256         = 5dfd711836bfd2dfc97af774ab83da3cd1b88435b4a5efd77ec952c641a94c58
failures                = []
staging                 = ["docs/gate3/run-manifest.json", "docs/gate3/evidence/lease-evidence.json"]
resource.observed_wall_clock_seconds  = 5.061394208925776
resource.observed_peak_disk_mib       = 0.6070270538330078
resource.observed_max_heavy_children  = 1
resource.configured_concurrency       = 1
resource.resource_failure             = null
resource.suite_completed              = true
```

A second runner invocation produced a distinct `attempt_id`
(`attempt-20260915T122010Z-19152-09794cb63607c5de`) with `input_revision_refs =
['32eb36438149ed307f8044425005838bf0c2c1f3']` and `failures = []`, satisfying FR-08's separate
attempt-identity requirement.

## C. Complete Gate-3 unit discovery at `32eb364`

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py' ; echo "exit=$?"
................................................................................  (truncated)
----------------------------------------------------------------------
Ran 486 tests in 2.492s

OK
exit=0
```

Three further consecutive discovery runs: `Ran 486 tests in 2.559s / OK`,
`Ran 486 tests in 2.525s / OK`, `Ran 486 tests in 2.458s / OK` — deterministic summary, exit 0 each
time.

## D. Independent verifier at `32eb364`

```
$ python3 scripts/verify-gate3.py ; echo "exit=$?"
exit=0
verification_verdict      = PASS
mandatory_checks_passed   = True
mandatory_check_failures  = []
agreement                 = AGREE
checks = [
  {"check": "gate3_does_not_import_other_gates",   "result": "PASS"},
  {"check": "independent_re_derivation",           "result": "PASS"},
  {"check": "source_stream_and_tail_identity",     "result": "PASS"},
  {"check": "canonical_contract_blob_unchanged",   "result": "PASS"}
]
```

## E. Eight static gates at `32eb364`

```
$ python3 docs/agent-runs/…/root/checks/gate3_static_checks.py --repo . \
    --base f6b4df2638273bcf10140551573fd90b5110b0b9 \
    --check properties,scope,blob,placeholders,inventory,suite,verify ; echo "exit=$?"
base=f6b4df2638273bcf10140551573fd90b5110b0b9  head=32eb36438149ed307f8044425005838bf0c2c1f3  changed_paths=110
[properties] PASS   all 12 schemas declare exactly the Appendix-A property sets
[scope] PASS        integrated paths checked: 110
[blob] PASS         MATCH docs/architecture/CANONICAL_CONTRACTS.md: blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
[placeholders] PASS
[inventory] PASS    recursive load-bearing entries: 115 ; top-level-glob entries: 110 ; omitted: 5
[suite] PASS        unit exit=0 Ran 486 tests in 2.429s OK ; authoritative runner exit=0 failures []
[verify] PASS       wrapper exit code = 0 ; agreement = 'AGREE' ; checks: 4 total, 0 not PASS
OVERALL: PASS
exit=0

$ python3 … --check schemas ; echo "exit=$?"
[schemas] PASS  all 12 schemas conform structurally to Appendix A
OVERALL: PASS
exit=0
```

## F. Shipped receipt path at `32eb364` (positive control and negative controls)

```
$ python3 scripts/make-gate3-receipt.py --candidate-sha 32eb36438149ed307f8044425005838bf0c2c1f3 --passed 65
{"m3_would_be_claimable": true, "m3_blocked_by": null, "run_manifest_present": true, "evidence_errors": []}
exit=0

$ … --candidate-sha 32eb364… --passed 1000000
claimable=False blocked_by=SUITE_COMPLETENESS_NOT_DERIVED errors=['SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:1000000!=65']
$ … --candidate-sha deadbeefdeadbeefdeadbeefdeadbeefdeadbeef --passed 65
claimable=False blocked_by=CANDIDATE_IDENTITY_UNBOUND errors=['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA']
$ … --candidate-sha 32eb364… --passed 64
claimable=False blocked_by=SUITE_COMPLETENESS_NOT_DERIVED errors=['…:PASS_COUNT_NOT_ATTRIBUTABLE:64!=65']
$ … --candidate-sha 32eb364… --passed 0
claimable=False blocked_by=SUITE_COMPLETENESS_NOT_DERIVED errors=['…:PASS_COUNT_NOT_ATTRIBUTABLE:0!=65']
```

The honest path is positively claimable and the naive negative controls block. The **identity
overload** (BLOCKER-7) is visible in the same command, using the manifest the authoritative runner
itself persisted:

```
$ python3 -c "import json,pathlib;m=json.loads(pathlib.Path('docs/gate3/run-manifest.json').read_text());print(m['idempotency_key'], m['attempt_id'], m['input_revision_refs'])"
gate3-synthetic-implementation-suite attempt-20260915T122010Z-19152-09794cb63607c5de ['32eb36438149ed307f8044425005838bf0c2c1f3']

$ python3 scripts/make-gate3-receipt.py --candidate-sha gate3-synthetic-implementation-suite --passed 65
claimable = True | blocked_by = None | errors = []
$ python3 scripts/make-gate3-receipt.py --candidate-sha attempt-20260915T122010Z-19152-09794cb63607c5de --passed 65
claimable = True | blocked_by = None | errors = []
$ python3 scripts/make-gate3-receipt.py --candidate-sha NOT-A-SHA-ATTACKER-LABEL --passed 65
claimable = False | blocked_by = CANDIDATE_IDENTITY_UNBOUND
```

## G. Root re-execution of certifier evidence (adjudication controls)

RC1-C's schema-chain probe, re-run verbatim from a copy in a root worktree:

```
$ PYTHONPATH=src python3 .root-scratch/probe_schema_chain.py
NONTAIL schema errors: []
TAIL refine keys: [… 'extent_state', … 'last_frame_extent', … 'tail_measurement_ref', …]
TAIL schema errors: ["$: additional property 'extent_state' not admitted",
                     "$: additional property 'last_frame_extent' not admitted",
                     "$: additional property 'tail_measurement_ref' not admitted"]
FRAME schema errors: []
PLAN(dict placements) schema errors: ["$.placements[0]: expected ['string'], got dict"]
PLAN(str placements) schema errors: []
PLACEMENT schema errors: []
```

RC1-B's full 19-attack harness, re-run in a root worktree (harness exit 0):

```
attack-B-01 EXPLOIT  T8 DTS/reorder predicate masked on a byte-bound source_frame record
attack-B-02 EXPLOIT  source_frame interval outside the retained ordinal enumeration binds
attack-B-03 EXPLOIT  unverifiable/unrelated mapping artifact licenses a cross-space Match
attack-B-04 EXPLOIT  technical-QC PASS over a support record bound to different source bytes
attack-B-05 EXPLOIT  technical-QC PASS over a support record with no named byte authority at all
attack-B-06 EXPLOIT  fake pass count attributable only to a caller-authored manifest
attack-B-07 EXPLOIT  tampered persisted run-manifest load-bearing digest inventory is consumed
attack-B-08 EXPLOIT  run-manifest attempt identity not cross-bound to the verifier/B2 attempt
attack-B-09 EXPLOIT  caller-authored measurement artifact with no byte attribution binds
attack-B-10 EXPLOIT  resource evidence observing nothing is admitted for a claimable receipt
attack-B-11 EXPLOIT  boolean/float admitted where an integer stream index is required
attack-B-12 EXPLOIT  plan with empty source_revision_ids admits an unlisted refinement source
attack-C-01 REJECTED control: forged table/digest/stream against named bytes cannot bind
attack-C-02 REJECTED control: caller-declared zero residual cannot manufacture exactness
attack-C-03 REJECTED control: malformed attestation containers fail closed
attack-C-04 REJECTED control: REAL-scope / synthetic-principal export paths
attack-C-05 REJECTED control: absent typed provenance fields do not compare equal
attack-C-06 REJECTED control: honest chain remains binding and claimable
attack-C-07 REJECTED control: editorial-scope QC cannot reach PASS
COUNTS {"EXPLOIT": 12, "REJECTED": 7}
```

RC1-B's B-09 payload as persisted by the root re-execution:

```
artifact_digest                 = bbbbbbbb…bbbb
artifact_verified_by_module     = true
files_hashing_to_declared_digest = []
record_binding_eligible         = true
record_consumable_for_binding   = true
record_derivation               = persisted_measurement_artifact
refine_blocked                  = null
```

## H. Post-integration re-verification at `eb3176f`

After the three docs-only lane merges, all eight gates were re-run in a dedicated clean worktree:

```
head=eb3176f27eccf6dd593fea56d8a91e7160fa6b15  changed_paths=158
[placeholders] PASS
[scope] PASS        integrated paths checked: 158
[blob] PASS         MATCH c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
[schemas] PASS      all 12 schemas conform structurally to Appendix A
[properties] PASS
[inventory] PASS    recursive entries: 115 ; top-level-glob entries: 110 ; omitted: 5
[suite] PASS        unit exit=0 Ran 486 tests in 2.640s OK (skipped=1) ; authoritative runner exit=0 failures []
[verify] PASS       wrapper exit code = 0 ; agreement = 'AGREE' ; 4 total, 0 not PASS
OVERALL: PASS
```

Certifier-evidence integration is documentation-only and in scope:

```
$ git diff --name-only eb3176f… -- . ':(exclude)docs/' | wc -l
0
$ git diff --name-only 32eb364… eb3176f… -- src tests schemas scripts | wc -l
0
```

The single `(skipped=1)` at the post-integration tip is the documented conditional
(`test_persisted_evidence_if_present`), because the checker runs the unit invocation before the
authoritative runner persists the lease evidence. It is not a weakened assertion: the method still
asserts `resource_failure is None` and both ceilings whenever the evidence file exists.

## I. Root-side determinism and hygiene checks

- Three consecutive full-discovery runs at `32eb364`: identical summary, exit 0.
- Two consecutive authoritative runner invocations: distinct `attempt_id`s, `failures = []`.
- `git ls-files | grep -i 'rt-0[1-4]|runtime-certification'` returns only the runtime plan document;
  no RT execution artifact, matrix or report exists anywhere in the tree.
- The pre-existing untracked `docs/gate3/**` state in the selected worktree
  (`/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/selected`) was left
  untouched; root verification ran in separate worktrees.
