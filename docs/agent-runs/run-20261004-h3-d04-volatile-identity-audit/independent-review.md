# Independent review: H3-D04 volatile identity audit

**Review lane:** `H3-D04-VOLATILE-IDENTITY-AUDIT-CODE-REVIEW`
**Candidate:** `568095a1ad3caad120abeacbdd8cf0492f1f9b35`
**Candidate tree:** `373a2f35acebb61b4fd8c202af80cd9e100a6b1f`
**Reviewer model:** GPT-6 Luna Medium
**Review scope:** read-only exact candidate review of artifacts, verifier, validator, schemas, and frozen D04/D05 contracts; no source edits.

## Strengths

- Frozen protocol identity is explicitly assembled from scientific comparison inputs and derives the run ID from the protocol digest.
- Synthetic validation refuses observed backend/runtime data, and the verifier refuses measured synthetic wall-time/resource observations.
- `failure_ledger_payload()` supplies a deterministic `SYNTHETIC_FIXED` default occurrence value.

## Finding

**DEFECT_CONFIRMED — D04 repair required.** `src/gate1/artifacts.py:451-455` describes runtime/resource observations as omitted from identity but defines `VOLATILE_FIELDS` as only `wall_time_ms`. `_without_volatile()` removes only those keys (`:472-478`), so `failure_ledger.occurred_at` remains identity material. Frozen protocol identity excludes time/PID/resource observations (`:317-335`), and `run_id` derives solely from that frozen digest (`:347-349`). The ledger schema only requires a nonempty timestamp (`schemas/gate1/failure_ledger.json:8-24`), and D04 verification does not constrain its value (`src/gate1/verify.py:476-490`).

Therefore, two otherwise identical valid synthetic closures can keep the same protocol digest and run ID while changing the ledger artifact digest. D05 can use a fixed timestamp for its generated fixture, but this does not repair D04’s normalization behavior for other accepted closure values.

## Resource observation boundary

The embedding schema allows `wall_time_ms`, `cpu_time_ms`, `peak_memory_bytes`, and `bytes_read` observations (`schemas/gate1/embedding_result.json:138-146`). Only `wall_time_ms` is removed by the identity normalizer. The current synthetic verifier rejects measured wall time and requires any resource-observation values to be `NOT_OBSERVED` (`src/gate1/verify.py:275-281`), so D05 must leave those fields unobserved. The audit’s direct probe confirms that a measured CPU value changes the identity map but is rejected as synthetic.

## Disposition and D05 requirement

- **Disposition:** `DEFECT_CONFIRMED`
- **D04 repair required:** `YES`
- **D05 requirement:** use deterministic generated IDs, attempt IDs, descriptors, policies, inputs, vectors, judgments, fault/status values, report values, and `occurred_at="SYNTHETIC_FIXED"`; keep backend/runtime/resource observations `NOT_OBSERVED` and envelope `wall_time_ms=null`.
- **Review limitation:** This independent review was static; it did not execute the two-run reconstruction. The parent audit performed and recorded the direct verifier/reconstruction probes in `reproducer.json`.
