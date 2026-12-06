# VIP-07 Stage C & WP-NT-3 Execution Ledger (Decisions 054–059)

| Decision / Task | Commit | Disposition | Key Evidence / Notes |
|---|---|---|---|
| `054` / `VIP07-STAGE-C-ACTUAL-EG2-PRODUCT-VERIFICATION-052` | `f2ecabf74d0bc24e45d77b6351a608ed4b6678e3` | `CLOSED_FAILED` | Real EG2 loaded (`1,376/1,376` weights, `5.79s`), failed in `fixture_prep` image processor preflight (`[1, 1]` vs `[2]`). Preserved in `docs/agent-runs/2026-12-06-stage-c-first-run-failure/`. |
| `054–055` / `VIP07-STAGE-C-IMAGE-PROCESSOR-CONTRACT-REMEDIATION-054` | `082ada54e20d48a8e8602af5ee01361105e935fa` | `CLOSED_ACCEPTED` | Replaced flat 2-image batch with tracked singleton `embed_images((img,))` calls; `18 passed in 6.65s`. |
| `056` / `VIP07-STAGE-C-ACTUAL-EG2-REQUALIFICATION-055` | `082ada54e20d48a8e8602af5ee01361105e935fa` | `CLOSED_FAILED` | Real EG2 loaded and completed 2 singleton images + 2 singleton video windows (`5.66s`, `2.50 GiB` MPS driver); failed in `LexicalSidecar` due to `/tmp` vs `/private/tmp` symlink. Preserved in `docs/agent-runs/2026-12-06-stage-c-second-run-failure/`. |
| `057` / `VIP07-STAGE-C-CAMPAIGN-PATH-CANONICALIZATION-057` | `be7bcc28be31b91a7dd0c37613da0ebfdcb1432b` | `CLOSED_ACCEPTED` | Canonicalized campaign parent while refusing existing roots/leaf symlinks; `34 passed in 7.55s` (incl. 15 `test_lexical_sidecar.py` tests). |
| `058–059` / `VIP07-STAGE-C-ACTUAL-EG2-REQUALIFICATION-058` | `be7bcc28be31b91a7dd0c37613da0ebfdcb1432b` (evidence `414fe3db41833912e6d9d7b19a5737486b8417e3`) | `QUALIFIED_STAGE_C_PRODUCT` | 5/5 stages (`22.98s`), 3/3 interface parity, 5 loads, 2 img, 2 vid, 12 text, `1.28 GiB` RSS, `2.50 GiB` MPS driver, `0.25 MiB` disk, MCP PID `99883` terminated. Raw retrieval payloads `NOT_RETAINED`. |
| `059` / `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-DESIGN-059` | `793dc31b82d6f485f159027eefbc5105ee96a5df` | `APPROVED_WITH_AMENDMENTS` | Architecture B approved with binding amendments `A60-01..A60-05`; Stage C closure accepted. |
| `060` / `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-IMPLEMENTATION-PLAN-060` | Active | `IN_PROGRESS` | Design amended for `A60-01..A60-05` and executable `NT3-P1..NT3-P5` implementation plan published. |
