# Run Ledger — `run-20260920-gate0-build-output-identity-architecture-review`

**Main-agent-owned record.** Run identity, lane registry, handoff verification, dispositions, and
end-of-turn synchronization. Lane detail lives in `lanes/` and is referenced, never reproduced here.

**Task:** narrow architectural reconsideration of the missing build-output identity boundary in the Gate-0
recovery evidence DAG (`P-MB-14` / `U-12`). **Design research only.**
**Main agent:** Gate-0 coordinator, DeepSeek Harness, `deepseek-flash` / reasoning `high`.
**Deliverable:** `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md`.

---

## 1. Start-of-turn synchronization (frozen base)

| Item | Observed |
|---|---|
| repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` (linked worktree; `gitdir` under `/Users/yusuf/Repos/video-intelligence-pipeline/.git/worktrees/`) |
| branch | `controller/gate0/portfolio-v1` |
| local `HEAD` | `59b8bfaeeab9aa74763543755c38ca4384102687` |
| `origin/controller/gate0/portfolio-v1` | `59b8bfaeeab9aa74763543755c38ca4384102687` |
| ahead/behind vs controller remote | `0 0` |
| local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |
| `git fetch --prune origin` | exit 0, no output |
| **start disposition** | `SYNCED` — `FROZEN_BASE_SHA = 59b8bfaeeab9aa74763543755c38ca4384102687` |
| pre-existing untracked state (preserved, never added, never deleted) | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` (4 entries, unchanged at the end) |
| pre-existing tracked dirty state | none |

No child was spawned before this exact base SHA was recorded.

## 2. Authorities read before any decision

