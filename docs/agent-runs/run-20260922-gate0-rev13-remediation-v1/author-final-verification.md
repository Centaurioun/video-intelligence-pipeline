# Gate-0 Revision-13 A2R Remediation — Author Final Verification

**Run:** `run-20260922-gate0-rev13-remediation-v1`  
**Role:** `G0_REV13_A2R_REMEDIATION_AUTHOR`  
**Branch:** `chatgpt/gate0-rev13-a2r-remediation-v1`  
**Exact author base:** `c393595f07f07a3f56e2723cda1bce5c4c1a5b5d`  
**Revision identity:** `REVISION 13 — A2R SEED-AUTHORITY REMEDIATION SUCCESSOR`  
**Verification class:** author-side static/design verification only; **not independent certification**.

## 1. Frozen inputs independently resolved

All required repository tuples were re-resolved rather than accepted from the prompt alone.

| Object | Required blob | Fresh observed blob | Result |
|---|---|---|---|
| Revision-12 subject spec | `2bb3813fbabbd2022d7cc174b276e608115af0e9` | `2bb3813fbabbd2022d7cc174b276e608115af0e9` | MATCH |
| Revision-12 ruling | `6d74229390e720945b31408ab80995a86168505a` | `6d74229390e720945b31408ab80995a86168505a` | MATCH |
| Option-A owner decision | `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` | `0e4bfa5acb8791dbb9c032d7668fb3e2d6a6eada` | MATCH |
| A2R owner decision | `591c525ce8d517d8d44e2fa9f8803a19167c2102` | `591c525ce8d517d8d44e2fa9f8803a19167c2102` | MATCH |
| RR12-1 | `c16499972c402faa21b52734dc7457fc0a4e9688` | `c16499972c402faa21b52734dc7457fc0a4e9688` | MATCH |
| RR12-2 | `ee49e08862b8efdb565079fe8b7a45cea88afa6e` | `ee49e08862b8efdb565079fe8b7a45cea88afa6e` | MATCH |
| RR12-3 | `5df4aaf4f73493642f89f140a6584cdc4610d14c` | `5df4aaf4f73493642f89f140a6584cdc4610d14c` | MATCH |
| RR12 moderator convergence | `96456c4c8ab708e80cd5a7b784c2a422d109a2ca` | `96456c4c8ab708e80cd5a7b784c2a422d109a2ca` | MATCH |
| Python runtime amendment | `5e60d34573df4def3b1603c9c3bcbee5737a34d8` | `5e60d34573df4def3b1603c9c3bcbee5737a34d8` | MATCH |
| Python runtime receipt | `74a837a2aa70b1d563681157c327800057a83893` | `74a837a2aa70b1d563681157c327800057a83893` | MATCH |
| Stage-A feasibility receipt | `8718c4a1739f4f15cef6fe815f997a267c08d11c` | `8718c4a1739f4f15cef6fe815f997a267c08d11c` | MATCH |
| Stage-A continuation ledger | `09e4853ca2d96e6bd3fe35535c377697fbd37257` | `09e4853ca2d96e6bd3fe35535c377697fbd37257` | MATCH |
| C² rev-6 | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | MATCH |
| frozen recovery implementation plan | `827ad4e19f56812562dc93376a36f33204800a8d` | `827ad4e19f56812562dc93376a36f33204800a8d` | MATCH |

The target branch was created from exactly the Revision-12 review subject. Before this memo, comparison
against the base was four commits ahead, zero behind, with changes only to the governed specification and
the new Revision-13 ruling.

## 2. Six-Cycle adversarial refinement

### Cycle 1 — FACTUAL

PASS. Every pinned immutable reviewer, moderator, owner-decision, runtime-amendment and receipt tuple was
re-resolved. The A2R constants in the candidate match the pinned owner decision:

- Python: `CPython 3.14.7 / arm64 / python@3.14`;
- Python executable SHA-256:
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`;
- lock: `requirements/gate0-macos-stage-a.lock`, SHA-256
  `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`;
- FFmpeg: `9.0.1 / arm64`, SHA-256
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`;
- FFprobe: `9.0.1 / arm64`, SHA-256
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.

No higher-authority contradiction was found.

### Cycle 2 — CONSISTENCY

PASS. Verifier resolution is explicitly distinct from seed authorization. S3/S4 are echo/coherence
surfaces only. The same A2R constants appear in the authority model, P25 closure and Tier-1 falsifier
surface. FFmpeg/FFprobe must resolve to one common exact version-specific native toolchain installation
subject/root and each must match its frozen digest.

The specification carries no current-revision stale self-reference after the dedicated scan. Historical
Revision-12 references remain only where they identify preserved predecessor/review evidence.

### Cycle 3 — CONTRACT

PASS.

- Option A remains `G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1`.
- A2R remains `G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1`.
- `P3a`, `P3b` and `P4` predicate rows are byte-identical to the frozen Revision-12 subject.
- P19 remains exactly four reference classes.
- P20 remains exactly two retention modes.
- Mode-B remains exactly two keys:
  `requirements_blob_sha256` and `cms_signature_blob_sha256`.
- no new DAG node, stage, predicate, failure code, P19 class, P20 mode or retained raw host-discovery
  artifact was added;
