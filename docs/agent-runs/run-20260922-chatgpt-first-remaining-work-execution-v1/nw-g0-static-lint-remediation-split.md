# NW-G0-PLAN Static Lint Failure Split

**Status:** STATIC PLAN LINT SLICE 1 FAILED; BOUNDED REMEDIATION SPLIT REQUIRED  
**Author branch:** `chatgpt/gate0-plan-revision-v1@a60f14ca9010c32913a9b7cf248c7131d55171d6`  
**Plan subject blob:** `0918e431d6084bb37fd955f7bc1c2219c5ebde77`

Verified lint findings:
- `SPL1-GR-01` row-19 canonical serialization uses `range`;
- `SPL1-GR-02` positive portable B1 paths lack an authorized exact B1 preimage source;
- `SPL1-GR-03` Task-15 load-bearing symbols/helpers are undeclared;
- `SPL1-IF-01` Task-7 scan-kind vocabulary omits emitted `PLIST_BLOB`;
- `SPL1-IF-02` final/read-only Tier-1 rows 2/4 require an N4a primitive record with no retained producer/home;
- `SPL1-IF-03` P20 field registry does not exhaustively type all Git OID-bearing fields.

Remediation is split to avoid timeout:
1. **Slice A:** fix only SPL1-GR-01, SPL1-GR-03, SPL1-IF-01.
2. **Slice B:** fix only SPL1-IF-03.
3. **Slice C diagnostic:** determine whether SPL1-GR-02 and SPL1-IF-02 can be closed inside Revision-7 without architecture/authority widening before editing them.
4. Re-run static lint after those bounded steps.
5. Only after static lint passes, run the separate authority/safety lint.

No plan freeze is authorized before the static lint sequence passes.