`AGENTS.md`; `docs/INDEX.md`; `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`;
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`; the 774-line Evidence-DAG specification
(`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`); the final-review closeout and
`FR3`; `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`; the historical
recovery design (`R10` `:1031`, `OD-9` `:1197–1211`, `RD-1` `:1505`, scratch rules `:506–507`, `:667–677`);
the C² specification rev-6 (§28 `:1143`, §29); the frozen revision-9 plan (existence, blob); and the
build/sign/verifier source (`scripts/stage-b-build-app.sh`, `stage-b-signed-controller.py`,
`stage-b-render-entitlements.py`, `stage-b-discover-host.py`, `verify-stage-b-sandbox.py`,
`target-safety-validate.py`, `run-stage-b-feasibility.sh`).

## 3. Lane registry

One frozen base SHA for the whole wave. Six lanes, all `REVIEW_ONLY`, all `deepseek-flash` / reasoning
`high` (repository policy: architecture, security/adversarial, evidence reconciliation, synthesis).
Each lane received an isolated worktree + local branch under
`/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/<LANE_ID>`,
declared its preflight tuple verbatim, and returned a compact handoff envelope.

| Lane | Scope | Worktree | Branch | Base | Head | Commits | Memo | Verdict |
|---|---|---|---|---|---|---|---|---|
| `LANE-A` | build/sign dataflow | `…/lanes/LANE-A` | `agent/run-…/LANE-A-build-sign-dataflow` | `59b8bfa` | `c754f3a` | 1 | `lanes/LANE-A-build-sign-dataflow.md` | `LANE_A_COMPLETE` |
| `LANE-B` | macOS bundle identity / preservation | `…/lanes/LANE-B` | `agent/run-…/LANE-B-macos-bundle-identity` | `59b8bfa` | `91fab1d` | 1 | `lanes/LANE-B-macos-bundle-identity.md` | `LANE_B_COMPLETE` |
| `LANE-C` | retention / repository fit | `…/lanes/LANE-C` | `agent/run-…/LANE-C-retention-repository-fit` | `59b8bfa` | `98cc1c4` | 2 | `lanes/LANE-C-retention-repository-fit.md` | `LANE_C_COMPLETE` |
| `LANE-D` | security / adversarial | `…/lanes/LANE-D` | `agent/run-…/LANE-D-security-adversarial` | `59b8bfa` | `432d56e` | 1 | `lanes/LANE-D-security-adversarial.md` | `LANE_D_COMPLETE` |
| `LANE-E` | graph / minimality | `…/lanes/LANE-E` | `agent/run-…/LANE-E-graph-minimality` | `59b8bfa` | `012f2f8` | 2 | `lanes/LANE-E-graph-minimality.md` | `LANE_E_COMPLETE` |
| `LANE-F` | local-spec defect interaction | `…/lanes/LANE-F` | `agent/run-…/LANE-F-local-defect-interaction` | `59b8bfa` | `454cfa8` | 1 | `lanes/LANE-F-local-defect-interaction.md` | `LANE_F_COMPLETE` |

Full branch prefixes are
`agent/run-20260920-gate0-build-output-identity-architecture-review/<LANE_ID>-<slug>`.

### 3.1 Model / reasoning verification (repository policy `AGENTS.md` §21)

Supported runtime/config evidence, inspected by the parent:

```
~/.dsh/settings.yaml → agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
```

`LANE-F` additionally observed its own session descriptor
(`"agentModel":"deepseek-flash"`, `"agentProvider":"deepseek-official"`,
`"agentReasoningEffort":"high"`). The harness exposes no per-turn served-model value; `LANE-A`, `LANE-C`,
`LANE-D` and `LANE-E` recorded that limitation explicitly as `NOT_OBSERVED` rather than claiming it. This
matches the precedent the final review **accepted** for `FR3` (config-backed verification plus the modeled
identity line, with the limit disclosed). No lane reported `ESCALATION_REQUIRED`; no lane was rejected
for model non-verification; no `max` reasoning was used.

### 3.2 Isolation preflight (parent-verified)

For every lane, `git diff --name-only <base>...<head>` returned **exactly one path** — that lane's own
memo — and `git status --porcelain` returned **empty** (no untracked residue, nothing staged). No lane
touched the canonical worktree, the 774-line spec, the historical recovery design, the architecture-reset
review, `COORDINATOR_STATE.md`, the C² spec, the revision-9 plan, runtime code, tests, scripts, or
schemas. The lane worktrees contain no `.stage-b-build/` copy; all bundle inspection was READ-ONLY against
the canonical artifact path.

| Lane | changed vs base | untracked | isolation |
|---|---|---|---|
| `LANE-A` | 1 (memo) | ∅ | PASS |
| `LANE-B` | 1 (memo) | ∅ | PASS |
| `LANE-C` | 1 (memo) | ∅ | PASS |
| `LANE-D` | 1 (memo) | ∅ | PASS |
| `LANE-E` | 1 (memo) | ∅ | PASS |
| `LANE-F` | 1 (memo) | ∅ | PASS |

## 4. Dispositions

All six lanes: **`INTEGRATED`**. Each memo is preserved in the canonical run directory (byte copy of the
lane's committed memo) and the lane's findings are integrated into the architecture review. No lane
produced candidate code; there was nothing to accept or reject beyond the memo.

| Lane | Disposition | Memo sha256 (first 16, integrated copy) |
|---|---|---|
| `LANE-A` | `INTEGRATED` | `67f36e7a65f76ff4` |
| `LANE-B` | `INTEGRATED` | `c99c671bbab6edb1` |
| `LANE-C` | `INTEGRATED` | `e0abf7302bea9e88` |
| `LANE-D` | `INTEGRATED` | `c8a236c22a3ad197` |
| `LANE-E` | `INTEGRATED` | `32cb58ccc6b6c8a2` |
| `LANE-F` | `INTEGRATED` | `15ac52b20a305b0f` |

Child closure: the harness exposes no explicit close/terminate operation for these children; each is
recorded **`COMPLETED_INACTIVE`** and must never be reused for new work.

## 5. Parent independent re-measurement (no lane claim was trusted)

The parent reproduced every material claim used in the decision, from the canonical worktree, read-only:

| Parent measurement | Result |
|---|---|
| bundle inventory | 3 regular files, 4 dirs, **0 symlinks, 0 xattrs**; total 284 KB |
| per-member digests | `Info.plist` `eeca4de8…`; executable `fa016551…` (279,856 B); `CodeResources` `6686de10…` (2,200 B) |
| Mach-O / signature structure | `LC_CODE_SIGNATURE` @ 259,392 len 20,464 ending at EOF; superblob len 7,248, 5 blobs (CodeDirectory 892 / Requirements 220 / Entitlements 811 / DER-Entitlements 481 / CMS 4,792) |
| CodeDirectory | `hashType=2` (SHA-256), `hashSize=32`, `nCodeSlots=16`, `nSpecialSlots=7`, `codeLimit=259392`, `pageSize=16384` |
| code slot 0 | recorded digest **==** `sha256(executable[0:16384])` → MATCH |
| special slots | `−1=sha256(Info.plist)`, `−2=sha256(Requirements)`, `−3=sha256(CodeResources)`, `−5=sha256(Entitlements)`, `−7=sha256(DER-Entitlements)` → all MATCH; `−4`/`−6` unused |
| **CDHash** | `sha256(CodeDirectory) = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc` → **matches `LANE-B`**; also present in the producer's `codesign-entitlements.txt` |
| PII location | `Entitlements` blob: no `@` → clean. `Requirements` blob and CMS blob: contain the leaf CN. `codesign-entitlements.txt`, `designated-requirement.txt`, `host-discovery.json:signing.common_name`: contain it (presence only; **no value copied anywhere**) |
| **B1 baseline (`LD-6`)** | `c6e5d058…` **==** `sha256(codesign-entitlements.txt[1093:1861])` = the `<?xml`…`</plist>` slice + `\n` (768 B), found by exhaustive window search → **`LANE-D`'s correction CONFIRMED; the parent's own earlier reading was wrong and is corrected in the review §2.6** |
| two representations | extraction digest `c6e5d058…` (768 B) vs standalone file `3a2c93d0…` (803 B); `plistlib.loads` equal → one policy, two byte-forms, already spliced in the tracked `C07` record |
| `CodeResources` | XML plist; `files` and `files2` **both empty**; `rules2["^Info\\.plist$"]["omit"]=true` → the signature seals **zero** resource files |
| projection size | retained set 264,342 B; zlib(6) ≈ 68 KB ⇒ ≈ 0.92 % of the 7,565,418 tracked bytes |
| repository | 666 tracked files / 7,565,418 B; pack 9.31 MiB; **zero tracked binaries**; `/Users/yusuf` already in **198** tracked files |
| gitignore | `.stage-b-build/` NOT ignored (exit 1); `docs/gate0/runs/` NOT ignored (exit 1); `output/` ignored (`.gitignore:30`) |
| absence claims | `ENTITLEMENT_ALLOWLIST_VIOLATION` in no `.py`; `derive_stage_b_v3_verdict` imported only by tests; verifier CLI has no app/bundle argument (`:529–541`) |
| **tracked PII** | exactly **7** tracked files contain an `Apple Development: …@…` CN, incl. `docs/gate0/macos-stage-b-c2-v2-receipt.md` and the **frozen revision-9 plan** |
| secret-scan coverage | `scripts/verify-workspace.sh:228–239` matches credential patterns only; **no email/personal-name pattern** ⇒ the tracked CN leak is invisible to the audit as implemented |
| repository visibility | `PASS GitHub repository visibility is private` (same verifier run) ⇒ the tracked-CN exposure is confined to private history, not a public disclosure |
| workspace verifier (pre-push) | `PASS high-confidence secret scan has no tracked-file matches`; 3 pre-existing, unrelated `FAIL`s (`local branch is not main`; `reference-pack source/map integrity`; `prototype .env.local`) — **identical to the set the final-review closeout recorded; this turn introduced no new `FAIL`** |

### 5.1 Adjudications of lane evidence

1. **`LANE-D`'s `LD-6` correction is ACCEPTED and the parent's own contrary reading is RETRACTED.**
   `c6e5d058…` is the extraction digest; `LD-6` is a derivation-protocol defect, not a missing artifact.
2. **`LANE-E`'s "no new node" verdict is ACCEPTED.** A new *object* is forced; a new *node* is not, because
   the seal can be absorbed by the existing node `S9`; un-folded, `I-1` + §4.3 ordinal totality + `I-10` +
   `V-7` force a 15th node. The net-ordinal-zero result depends on the mandatory `P-MB-1`/`P-MB-2` repair
   vacating a rank; that coupling is stated in the review.
3. **`LANE-E`'s `S9` owner = producer is OVERRIDDEN to `verifier`.** The seal fixes the *verifier's* own
   measurement subject and its destination is verifier-constructed; producer ownership would re-open the
   producer-election channel. The claim is a role claim, qualified per spec §9.5.
4. **`LANE-D`'s "no new node required" is ACCEPTED in outcome but its reasoning is not adopted as the
   load-bearing proof**, because it left the artifact/creating-stage question open; `LANE-E`'s `I-1`/`I-4`/
   `I-10`/`V-7` argument is the rigorous form. `LANE-D`'s `EP-1` is adopted as a **required** mechanism.
5. **`LANE-F`'s `P-MB-16` classification is AMENDED to `STRUCTURALLY_ELIMINATED`** under the recommended
   architecture (the designated-requirement *form* is replaced by its CodeDirectory-anchored digest), and
   its `P-MB-5` "worsening only" note is accepted with the consequence that `P-MB-5` becomes load-bearing.
6. **`LANE-C`'s 7-file tracked-PII count is CONFIRMED by the parent; its "rule-20 secret-audit finding"
   framing is CORRECTED** — the implemented scan has no email/PII pattern, so it does not detect it.
7. **`LANE-C`'s "Option A not viable" and `LANE-B`'s "principle (C) vs §10.4 tension" are ACCEPTED as
   findings and RESOLVED by the recommended privacy-reduced projection**, which is outside the option set
   the lanes were asked to evaluate. This is the substantive synthesis of the wave.

## 6. Root cause (parent, final)

> The graph has no content-addressed, retained object for the build output, and it compensates with a
> producer-authored path. Because a path is not identity, the verifier's measurement is bound to whatever
> object occupies that path at measurement time, and no predicate can distinguish "the object `N4`
> produced" from "an object swapped in afterwards". §4.1's `N4` rule — "scratch only (never a tracked
> path)" — is what makes the object unrepresentable as evidence.

Required fix: one content-addressed object, created as `N4`'s terminal act into a **verifier-constructed**
destination, whose identity (commit SHA + the re-sign-invariant CDHash class) is recorded forward and
whose bytes are durably retained and PII-free.

## 7. Terminal disposition

```
GATE0_BUILD_OUTPUT_IDENTITY_ARCHITECTURE_READY_FOR_SPEC_REVISION
```

Recommended architecture: **A′ — privacy-reduced, content-addressed, CDHash-anchored sealed build-output
snapshot**, absorbed by the existing node `S9`, with a verifier-constructed `O_EXCL` generation-scoped
destination. Graph change: redefine `S9` in place; 0 new nodes; 0 net ranked ordinals; 0 new predicates;
0 new stages; +2 sub-stages; +1 failure code; +1 verification check. `OD-9` owner disposition **required**;
`P-MB-5` must ride the same revision; `P-MB-1`/`P-MB-2`/`P-MB-3` presupposed.

## 8. Write-authority compliance

| Item | Status |
|---|---|
| 774-line Evidence-DAG spec | **NOT MODIFIED** |
| historical recovery design | **NOT MODIFIED** |
| architecture-reset review | **NOT MODIFIED** |
| `docs/gates/gate0/COORDINATOR_STATE.md` | **NOT MODIFIED** |
| C² specification | **NOT MODIFIED** |
| revision-9 plan | **NOT MODIFIED** |
| runtime code / tests / scripts / schemas | **NOT MODIFIED** |
| canonical `main` | **NOT MODIFIED** |
| files written this turn | the one architecture review; this ledger; six integrated lane memos |
| build / sign / live probe / network / provider / model download / dependency install / protected media | **NONE** |
| implementation | **NOT AUTHORIZED, NOT PERFORMED** |

The only read-only inspection outside the worktree was of the local Stage-B artifacts under
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/`. Nothing there was created,
written, chmod'ed, or signed.