- `S5`/`S6` remain absent from the live node table;
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []` remains exact.

### Cycle 4 — EXPERIMENTAL VALIDITY

PASS at design/specification level. Tier-1 remains capability evidence only. The candidate does not claim
Generation-B execution, N4a measurement, an S9 event, N5 extraction, signer-event observation or live
Stage-B PASS. Runtime evidence remains `NOT_OBSERVED` where not collected. Later audit is restricted to
retained exact S1/S8 and already-authorized result/provenance surfaces and cannot claim historical host
graph re-observation.

### Cycle 5 — PROVENANCE / SAFETY

PASS at the static contract level. The 73-row deterministic adversarial matrix includes attacks for:

- producer-selected or self-consistent alternate seed subjects;
- wrong Python/FFmpeg/FFprobe bytes/digests/architecture/lock;
- mutable Homebrew drift;
- arm64 versus universal/x86_64/arm64e/malformed slice cases;
- all five dependency-bearing Mach-O load-command classes and all three explicit non-edge classes;
- unsupported future dependency-bearing command semantics;
- multi-seed executable-context propagation, divergent context resolution, cycles, ambiguous rpath and
  traversal-order permutations;
- same-byte hash/parse/load-command/materialization and host mutation/second-read substitution;
- Domain P / graph-reached Domain H versus arbitrary Cellar/outside-domain/Cellar-scan attempts;
- exact empty optional registry, runtime/config insertion, historical mpg123/zstd names and unmodelled
  optional/dlopen requirement;
- producer inventory/cardinality/order/family attacks;
- all prior oracle selector falsifiers plus test-oracle package/source-root, production `sys.path`,
  dependency-manifest, re-export/alias and ordinary-import reachability attacks.

Raw host source paths/bytes are not newly retained. Complete signed-app retention remains prohibited.

### Cycle 6 — HANDOFF / CONVERGENCE

| Finding | Status |
|---|---|
| `RR12-2-F01` | `CLOSED_IN_CANDIDATE` |
| `RR12-3-AD-01` | `CLOSED_IN_CANDIDATE` |
| `RR12-3-F01` | `CLOSED_IN_CANDIDATE` |
| `RR12-3-F02` | `CLOSED_IN_CANDIDATE` |
| `RR12-3-F03` | `CLOSED_IN_CANDIDATE` |
| `RR12-3-F04` | `CLOSED_IN_CANDIDATE` |

These are author-side candidate dispositions only. Independent Revision-13 review is still required.

## 3. Fresh mechanical closure derived from the finished candidate

| Quantity | Fresh derived value |
|---|---:|
| node count | 12 |
| conditional-node count | 0 |
| stage count | 9 |
| sub-stage count | 5 |
| rank-group count | 10 |
| dependency-edge count | 28 |
| equal-rank non-edge count | 3 |
| predicate count | 29 |
| distinct failure-code count | 29 |
| verification-check count | 21 |
| Tier-1 gate row count | 21 |
| Tier-1 adversarial row count | 73 |
| load-bearing table count | 9 |
| P19 reference-class count | 4 |
| P20 retention-mode count | 2 |
| Mode-B key count | 2 |

Fresh structural checks:

- ranks are exactly `0..9`;
- edge/rank violations: 0;
- self edges: 0;
- future/non-decreasing-rank edges: 0;
- duplicate ordered edges: 0;
- equal-rank pairs exactly equal the three declared non-edges;
- predicate↔failure-code mapping is bijective;
- `P22` appears as the aggregate gate prerequisite only in row 19;
- `P23` appears as the closure prerequisite only in row 20;
- neither P22 nor P23 recurses into rows 1–18;
- closed placeholder-token scan: 0;
- current-revision stale-reference scan: 0;
- live historical-B1 failure codes:
  `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` = absent,
  `BASELINE_ANCHOR_NOT_APPLIED` = absent;
- S5/S6 live nodes = absent.

## 4. Ruling formal/projection equality

The Revision-13 ruling's normative formal table and labelled canonical JSON projection each contain
39 fields. Fresh typed comparison found:

- key-set difference: 0;
- typed field/value differences: 0.

The projection contains the exact root `supersedes` value required by the root ruling's forward-only
protocol, bounded `supersession_scope`, the preserved Revision-12 predecessor record, both immutable
owner-decision tuples, A2R profile constants and the exact empty
`optional_tool_seed_registry_v1 = []`.

No cryptographic owner attestation is claimed.

## 5. C² / plan / safety boundary

Fresh final-candidate reads show:

- C² rev-6 blob:
  `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`;
- frozen recovery implementation-plan blob:
  `827ad4e19f56812562dc93376a36f33204800a8d`.

Therefore `C2_AMENDMENT_REQUIRED=NO`, and the frozen recovery plan is unchanged.

This authoring run executed no `otool`, no `/usr/bin/file`, no local dependency scan, no Homebrew
query, no pip operation, no dependency install, no build/sign, no Generation B, no live Stage B, no
provider/model activity and no protected/archive-media operation. It approved no runtime policy and
promoted no Gate.

## 6. Candidate file-scope discipline

Before this memo was added, the base-to-Checkpoint-C diff contained exactly two paths:

1. `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`;
2. `docs/gates/gate0/rulings/2026-09-22-rr12-a2r-seed-authority-remediation-design-ruling.md`.

This memo is the third and final path in the proposed review subject. A post-commit verification MUST
confirm that exact three-path set before a separate freeze-record commit is made. No `src/`,
`scripts/`, `tests/`, `schemas/`, implementation-plan, canonical handoff, canonical-main or
Gate-0-controller path is authorized to appear.

## 7. Author disposition

No new owner choice is required. No C² amendment is required.

`AUTHOR_DISPOSITION = READY_FOR_INDEPENDENT_REV13_REVIEW`

This is not self-certification. The commit that first contains the final specification, final new ruling
and this memo is the proposed independent-review subject. Its SHA is recorded forward-only in the separate
freeze record.
