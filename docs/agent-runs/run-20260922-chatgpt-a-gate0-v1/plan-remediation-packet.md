# Evidence-DAG implementation-plan remediation packet

## Purpose

Prepare the next Gate-0 plan-revision owner to repair the frozen implementation plan without changing the
certified evidence-DAG revision-7 architecture.

This is a **preparation artifact**, not a replacement implementation plan, not implementation authority,
and not a claim that the plan has been repaired.

Frozen subject:
- plan freeze `7e849a4f76060b05961c2b6041a267db6fb0f6bf`
- plan blob `827ad4e19f56812562dc93376a36f33204800a8d`
- governing certified spec freeze `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- spec blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
- plan verdict `GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`.

## Non-negotiable remediation rule

One bounded plan-revision generation should repair the plan **only**. Do not:
- widen or reinterpret the certified revision-7 spec;
- implement runtime code from the broken plan;
- run Generation B;
- run a live signed probe;
- touch protected media;
- use provider/model APIs;
- install/download dependencies or models;
- claim owner approval.

## Required repair set

### R-PB1 — nested Git trees

Replace the single `git mktree` call that feeds full nested paths with a real recursive tree builder:
build child trees bottom-up (or an equivalent isolated-index/write-tree method), then attach subtree ids
at each parent. Add a RED test using at least two nested levels.

Independent synthetic confirmation in this ChatGPT lane:
`git mktree` on `nested/dir/deep.txt` exits 128 with
`fatal: path nested/dir/deep.txt contains slash`.

### R-PB2 / R-PB9 / R-PB11 — predicate registry and gate coverage

- Correct the predicate count to the certified spec's 29 ids.
- Implement and test P10.
- Register P22, P23 and P24.
- Ensure P23 covers every `MACHINE_REQUIRES_TIER1` predicate except P23 itself, including aggregate
  P22.
- Add a mechanical spec-table-to-registry bijection test so future count drift cannot be hidden.
- Add V-18 class-A security-branch-selector implementation/test coverage.
- Make “gap count = 0” mechanically derived rather than prose.

### R-PB3 — synthetic signed-image fixture

- Write 32 raw digest bytes with `bytes.fromhex(...)`, not 64 ASCII hex bytes.
- Correct `ident_offset`.
- Correct the `nSpecialSlots` field offset.
- Add direct parser assertions for team identifier, special-slot count, digest-slot widths, and exact total
  fixture length before using the fixture in higher-level tests.

### R-PB4 — authority/generation identity derivation

Make one canonical generation-ordinal/ancestry derivation routine and use it in both authority production
and P2 verification. The test must prove producer/verifier identity equality from the same ancestor set
and fail on a deliberately altered ancestry input.

### R-PB5 — hash-domain separation

Introduce explicit types/names for:
- content SHA-256;
- Git blob object id;
- Git commit/tree object ids.

Never compare them as interchangeable strings. For P18b/P20, prove pre-image absence by enumerating the
finite governed tracked-path set, reading each blob's bytes, computing **content SHA-256**, and comparing
that digest to the recorded evidence digest.

Independent synthetic confirmation in this lane shows a Git blob id and SHA-256 of identical content are
different domains.

### R-PB6 — projection/privacy domain

- Materialize explicit unbound entries for special slots -4 and -6.
- P13 must not scan opaque CodeDirectory binary bytes as a textual privacy surface.
- P13 must scan retained textual `identity.json`.
- Test both false-positive resistance on opaque binary content and detection of a prohibited textual value.

### R-PB7 — S8 exact retention

- Extraction failure must map to the governed fail-closed code, not escape as an uncaught `ValueError`.
- Exact S8 extraction/retention must preserve the authoritative byte stream.
- Any “inert transform” used only to prove non-load-bearing behavior must be demonstrably byte-preserving
  with a test that fails if it rewrites the payload.

### R-PB8 — package/P21

- Blob creation for objects referenced by a new tree must use `hash-object -w`.
- P21's diff must use the certified `--diff-filter=MDRT` domain so a legitimate additive hop is not
  rejected.
- Align `added_paths` with the spec and the expected result-path set; do not include S8 in a set whose
  test excludes it.
- Add one lawful-addition positive test and one mutation/deletion/rename negative test per governed class.

### R-PB10 — Task-16 non-execution boundary

The plan review must not accidentally execute real `/usr/bin/codesign`.
Use an explicit injected command path/verifier adapter or a hard refusal when the destination/input was
not verifier-constructed. Preserve all required variables (including `BUILD_ROOT`) under `set -u`.
Tests must prove that the real system binary cannot be reached from the unit-test fixture.

### R-PB12 — interfaces, task ownership, arithmetic

Before freezing the next plan:
- every declared `EvidenceDagRun` method must have exactly one implementing task;
- CLI commands must be wired to real planned methods rather than permanent sentinels;
- “leave unchanged” and “edit” lists must be conflict-free;
- each task commits every file it changes;
- cross-task fixes are moved to the owning task or the commit boundary is widened explicitly;
- traceability rows name existing tests/files;
- per-task and final expected test counts are mechanically recomputed from the actual listed tests.

## Plan-revision verification before owner review

The next plan author should run deterministic plan-lint/static checks before spawning review:
1. all referenced paths/symbols exist or are explicitly created earlier;
2. every predicate/spec row maps to one implementation owner and at least one required test where the spec
   demands machine enforcement;
3. no test calls an absolute real Mac signing binary;
4. no content-SHA256/Git-object-id comparison survives;
5. every shown GREEN assertion is reachable from the code shown in the plan;
6. task changed-file sets equal task commit-file sets;
7. test-count arithmetic is generated mechanically;
8. nested path fixture is present in the Git object-store task.

Then freeze once and run the required clean plan review from that single SHA.

## Branch-topology note

The governing spec/ruling/frozen plan are currently controller-only and absent at this lane's mandated
canonical-main base. This packet therefore does not create a second 4,763-line plan copy. The next
authoritative plan revision should be produced on the correctly routed Gate-0 authority/integration
lineage so there remains one reviewable plan identity.
