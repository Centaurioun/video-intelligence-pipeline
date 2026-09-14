# Gate 3 Cross-Audit — Challenger B Freeze

**Status:** `FROZEN`  
**Candidate B implementation SHA:** `5a983d1487a879751b594fb59d53a317614d8092`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Owned branch:** `experiment/gate3-challenger-b-v1`  
**Gate-3 maturity:** `M1_CONTRACTED` — unchanged

## Freeze-record semantics

`5a983d1487a879751b594fb59d53a317614d8092` is the exact Candidate B implementation/content SHA independently reviewed before freeze. This file is intentionally added by one documentation-only descendant commit so that the immutable freeze record can name the already-existing candidate SHA without an impossible self-reference. The freeze-record commit adds no implementation, test, or finding changes.

After the freeze-record commit, Challenger B stops writing.

## Exact scope frozen

Candidate B is a targeted independent challenger, not a second full Gate-3 implementation. It freezes comparative evidence for five load-bearing seams:

1. verifier-side remeasurement from named ISO-BMFF container bytes plus measured-span-primary T7 VFR classification;
2. exact B2 defeating attacks, honest-chain behavior, absent-path failure, and a mandatory discriminating-fixture proof;
3. dependency-safe M-8 constrained ingress validation and malformed-field behavior;
4. receipt/verifier/subject/source-digest/measurement-`stream_index`/entry-point binding; and
5. atomic run-manifest persistence plus an explicit durable-artifact staging set.

T1–T11 were not reopened. The full 38-task Gate-3 implementation was not duplicated. Mechanical plan repairs that do not gain evidence from a second implementation remain integration findings rather than Challenger B code.

## Changed files at Candidate B implementation SHA

Exactly 16 files were added relative to the owned branch setup commit `8bd703977fe3f0d96b7fd16f0d579eeadca7c2b0`; no files were deleted:

- `docs/experiments/gate3-cross-audit/CHALLENGER_B_SCOPE.md`
- `docs/experiments/gate3-cross-audit/CHALLENGER_B_FINDINGS.md`
- `src/gate3_challenger_b/__init__.py`
- `src/gate3_challenger_b/measurement.py`
- `src/gate3_challenger_b/discriminating.py`
- `src/gate3_challenger_b/ingress.py`
- `src/gate3_challenger_b/receipt.py`
- `src/gate3_challenger_b/runmanifest.py`
- `tests/__init__.py`
- `tests/gate3_challenger_b/__init__.py`
- `tests/gate3_challenger_b/helpers.py`
- `tests/gate3_challenger_b/test_measurement.py`
- `tests/gate3_challenger_b/test_discriminating.py`
- `tests/gate3_challenger_b/test_ingress.py`
- `tests/gate3_challenger_b/test_receipt.py`
- `tests/gate3_challenger_b/test_runmanifest.py`

The independently verified GitHub comparison was one commit ahead, zero behind, with `803` additions and `0` deletions across those 16 files.

This freeze record itself is the only file added after the implementation SHA.

## Tests and adversarial probes

TDD was used for all Challenger B behavior changes. The final sandbox command was:

```text
PYTHONPATH=src python3 -m unittest discover -s tests/gate3_challenger_b -t . -v
```

Observed result: **23 tests passed, 0 failures/errors** on Linux x86_64 / Python 3.13.5. `python3 -m compileall -q src/gate3_challenger_b tests/gate3_challenger_b` also completed without error.

The frozen probes include:

- honest CFR-control / VFR-fixture chain;
- tampered reported VFR strings with real byte digests;
- expected classifications over the wrong bytes;
- invented report digests;
- absent measurement paths;
- a mandatory `fixture_is_discriminating` proof that defeats `seconds × nominal FPS` at a measured probe;
- required-check tampering;
- fail-closed `ctts` composition-offset input;
- fail-closed edit-list origin mapping;
- fail-closed ambiguous multi-timing-track input without an explicit selector;
- all six certified M-8 malformed-field mutations, plus boolean endpoint rejection;
- measurement/attestation `stream_index` mismatch;
- verifier entry point equal to producer entry point despite `independent_of_producer=true`;
- wrong subject/digest, `DISAGREE`, and non-independent verifier cases; and
- run-manifest persistence plus explicit inclusion in the durable-artifact set.

## Observed evidence

**OBSERVED / verified for this challenger candidate:**

- the owned branch setup commit has the mandated authority base as its sole parent;
- Candidate B implementation commit is exactly `5a983d1487a879751b594fb59d53a317614d8092`;
- the Candidate B implementation diff is confined to the 16 files above;
- committed `measurement.py` and `receipt.py` were independently read back at the exact candidate SHA;
- sandbox unit/compile evidence above was observed;
- no protected/archive media, provider/cloud execution, model download, production export, or real-media editing was performed;
- the six-cycle authority, implementation, adversarial, architecture, repository-readiness, and strategic-value review is recorded in `CHALLENGER_B_FINDINGS.md`.

## NOT_OBSERVED / runtime revalidation required

The following are **not** upgraded by this candidate:

- target macOS execution;
- target Python 3.14.7 behavior;
- FFmpeg/ffprobe 9.0.1 comparison against canonical synthetic fixtures;
- end-to-end canonical `src/gate3` integration;
- canonical full-suite behavior;
- canonical receipt CLI/script behavior;
- actual M3 synthetic-media run through the canonical Gate-3 runner;
- protected/archive-media behavior;
- provider/cloud/model behavior;
- production render/export/QC behavior; and
- GitHub CI/status evidence for the candidate commit — the candidate commit had no reported status contexts when checked.

These remain `NOT_OBSERVED` and/or `RUNTIME_REVALIDATION_REQUIRED` as applicable.

## Remaining integration requirements / blockers

No new architecture inconsistency was found that requires reopening T1–T11. Candidate B does **not** claim canonical integration. A selected canonical implementation still has to decide whether and how to adopt the challenger patches/tests, repair the known mechanical plan drift (including Task-6 placement and `.gitignore` prerequisite), bind both B2 measurement paths in the canonical receipt interface, perform target-Mac/FFmpeg replay, and persist/stage the canonical run manifest and evidence chain.

The Challenger B parser is intentionally narrow. It refuses `ctts`, edit-list origin mapping, and ambiguous multiple timing-bearing tracks instead of manufacturing presentation-time authority. Production support for those cases, if required, needs explicit source-native presentation-PTS handling and stream selection under the governing contracts.

## Sealed independence confirmation

Before this first Candidate B freeze, Challenger B **did not inspect**:

- `experiment/gate3-builder-a-reuse-v1`;
- any Builder A report;
- any Master Auditor report; or
- any Cold Auditor report.

Candidate A / Builder A was **not modified**. No branch or ref other than `experiment/gate3-challenger-b-v1` was written by Challenger B.

## Maturity and stop condition

This candidate supplies targeted comparative/adversarial evidence only. Gate-3 authoritative maturity remains exactly:

`M1_CONTRACTED`

The freeze-record commit is the terminal Challenger B write. **STOP WRITING after that commit.**
