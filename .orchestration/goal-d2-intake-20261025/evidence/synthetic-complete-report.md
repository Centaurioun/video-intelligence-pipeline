# Gate-0 D-2 Owner-Input Readiness

- Package: `d2p_fixture_package`
- Package digest: `8a84f12a05a74741fe3bc0148b577f9c8e99f22a6ae86cca7c8de0020d689037`
- Input attestation state: `SYNTHETIC_FIXTURE`
- Authenticity: `DECLARED_NOT_AUTHENTICATED`
- Owner approval claimed: `false`
- Execution authorized: `false`
- D-3 status: `NOT_AUTHORIZED`
- Complete: `false`
- Rows: VERIFIED 0 / PENDING 7 / BLOCKED 21 / NOT_OBSERVED 2

| ID | Domain | State | Check | Declared | Ruling | Title |
| --- | --- | --- | --- | --- | --- | --- |
| G0-D2-01 | B.1 | PENDING | VALID | COMPLETE | - | Authorized corpus designation (60-120 min, >=3 sessions, >=6 revisions, family coverage) |
| G0-D2-02 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-03 | Rights/ownership basis and attesting authority |
| G0-D2-03 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-04 | Source-use and retention policy binding per revision |
| G0-D2-04 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-16 | Sensitivity/consent state |
| G0-D2-05 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-09/R-10 | Purpose-scoped ALLOW separating discovery from processing |
| G0-D2-06 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-05 | Egress-manifest content plus no-egress policy |
| G0-D2-07 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-14 | Inclusion/exclusion decisions per revision |
| G0-D2-08 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-16 | Relation grouping (exact-byte / transformed / partial-copy / same-session) |
| G0-D2-09 | B.1 | BLOCKED | NOT_EVALUATED | ABSENT | R-14/D-3-AUTH-1 | Source-disjoint development/evaluation partition (development 10-15 min) |
| G0-D2-10 | B.2 | PENDING | VALID | COMPLETE | - | 24 positive editor queries, 6 per family |
| G0-D2-11 | B.2 | PENDING | VALID | COMPLETE | - | 8 plausible-absent editor queries |
| G0-D2-12 | B.2 | PENDING | VALID | COMPLETE | - | 8 development queries distinct from evaluation |
| G0-D2-13 | B.2 | BLOCKED | NOT_EVALUATED | ABSENT | R-11 | Frozen query/split/gold/rubric/reviewer/config/threshold digests |
| G0-D2-14 | B.3 | PENDING | VALID | COMPLETE | - | Two named reviewers |
| G0-D2-15 | B.3 | BLOCKED | NOT_EVALUATED | ABSENT | R-01 | Reviewer independence criteria and declaration |
| G0-D2-16 | B.3 | BLOCKED | NOT_EVALUATED | ABSENT | R-02 | Adjudicator appointment and procedure |
| G0-D2-17 | B.3 | PENDING | VALID | COMPLETE | - | Blinding values, token map and access scope |
| G0-D2-18 | B.3 | NOT_OBSERVED | NOT_APPLICABLE | ABSENT | D-3-AUTH-2 | Two-reviewer full-corpus catalog grades 0/1/2 with interval uncertainty |
| G0-D2-19 | B.3 | NOT_OBSERVED | NOT_APPLICABLE | ABSENT | R-18 | Post-ranking blinded top-ten-union audit |
| G0-D2-20 | B.4 | BLOCKED | NOT_EVALUATED | ABSENT | R-06 | Offline model identity/weights/processor/dimension plus public licence |
| G0-D2-21 | B.4 | BLOCKED | NOT_EVALUATED | ABSENT | R-06 | Runtime precision, preprocessing, pooling, space id and tie rule frozen |
| G0-D2-22 | B.4 | BLOCKED | NOT_EVALUATED | ABSENT | R-07/R-08 | Host and sandbox/child-boundary attestation |
| G0-D2-23 | B.4 | BLOCKED | NOT_EVALUATED | ABSENT | dependency-authorization | Dependency lock, no-install, BLAS and cache discipline |
| G0-D2-24 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | R-11 | Configuration freeze approval |
| G0-D2-25 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | R-10/D-3-AUTH-3 | Explicit execution authorization |
| G0-D2-26 | B.5 | PENDING | VALID | COMPLETE | - | gate_owner_id bound and equal across config and manifest |
| G0-D2-27 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | R-15 | Post-run Owner acceptance and signed promotion record |
| G0-D2-28 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | D-3-AUTH-2 | Real review_input.authorized_root and file digest |
| G0-D2-29 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | R-04/D-3-AUTH-3 | Retention/cleanup/tombstone execution authority |
| G0-D2-30 | B.5 | BLOCKED | NOT_EVALUATED | ABSENT | R-09 | Discovery authorization scope (DISCOVER/HASH/PROBE only) |

## Reading this report

- States are `VERIFIED` / `PENDING` / `BLOCKED` / `NOT_OBSERVED`; no row is `AUTHORIZED`, `GRANTED`, `FROZEN` or `PASS`.
- `NOT_OBSERVED` is an availability condition, never evidence and never a pass.
- `BLOCKED` outranks `PENDING`: a declaration cannot override a missing contract-owner ruling or an unrepresentable schema field.
- A `SYNTHETIC_FIXTURE` package can show a `PASS` deterministic check but can never produce `VERIFIED` real-Owner evidence.
- Gate-0 D-3 remains `NOT_AUTHORIZED`; this report grants no file, media, model, network or execution permission.
