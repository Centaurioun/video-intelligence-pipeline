# Lane D Cold Review — Gate-3 Preparation

## Verdict

**PASS_WITH_FINDINGS**

No blocking evidence upgrade, promotion leak or false FVS closure was found. D is suitable for later synthesis provided the non-blocking dependency/provenance and residual-authority clarifications below are preserved.

## Authority and frozen identity

Verified directly:

- planning ref: `c79452810718f114e3b21beed01756c602e41f27`;
- frozen D head: `42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8`;
- current main: `12e3b199591511f46c9e885008ad69237f462fb7`;
- current Gate-3 controller: `af60ab8d42c481dbbd2ecb141f3d130ab16accc1`;
- accepted functional code: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`;
- formal maturity: `M1_CONTRACTED`;
- `M3_SYNTHETIC_READY = EVIDENCE_SUPPORTED` only;
- promotion: `OWNER_RULING_PENDING`.

Execution-time controller identity equals current controller identity.

## D1 — Current Gate-3 authority

**VERIFIED.**

The controller preserves:

- `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`;
- functional-prototype development stopped at the owner functional finish line;
- F-1...F-5 and F-7 recorded but not repaired;
- protected/archive media and production not authorized;
- no maturity self-promotion;
- separate owner authorization required before any residual-repair epoch.

D does not inherit an obsolete chat-state conclusion.

## D2 — Canonical-main FVS evidence identity

**VERIFIED at repository-evidence level.**

Canonical main reconciliation and terminal run records support:

- local REAL semantic retrieval with retrieval evidence kept non-binding;
- source-native measured refinement: stream 0, interval `[35110,35120)`, timebase `1/600`;
- source digest `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`;
- human `ACCEPT` as `EDITORIAL_INFERENCE`;
- REAL plan lineage;
- local REAL non-production preview digest `7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce`, 305047 bytes;
- verifier `PASS`;
- TechnicalQC `PASS`;
- authoritative receipt revalidation `PASS`;
- v4 receipt digest `8437337226855fd442cf49ebb3454cbc4928b08eb7e3f8accc7622451947b34d`;
- source SHA before = after;
- `production_eligible=false`, `export_eligible=false`;
- production/export not executed.

R2 also read the integrated FVS code. `src/vip_fvs/refinement_adapter.py` keeps semantic retrieval as `MATCHED` and non-binding, re-hashes named bytes, then invokes Gate-3 source-native refinement. `real_plan.py` constructs a direct 1/1 source-PTS mapping under a sealed human ACCEPT lineage. The preview verifier/QC/receipt code fails closed on source/output identity and preserves non-production authority.

Preview media bytes themselves are not in the repository, so R2 does not independently re-hash them; the above is repository-attested execution evidence.

## D3 — Crosswalk classifications

**PASS.**

The `SATISFIES` rows are explicitly bounded to the named FVS assertion/run and are not treated as Gate-3 selected-candidate certification.

Appropriate bounded `SATISFIES` examples:

- semantic candidate remains non-binding until deterministic refinement;
- exact edit interval uses source-native PTS/timebase;
- source immutability for the observed run;
- human decision precedes plan;
- technical QC remains distinct from editorial QC;
- preview does not confer production/export authority;
- FR-01 named-byte-bound source authority for this one FVS refinement.

The broader selected-candidate/runtime rows are correctly `PARTIALLY_INFORMS`, `DOES_NOT_SATISFY`, or `NOT_APPLICABLE` where the FVS profile does not reproduce the exact Gate-3 suite identity/matrix.

No analogous mechanism is treated as proof that the historical Gate-3 path was repaired.

## D4 — Residual F-1...F-5 ruling

**UNCHANGED is independently confirmed, with one provenance clarification.**

R2 compared all `src/gate3/**` blobs between accepted functional SHA `1eddef9e...` and current main.

All Gate-3 source blobs are byte-identical except:

- `src/gate3/container.py`: `58e6f7cc6862b381bee93cce4a8f5efd1293712f` -> `dc8b8ef7a26d52e05bd6a86a95aadc26c5ef5966`.

The current change makes `pts_ticks` the presentation-order enumeration rather than decode-order PTS where composition offsets reorder frames. That is a real semantic dependency change and therefore byte identity of the four residual-bearing files alone is not a complete proof.

After inspecting the changed dependency and call sites, it does not close the residuals:

- **F-1:** harness exit still returns success from `all_checks_passed`; it records but does not gate on `verification_verdict`.
- **F-2:** the separately generated decodable prototype media remains outside the frozen mapping/QC semantic binding chain.
- **F-3:** the functional harness still constructs QC checks with literal `PASS` labels.
- **F-4:** the residual concerns the lease span/observed authoritative workload, not presentation-order timing parsing.
- **F-5:** `render_adapter.py` still uses an inclusive `<= frame <=` contradiction precheck while the actual resolution path is half-open `lo <= frame < hi`.

Thus F-1...F-5 remain unresolved. The later FVS path provides stronger analogous behavior for some assertions but does not retroactively repair them.

### R2-D-01 — NON-BLOCKING

D should record the `container.py` dependency delta explicitly in its residual proof if a correction generation occurs. The ruling does not change.

## D5 — Human visual evidence boundary

**PASS.**

- Human pre-plan `ACCEPT` is `EDITORIAL_INFERENCE`.
- It is not human editorial QC of the rendered preview.
- Repository authority does not contain/attest the referenced screenshot bytes.
- Any separately observed screenshot remains `VISUALLY_OBSERVED`, not `MEASURED`.
- `AUDIO_OBSERVED` remains absent.
- TechnicalQC PASS does not create visual/audio/editorial-QC evidence.

## D6 — Owner decision O-1

**PASS_WITH_FINDING.**

Current Gate-3 controller authority explicitly says no new repair epoch is authorized and F-1...F-5 repair requires separate owner authorization. D is therefore correct to keep an owner reopening decision.

### R2-D-03 — NON-BLOCKING

F synthesis should not translate O-1 into "five new architecture decisions."

After owner reopening:

- F-1 is an implementation fix to existing verifier-verdict semantics;
- F-3 is an implementation fix to existing technical-QC derivation semantics;
- F-4 is primarily runtime/measurement closure under existing FR-09;
- F-5 is an implementation fix to frozen half-open interval semantics;
- F-2 is already covered by FR-15 media/mapping authority and can be an ordinary candidate fix if kept inside that contract.

A proposed F-2 remedy that creates a new interface/schema/subsystem would still stop for architecture/design approval. This distinction reduces owner burden without widening authority.

## D7 — Promotion boundary

**PASS.**

D repeatedly states that FVS success does not itself promote Gate 3 or maturity. Formal promotion remains a separate owner/controller ruling over exact accepted evidence.

## Additional handoff finding

### R2-D-02 — NON-BLOCKING

The D plan required a run manifest recording `PLANNING_REF` and `BASE_MAIN`. The frozen D run tree has no dedicated `manifest.md`. Those identities are nevertheless present in `current-state.md` and `summary.md`, so provenance is reconstructable and the omission is not a safety blocker.

Minimal correction if D is reopened: add a small manifest with exact immutable identities; do not rewrite historical evidence.

## Blockers

NONE.

## Non-blocking findings

- `R2-D-01` dependency-delta documentation;
- `R2-D-02` missing dedicated run manifest;
- `R2-D-03` refine O-1 from generic "repair authorization" into reopening authority plus per-residual implementation/architecture class.

## Confirmed strengths

- current Gate-3 authority reconstructed correctly;
- bounded FVS assertions verified without promotion;
- source-native temporal discipline preserved;
- human ACCEPT versus editorial QC boundary preserved;
- visual/audio evidence not upgraded;
- production/export remains false/unauthorized;
- residual F-1...F-5 not falsely closed by analogous FVS mechanisms;
- F-6 remains historically corrected; F-7 remains provenance history;
- portable runtime remains honestly `NOT_OBSERVED`.

## Evidence limitations

No protected/archive-media execution, production/export, fresh R2 runtime suite, visual inspection or audio inspection occurred. Preview bytes are external and were not re-hashed by R2.

## Exact supporting refs/files

- `c79452810718f114e3b21beed01756c602e41f27:docs/superpowers/plans/2026-09-22-chatgpt-d-gate3-preparation-plan.md`
- `af60ab8d42c481dbbd2ecb141f3d130ab16accc1:docs/gates/gate3/COORDINATOR_STATE.md`
- `af60ab8d42c481dbbd2ecb141f3d130ab16accc1:docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`
- `42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8:docs/agent-runs/run-20260922-chatgpt-d-gate3-v1/*`
- `12e3b199591511f46c9e885008ad69237f462fb7:docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`
- `12e3b199591511f46c9e885008ad69237f462fb7:docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md`
- `12e3b199591511f46c9e885008ad69237f462fb7:docs/agent-runs/run-20260921-real-source-fvs-acceptance/editorial-acceptance-evidence.md`
- `12e3b199591511f46c9e885008ad69237f462fb7:src/vip_fvs/refinement_adapter.py`
- `12e3b199591511f46c9e885008ad69237f462fb7:src/vip_fvs/real_plan.py`
- `12e3b199591511f46c9e885008ad69237f462fb7:src/vip_fvs/real_preview_verifier.py`
- `12e3b199591511f46c9e885008ad69237f462fb7:src/vip_fvs/real_preview_qc.py`
- `12e3b199591511f46c9e885008ad69237f462fb7:src/vip_fvs/real_preview_receipt.py`
