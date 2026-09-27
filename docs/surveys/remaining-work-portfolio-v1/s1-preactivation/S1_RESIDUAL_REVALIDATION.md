# S1 preactivation residual revalidation

**Terminal proposal:** `S1_PREACTIVATION_SPLIT_REQUIRED`

**Review state:** proposed owner decision only; no execution authority

**Inspection date:** 2026-09-27

## Freshness and exact subjects

`git fetch --prune origin` completed before analysis. Fresh refs matched the objective pins:

| Subject | Verified ref / meaning | SHA |
|---|---|---|
| Canonical main | `origin/main` | `72c71b7474968fa2dc88ecf9145489226a4cc986` |
| Epoch-2 frontier recompute | `origin/planning/remaining-work-frontier-recompute-v1` | `7c2adacd85e1b4f74361b6be608c425a1d1e498b` |
| Immutable rolling-frontier package | `origin/planning/remaining-work-portfolio-execution-package-v1` | `01b5d31584143eaefbc2fc9fec7e36ebce8d7b53` |
| Goal-C convergence analysis | `origin/planning/current-candidate-convergence-analysis-v1` | `cd06555d4bab32bf2eea3202488418b79e7d65b3` |
| Current Gate-0 V7 recovery | `origin/execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2` | `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2` |
| Current admin/bootstrap authority | `origin/execution/execution-portfolio-20260924-v1/bootstrap` | `ec77cdc033b0917e9a214bb6cbb989f82868d592` |
| Root-K software candidate | Goal-C / V2 exact subject | `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` |
| Root-L durable handoff | `origin/execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion` | `10d496d723fcee601fe6e274e5325a3591fb74a9` |
| Root-O frozen product candidate | `origin/execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1` ancestor/candidate | `018e00ed291282928d204a202bd87c6e30f03904` |
| Root-O final evidence head | same Root-O execution line | `5eb56b2fd9373470dcabdf71b00b20db6fcb06ac` |

The Root-O evidence records bind the product candidate to `018e00ed…`. The evidence head is not the product base. Product, test, schema, config, and script paths are unchanged between `018e00ed…` and `5eb56b2…`. The epoch-2 recompute remains current on fresh fetch and reports `ready_count=0`; S1 remains `PARKED_OWNER_DIRECTION`. This packet is a proposal for that owner decision, not an Epoch-3 activation.

## Residual classifications

Classifications below bind to the exact candidate `018e00ed291282928d204a202bd87c6e30f03904` unless a different historical subject is stated. Later-lineage resolution is scoped to this candidate; it does not silently rewrite older records.