## 9. End-of-turn synchronization

A commit cannot contain its own SHA, so this ledger's own introducing commit is identified structurally
as **the unique `controller/gate0/portfolio-v1` commit whose diff adds exactly this review, this ledger,
and the six lane memos**, and the post-push values are recorded by the small §9.1 amendment commit that
follows it. Both SHAs are reported in the main agent's final response. No SHA in this ledger is
fabricated; a value that could not be observed at write time is omitted rather than guessed.

| Item | Observed |
|---|---|
| work commit (review + ledger + six memos) | recorded in §9.1 after the push |
| sync-evidence amendment commit | recorded in §9.1 after the push |
| `git fetch --prune origin` (second, pre-push) | see §9.1 |
| push | non-force `controller/gate0/portfolio-v1` |
| `END_SYNC_STATUS` | see §9.1 |

### 9.1 Final synchronization evidence

Appended by the sync-evidence amendment commit after the push:

```
WORK_COMMIT       = 82df70236d5e6dce86aed7e9f7c81e14f4d4c1f3
SYNC_COMMIT       = recorded in the main agent's final response (this amendment commit)
PUSH_HEAD         = 82df70236d5e6dce86aed7e9f7c81e14f4d4c1f3
ORIGIN_CONTROLLER = 82df70236d5e6dce86aed7e9f7c81e14f4d4c1f3
LOCAL_MAIN        = e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
ORIGIN_MAIN       = e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
END_SYNC_STATUS   = SYNCED
```

Push evidence (non-force):

```
pre-push  origin/controller/gate0/portfolio-v1 = 59b8bfaeeab9aa74763543755c38ca4384102687
push      "59b8bfa..82df702  controller/gate0/portfolio-v1 -> controller/gate0/portfolio-v1"
ancestry  FAST_FORWARD_SAFE
post-push local HEAD == origin/controller/gate0/portfolio-v1 == 82df70236d5e6dce86aed7e9f7c81e14f4d4c1f3
MAIN      local == origin/main == e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  (MAIN_UNCHANGED_AND_SYNCED)
verifier  `bash scripts/verify-workspace.sh --require-pushed`:
          PASS  high-confidence secret scan has no tracked-file matches
          PASS  GitHub repository visibility is private
          FAIL x3 pre-existing and unchanged (local branch is not main;
                reference-pack source/map integrity; prototype .env.local)
          — no new FAIL introduced by this turn
```

The sync-evidence amendment changes only this ledger; the review and the six lane memos are byte-unchanged
by it. `SYNC_COMMIT` cannot name itself, so it is identified structurally as the amendment whose diff adds
exactly these §9.1 lines and is reported in the main agent's final response.
