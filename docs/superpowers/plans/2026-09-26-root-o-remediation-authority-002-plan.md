# Root-O Authority 002 Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for this admin/governance-only plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make accepted post-baseline source presence durable across current-root changes so Root-O/re-certification identities classify the six accepted J/L source paths as historical-authorized without weakening SOURCE-AUTH.

**Architecture:** Advance the existing source-presence normalization base record at the same repository path by appending exact accepted J/L source-presence entries. Preserve the old blob in Git history and document the transition with one additive amendment record. Update the manifest to point at the new base-record blob. Do not edit the verifier script and do not grant Root-O product write authority.

**Tech Stack:** Git, JSON, existing embedded SOURCE-AUTH resolver in `scripts/verify-workspace.sh`.

**Spec:** `docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`

## Global Constraints

- Admin starting SHA: current verified bootstrap head after Root-O authorization.
- Base authority path:
  `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`
- Manifest:
  `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`
- New additive amendment:
  `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-post-baseline-source-presence-amendment-20260926-v1.json`
- Do not edit `scripts/verify-workspace.sh`.
- Do not grant current product write authority to Root O.
- Preserve historical/current-write predicate separation.
- No main mutation, product/test changes, Gate promotion, provider/model activity, protected media, production export, destructive Git, or force push.

## Review Focus

- Root-J path must be attributed to Gate-1 lineage, not mislabeled Root-L.
- Root-L five paths must be attributed to Gate-2 lineage.
- Every observed path must be inside the cited historical write domain.
- Manifest base-record blob must match the advanced authority record.
- Root-O identity must reach `unauthorized-count=0` without any Root-O product write domain.

---

### Task 1: Freeze positive historical preimages

**Files:** Read-only.

- [ ] **Step 1: Verify previous base authority blob**

Record the exact current blob of the base normalization record before modification.

- [ ] **Step 2: Verify Root-J authority preimage**

Use the historical Gate-1 task packet/owner expansion preimage whose exact `exclusive_write_paths_or_domains` contains `src/gate1/**`.

Prove `src/gate1/schema_validator.py` is in accepted Root-J history and outside frozen-main baseline.

- [ ] **Step 3: Verify Root-L authority preimage**

Use the historical Gate-2 task packet/owner expansion preimage whose exact `exclusive_write_paths_or_domains` contains `src/gate2/**`.

Prove the exact five Gate-2 paths are in accepted Root-L history and outside frozen-main baseline.

### Task 2: Advance the historical source-presence base record

**Files:**
- Modify: `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`

- [ ] **Step 1: Append Root-J source**

Append one `historical_source_presence.post_baseline_authority_sources` entry with:
- source id identifying Root-J Gate-1 closure;
- exact observed path list containing only `src/gate1/schema_validator.py`;
- accepted/durable Root-J SHA evidence;
- exact recorded write-domain citation and pointer;
- `historical_presence_does_not_grant_current_write_authority=true`.

- [ ] **Step 2: Append Root-L source**

Append one entry containing exactly:
- `src/gate2/artifacts.py`
- `src/gate2/decision.py`
- `src/gate2/faults.py`
- `src/gate2/recovery.py`
- `src/gate2/verify.py`

Cite exact accepted/durable Root-L evidence and the exact `src/gate2/**` historical write-domain preimage.

- [ ] **Step 3: Preserve all prior authority semantics**

Do not alter frozen baseline, prior source entries, current-write rules, hard denials, or reservation semantics.

### Task 3: Record the additive normalization transition

**Files:**
- Create: `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-post-baseline-source-presence-amendment-20260926-v1.json`
- Modify: `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`

- [ ] **Step 1: Create amendment record**

Record:
- owner authorization source;
- `PROB-ROOT-O-002`;
- previous base-record blob;
- new base-record blob;
- exact six paths grouped 1 Root-J + 5 Root-L;
- no current-write grant;
- no verifier edit;
- no history rewrite.

- [ ] **Step 2: Update manifest base declaration**

Set `authority_normalization_20260925.record_blob_sha` to the new base-record blob.

Keep the base record path unchanged.

- [ ] **Step 3: Add manifest amendment metadata**

Append one fully populated normalization amendment declaration with unique increasing ordinal and exact blob/link metadata satisfying the existing verifier parser.

### Task 4: Prove SOURCE-AUTH under review-only identity

**Files:** No additional writes.

- [ ] **Step 1: Parse all changed JSON**

Expected: exit 0.

- [ ] **Step 2: Run SOURCE-AUTH contract tests**

Require all contract nodes green.

- [ ] **Step 3: Run workspace verifier from Root-O identity**

Required:
- `current-root-identity=RESOLVED:root-o-cold-software-closer` or the later re-certification root identity as applicable;
- all six new paths classify `AUTHORIZED_HISTORICAL`;
- `unauthorized-count=0`;
- no SOURCE-AUTH DENY.

Generic frozen-main-reproducible verifier failures may remain separately classified; source-auth failures may not.

- [ ] **Step 4: Differential control**

Confirm no Root-O product write domain was added and historical/current-write semantics remain separated.

### Task 5: Durability

- [ ] **Step 1: Commit admin-only changes**

Exactly:
- base normalization record;
- manifest;
- new amendment record.

- [ ] **Step 2: Push bootstrap branch non-force**

Fetch back and require local == remote.

- [ ] **Step 3: Terminal state**

Success:
`ROOT_O_AUTHORITY_002_REMEDIATION_COMPLETE`

Report new admin SHA and new base-record blob.