| Item | Classification | Exact evidence and S1 disposition |
|---|---|---|
| `ROOT-K-DEF-3` / manifest-relative source identity | `STILL_LIVE_IN_S1` | `src/vip_fvs/cli.py` resolves each manifest `source_path` with `Path(...).resolve(strict=True)` against process CWD. `tests/vip_fvs/adversarial/test_k_cli_falsify.py::test_claim7_relative_source_path_resolves_against_the_manifest_directory` remains `xfail(strict=True)` at the frozen candidate and describes CWD-dependent selection/decoy binding. Proposed S1-A. |
| `ROOT-K-DEF-9` | `REQUIRES_SEPARATE_GOAL` | Root-K handoff at `0c76c8f…` records that K rejects 64-hex revision IDs and requires membership in `policy.revision_scope`, while Root-G accepts any nonempty string. The candidate still contains the K-side restriction in `src/vip_fvs/source_adapter.py`. Changing that accepted identity domain crosses Root-G, Gate-0 policy/inventory, and source-authority contracts; exclude from S1 and request a separate contract decision. |
| `ROOT-K-DEF-10` | `SUPERSEDED` | The historical `current-write-root=NONE` verifier/admin concern was resolved on the later admin lineage with explicit root slots/current authority and exact path admission. It is not an S1 product residual. Each proposed future root still needs its own exact activation registration; that prerequisite does not reopen the superseded product issue. |
| `ROOT-K-DEF-11` | `STILL_LIVE_IN_S1` | At `018e00ed…`, `src/vip_fvs/coordinator.py` constructs hit `policy_decision_ref` and `inventory_digest` from the current resumed request binding. The strict-xfail `tests/vip_fvs/adversarial/test_k_multisource_falsify.py::test_resume_does_not_restamp_persisted_hit_provenance_with_a_reissued_policy` documents P1 rows being labelled with P2. Proposed S1-B. |
| `PROB-L-K-SHORT-VECTOR-APPEND` | `RESOLVED_ON_LATER_LINEAGE` | At `018e00ed…`, `experiments/persistent_local_index/storage.py` checks achieved vector-file size before SQLite authority advances and restores the prior committed boundary on short write. Mandatory regressions include `test_short_append_must_not_advance_commit_authority` and `test_generation_reopens_and_reconciles_after_refused_short_append` in `tests/test_storage.py`. Root-L L2-R2 and Root-O verification ledger record the candidate suite. No S1 write. |
| `PROB-L-K-MIRROR-FAILURE-ASYMMETRY` | `RESOLVED_ON_LATER_LINEAGE` | At `018e00ed…`, `indexer.py` reads back durable committed rows after mirror refresh failure and reports `INDEXED` with `MANIFEST_MIRROR_REFRESH_FAILED` only when the commit is proven. Tests in `experiments/persistent_local_index/tests/test_indexer.py` cover the post-commit case. Root-L L2-R3 records PASS. No S1 write. |
| `PROB-L-DEF10-VERIFIER-SUBTREE-GRANT` | `RESOLVED_ON_LATER_LINEAGE` | Root-N resolved the operational mismatch through additive exact-path current-root authority, not a wildcard subtree grant. Its handoff records `RESOLVED_BY_ROOT_N_ADMIN_PROJECTION`, unauthorized count zero, and no branch-is-main weakening; Root-O verification ledger records SOURCE-AUTH PASS for candidate `018e00ed…`. No S1 write. |
| `DELTA-L-1` | `RESOLVED_ON_LATER_LINEAGE` | The obsolete strict-xfail decorator was removed in the Root-L continuation. At `018e00ed…`, `test_refused_second_writer_leaves_the_generation_untouched` is mandatory; Root-L L2-R1 and Root-O xfail reconciliation record 11 xfails, no XPASS. No S1 write. |
| `DELTA-L-3` | `RESOLVED_ON_LATER_LINEAGE` | Same exact Root-N admin projection and Root-O verifier evidence as `PROB-L-DEF10-VERIFIER-SUBTREE-GRANT`. It is not an independent remaining Problem. No S1 write. |
| `DELTA-L-4` | `DEFERRED_OUTSIDE_S1` | Still live on `018e00ed…` and unchanged at `5eb56b2…`: `src/vip_fvs/real_source_service.py` publishes a refinement artifact before `save_review_bundle`; conflict can leave an inert orphan and escape as bare `ValueError`. This is Root-G/editorial publication behavior, not S1 persistence. Route to explicitly authorized S2 work or a separate Root-G goal. |
| `PROB-L-G-REVIEWBUNDLE-RESIDUAL` | `DEFERRED_OUTSIDE_S1` | The Gate-2 study proved the conflict fails closed and the orphan is inert, but it did not fix the Root-G service-side orphan/typed-refusal remainder in `DELTA-L-4`. Treat this as the umbrella for that one nonblocking residual, not a second S1 root. |

### Other template topics

| Topic | Classification | Evidence / disposition |
|---|---|---|
| Negative-control weakness / Root-K DEF-8 | `RESOLVED_ON_LATER_LINEAGE` | Root-N candidate `458960a855800ff915a7ab26f7f511f6dcfbf557` is an ancestor of `018e00ed…`; it adds the prepared-real-source bridge with recorded 30 RED / 30 GREEN and preserves the K public-interface digest. Do not reopen this bridge in S1. |
| Strict-xfail persistent-index defects | `STILL_LIVE_IN_S1` plus resolved pins | The producing-policy restamp and CWD-relative manifest cases remain strict xfails at `018e00ed…`; they map to S1-B and S1-A respectively. The Root-L DEF-4 pin is already removed and mandatory. Do not sweep unrelated xfails into S1. |
| Sibling-guard TOCTOU | `RESOLVED_ON_LATER_LINEAGE` | Root-L continuation applies an exclusive lock on the `generations` directory inode; Root-L handoff records 56 fresh-process races with no double publication. |
| Late refusal / generation recovery | `RESOLVED_ON_LATER_LINEAGE` | Root-L continuation runs a read-only SQLite identity preflight before mkdir/manifest mutation; handoff records preserved DB identity/count/vector bytes and a passing refusal test. |
| Non-hermetic generated-media integration behavior | `DEFERRED_OUTSIDE_S1` | `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py` consumes `/tmp/vip-fvs-v3-plan-refinement.json` produced only by `tests/vip_fvs/unit/test_real_plan.py`; suite ordering masks isolated-test failure. Route to S2/editorial test hermeticity work, not persistent-index S1. |

### Exact strict-xfail reconciliation on the frozen candidate

The Root-O evidence ledger bound to `018e00ed…` records 11 pre-existing strict xfails, no XPASS, and no newly added xfail/skip markers. They are not all S1 work:

