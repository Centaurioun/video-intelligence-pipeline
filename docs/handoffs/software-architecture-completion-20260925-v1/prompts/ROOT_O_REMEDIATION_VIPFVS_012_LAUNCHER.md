# DeepSeek Harness — Root-O Remediation R1 / VIP-FVS 012

YOU ARE THE FRESH DEEPSEEK HARNESS EXECUTOR FOR ROOT-O REMEDIATION R1.

USE A NEW / FRESH INSTANCE.
DO NOT REUSE THE ROOT-O COLD CLOSER OR AUTHORITY-002 INSTANCE.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

## Frozen inputs

Canonical main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Original Root-O software subject / remediation base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

Root-O cold evidence:
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer@df100616ed292c4e0b546bbbb080ea26913749be`

Current admin/bootstrap authority:
`6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`

Current admin manifest blob:
`88983a25d211b57d12efb003dd9478bdc15dfecf`

Package authority:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-remediation-package-v1-authorization-20260926-v1.json`
blob:
`7622c7ea9a62b53df6c60287ccc4c18d1e7f9be6`

R1 task packet:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-remediation-vipfvs-012/task-packet.json`
blob:
`1f634ba210f2f915a077477c05c549432132cbf4`

Authority-002 ratification:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-authority-002-consequential-link-reconciliation-20260926-v1.json`
blob:
`4496480479fe8f46f1664c55fa1f4598539736b2`

Planning ref:
`planning/software-architecture-torrent-completion-v1@ddc00d971edd9220d5f11cd8695b0c53f5129020`

Remediation design:
`docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`
blob:
`d237ac84079a1c38915a5fe977c3fb3d40c0c6fb`

R1 implementation plan:
`docs/superpowers/plans/2026-09-26-root-o-remediation-vipfvs-012-plan.md`
blob:
`5f9653a453caba63db7ac40bf9cc2e8c714db205`

## Identity

root_id:
`root-o-remediation-vipfvs-012`

goal_id:
`goal-20260926-root-o-remediation-vipfvs-012`

branch:
`execution/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012`

worktree:
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o-remediation-vipfvs-012`

Base MUST be exact:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

## Authority

Modify ONLY product/test:

`src/vip_fvs/real_source_service.py`

`tests/vip_fvs/unit/test_real_source_service.py`

and the exact R1 evidence paths listed in the task packet.

Read-only:
- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/source_adapter.py`
- all other product/test/script/schema/config paths.

No main merge/mutation.
No Gate promotion.
No provider/model activity.
No dependency/model download/install.
No protected/archive media.
No production export.
No destructive Git.
No force push.

## Required method

Use:
- using-git-worktrees
- test-driven-development
- systematic-debugging on unexpected behavior
- requesting-code-review
- receiving-code-review
- verification-before-completion

## Pre-flight

Fetch and require exact main/admin/Root-O refs.

Verify package/task-packet/design/plan/ratification blobs.

Verify R1 branch does not already exist remotely.
Verify intended worktree path is not occupied by an unrelated worktree.

Materialize R1 from exact base `458960a8...`.

If any immutable input differs:
`BLOCKED_STALE_INPUT`

## Mandatory RED

Before product edit, add the bounded regression in
`tests/vip_fvs/unit/test_real_source_service.py`.

Reproduce current failure with a probe payload that has:
- no top-level `frames`;
- `packets_and_frames`;
- interleaved packet and frame rows;
- selected-stream frames;
- at least one wrong-stream frame.

Required RED cause:
current service does not expose selected frame PTS from the combined shape.

Also add negative/compatibility controls:
- packet-only combined payload gives no frame authority;
- missing/wrong `type` is not a frame;
- wrong-stream frame excluded;
- legacy direct `frames` behavior preserved;
- exact integer/string-integer timestamp rules preserved.

Do not edit product until the intended RED is observed.

## Minimal product repair

Implement ONE shared private frame-record projection inside
`src/vip_fvs/real_source_service.py`:

- if top-level `frames` is a list: use the legacy direct frame records;
- else if `packets_and_frames` is a list: accept only Mapping rows with `type == "frame"`;
- else: no frame records observed.

Route both:
- `_frame_presentation_pts`;
- diagnostic frame reading inside `_observed_pts`

through that shared projection.

Do NOT:
- treat packet PTS as frame endpoint authority;
- change selected-stream filtering;
- change timestamp alias order or integer-only rules;
- change source-native PTS/timebase semantics;
- introduce semantic/model/provider timestamps;
- edit probe/source-adapter unless this bounded hypothesis is falsified; if it is, STOP with `BLOCKED_AUTHORITY_SCOPE`.

## GREEN / local-tool proof

Run focused service tests to 0 failures.

Then generate bounded temporary local media using the already-installed ffmpeg/ffprobe only.

Run the product's exact ffprobe argv and record:
- top-level JSON keys;
- combined rows;
- measured frame rows.

Drive that measured payload through the repaired service path.

Required:
- frame presentation PTS are observed;
- former `SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED` boundary is crossed;
- packet-only timestamps are not accepted as exact frame endpoints.

No protected/archive media.

Then run:
- full `tests/vip_fvs`;
- exact Root-G protected 132-node surface.

Require no new failure.

## SOURCE-AUTH

Use current admin `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`.

If local admin ref is stale, fast-forward it non-destructively only.

Run SOURCE-AUTH contract/runtime proof.

Required:
- current root identity resolves to `root-o-remediation-vipfvs-012`;
- unauthorized-count=0;
- no DENY.

The historical J/L six-path fix must come from admin historical presence, not from widening this root's product write domain.

## Review

Request a FRESH non-author code review.

Reviewer must attack:
- direct vs combined ffprobe shape;
- packet/frame separation;
- stream filtering;
- malformed merged rows;
- legacy compatibility;
- VFR/source-native temporal authority.

Apply valid feedback only inside existing authority.
Any needed out-of-scope edit = STOP.

After review, rerun focused and wider verification freshly.

## Durability

Audit diff from exact base.

Product/test mutations must be exactly:
- `src/vip_fvs/real_source_service.py`
- `tests/vip_fvs/unit/test_real_source_service.py`

plus authorized R1 evidence paths only.

Freeze exact:
`R1_PRODUCT_TERMINAL_SHA`

Any later evidence-only commit must remain separately identified.

Push non-force.
Fetch back.
Require local == remote.
Main must still be `72c71b74...`.

## Terminal

Only if all required proofs pass:

`ROOT_O_REMEDIATION_VIPFVS_012_COMPLETE`

Report:
- R1 product terminal SHA;
- final evidence head if different;
- RED->GREEN evidence;
- exact product/test diff;
- generated-media ffprobe proof;
- VIP-FVS result;
- Root-G 132 result;
- SOURCE-AUTH result;
- review disposition;
- main unchanged;
- local==remote.

Otherwise preserve evidence and return exact blocker.