| Test node / pinned issue | Classification | Proposed disposition |
|---|---|---|
| `test_claim7_relative_source_path_resolves_against_the_manifest_directory` | `STILL_LIVE_IN_S1` | S1-A. |
| `test_resume_does_not_restamp_persisted_hit_provenance_with_a_reissued_policy` | `STILL_LIVE_IN_S1` | S1-B / `ROOT-K-DEF-11`. |
| `test_legacy_location_row_without_revision_column_raises_stable_code` | `STILL_LIVE_IN_S1` | S1-B acceptance must define legacy-schema refusal/migration and avoid a raw SQLite error. |
| `test_unmigrated_legacy_query_fails_with_a_named_module_error` | `STILL_LIVE_IN_S1` | Same S1-B legacy-schema boundary; both old-schema tests stay in the exact test set. |
| `test_crash_after_commit_does_not_orphan_the_previous_digest` | `DEFERRED_OUTSIDE_S1` | Independent interrupted source-association recovery issue; do not expand S1-B beyond producing-provenance semantics. |
| `test_post_commit_thumbnail_interruption_is_repaired_on_resume` | `DEFERRED_OUTSIDE_S1` | Regenerable thumbnail-cache lifecycle; not required to preserve policy/inventory provenance. |
| `test_changed_source_that_fails_on_run_two_is_reported_not_aborted` | `DEFERRED_OUTSIDE_S1` | The strict pin documents a deliberate conservative withholding of previous-digest hits (DEF-12 design question), not a lost authorization or a permission to attribute them to the new binding. |
| `test_refused_different_space_run_leaves_no_generation_directory` | `DEFERRED_OUTSIDE_S1` | Current strict pin still observes lock scaffolding under a refused different-space generation. Keep separate from Root-L's resolved double-publication TOCTOU and late identity-refusal recovery; no S1 write. |
| `test_claim3_argv_level_malformed_input_also_emits_exactly_one_json` | `DEFERRED_OUTSIDE_S1` | CLI parse-error output-shape issue, independent of manifest-relative source binding. |
| `test_source_disappearing_mid_run_does_not_discard_sibling_accounting` | `DEFERRED_OUTSIDE_S1` | Independent multisource error-isolation behavior; do not fold into the producer-provenance Goal. |
| `test_empty_string_query_text_is_refused` | `DEFERRED_OUTSIDE_S1` | Low-level query validation issue, unrelated to the selected provenance outcome. |

The Root-O ledger is evidence of exact candidate coverage, not a substitute for future S1 RED/GREEN execution. The four included nodes form two coherent scopes: CLI manifest identity (one node) and persisted provenance/schema compatibility (three nodes). Other pinned defects remain visible and deferred rather than being treated as closed.

## Six refinement cycles

1. **Freshness:** fetched refs and resolved all named subjects. The immutable base is `01b5d315…`; the proposed product base is the frozen Root-O candidate `018e00ed…`; the evidence head `5eb56b2…` is not a product base. Epoch-2 and Goal-C refs still match their stated heads, so no stale-ref blocker was found.
2. **Coverage:** reclassified every named Problem and each template topic. Only the CWD-relative manifest binding and persisted producing-policy provenance remain as S1 product work. The former is Root-K DEF-3, which the template's manifest-relative topic captures even though it is absent from the minimum Problem list. All other entries are resolved, outside S1, or require a separate contract decision.
3. **Dependency:** challenged producer/consumer edges. S1-A changes CLI interpretation of a manifest path before source binding; S1-B carries the producing authorization/inventory provenance from indexing through search projection and `MultiSourceHit`. A and B have distinct paths and can deliver independent capability outcomes. Both depend on frozen candidate `018e00ed…` and must preserve its Root-O authorization behavior. Neither needs S2 or G0 interface changes.
4. **Authority / write ownership:** assigned exact, disjoint path sets to two proposed roots. Root-O Admin V4 is not write authority. Each root requires a separate owner activation for exact paths and branch identity plus current portfolio/admin registration; no globs are proposed. Root-O authority validators and Gate-0 schemas remain read-only.
5. **Throughput / resource / verification:** two roots avoid one shared writer over unrelated CLI path binding and persistent row provenance. No provider, model, cloud, protected/archive media, dependency installation, or production export is needed. Tiny generated synthetic media is required for the CLI regression; serialize any FFmpeg fixture generation. S1-B uses synthetic rows/fake embeddings; keep full local verification bounded and serialize any heavy local-media suite.
6. **Adversarial activation review:** attempted to falsify base, write paths, Problem selection, Root-O nonweakening, parallel classification, acceptance, and hidden S2/G0 dependencies. The base is the frozen candidate rather than its evidence head. DEF-9 and the review-bundle remainder are excluded. The only two proposed roots own disjoint paths; shared tests are not assigned to both. Root-O authorization tests are mandatory regressions. No unfrozen S2 or G0 interface is consumed. The split is retained.

## Conclusion

The historical S1 template remains a valid umbrella; no material contradiction requiring a rewrite was proven. The exact current scope naturally divides into two independent owner-authorized goals:

- **S1-A:** manifest-relative source binding, one product path and one test path.
- **S1-B:** immutable persisted producing-policy/inventory provenance, a shared persistence-to-hit projection path and its direct tests.

The proposed owner decision is a split approval decision. No branch/worktree for either execution root is created by this planning run, and no product/test/schema/config change or Problem closure is made here.
