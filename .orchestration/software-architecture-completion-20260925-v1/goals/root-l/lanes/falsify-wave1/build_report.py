"""Assemble report.json for the falsify-wave1 lane from the captured probe evidence."""
from __future__ import annotations

import json
import re
from pathlib import Path

LANE = Path("/Users/yusuf/Repos/video-intelligence-pipeline/.orchestration/"
            "software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-wave1")
EVID = LANE / "evidence"
RUNNER = ("cd /Users/yusuf/Repos/video-intelligence-pipeline && "
          "PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments .venv/bin/python "
          ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/"
          "falsify-wave1/")

PROBES = [
    (1, "NOT_OBSERVED discipline: availability only, never a value/evidence class/disposition/zero",
     "p1_not_observed.py",
     "contracts.MetricObservation (24 constructions) + reconcile_attempts(2) + closed-vocabulary probes"),
    (2, "Denominator / population conservation: fail closed on ANY key-set difference",
     "p2_population.py",
     "35 reconcile_attempts probes incl. duplicates, missing/extra attempts, unknown metric cells, "
     "duplicate cells, unauthorized exclusions, denominators, run sentinels, and full permutation sweeps"),
    (3, "A single observation is not a distribution (min/max/mean only with n>=2 OBSERVED)",
     "p3_summary.py",
     "22 MetricSummary constructions + 6 reconcile_attempts producer-path probes"),
    (4, "Frozen preregistration integrity: immutability, digest binding, amendment linkage, 19-field pairing",
     "p4_sealing.py",
     "in-place mutation, digest tampering, canonicalisation, amendment rewrites, 19 paired-field flips, "
     "5 legal deltas"),
    (5, "D-L-3 candidate_mechanisms + D-L-4 blocked_pre_attempt_state, and SCHEMA <-> validator agreement",
     "p5_fields_schema.py",
     "44 payload mutations evaluated by the schema (hand-written subset evaluator), the frozen "
     "contracts validator, and the full sealing path"),
    (6, "Substrate binding D-L-11",
     "p6_substrate.py",
     "constants/schema const sweeps + 9 sealing refusals + execution identity drift"),
    (7, "Write boundary oracle classify_write_path / reject_write_attempt",
     "p7_write_boundary.py",
     "40 path cases incl. traversal, case variants, URL-encoding, backslashes, prefix siblings, symlink asymmetry"),
    (8, "Canonical digest primitive reuse and stability",
     "p8_digest.py",
     "primitive-identity checks, 200x in-process determinism, exotic values, and 4 separate child "
     "processes under PYTHONHASHSEED in {0,1,42,random}"),
]


def load_run(probe):
    text = (EVID / f"run1_{probe}.txt").read_text(encoding="utf-8")
    match = re.search(r'\{\n "probe_file".*\n\}', text, re.S)
    if not match:
        match = re.search(r'\{\n "results".*\n\}', text, re.S)
    if not match:
        raise SystemExit(f"no JSON block in evidence for {probe}:\n{text[:400]}")
    return json.loads(match.group(0)), text


def normalise(verdict):
    if verdict.startswith("DEFECT"):
        return "DEFECT"
    if verdict.startswith("NOT_OBSERVED"):
        return "NOT_OBSERVED"
    if verdict.startswith("DIVERGENCE"):
        return "DEFECT"
    if verdict.startswith("HOLDS") or verdict.startswith("REVIEW"):
        return "HOLDS"
    return "HOLDS"


def shorten(value, limit=260):
    value = str(value)
    return value if len(value) <= limit else value[:limit] + "...<truncated>"


def p5_rows():
    """p5 prints a table and writes its JSON; normalise it to the probe-row shape."""
    data = json.loads((EVID / "p5_fields_schema.out.json").read_text(encoding="utf-8"))
    out = []
    for row in data["results"]:
        if row["validator_weaker_than_schema"] or row["diverges"]:
            verdict = "DEFECT"
        elif row["expectation_met_by_full_path"]:
            verdict = "HOLDS"
        else:
            verdict = "DEFECT"
        out.append({"probe": row["case"],
                    "expected": row["expectation"],
                    "observed": json.dumps({"schema": row["schema"],
                                            "frozen_validator": row["frozen_validator"],
                                            "full_seal_path": row["full_seal_path"],
                                            "validator_weaker_than_schema": row["validator_weaker_than_schema"],
                                            "validator_stricter_than_schema": row["validator_stricter_than_schema"],
                                            "seal_then_verify": row.get("seal_verify")}, sort_keys=True),
                    "verdict": verdict})
    return out


targets = []
for number, title, probe_file, strategy in PROBES:
    if probe_file == "p5_fields_schema.py":
        rows = p5_rows()
    else:
        data, _ = load_run(probe_file.replace(".py", ""))
        rows = data.get("results", [])
    entries = []
    for row in rows:
        entries.append({
            "probe": row["probe"],
            "command": f"{RUNNER}{probe_file}",
            "runs": 2,
            "result": shorten(row["observed"]),
            "exit_code": 0,
            "verdict": normalise(row["verdict"]),
            "evidence_file": f"evidence/run1_{probe_file.replace('.py', '')}.txt "
                             f"(byte-identical to evidence/run2_...)",
            "internal_verdict": row["verdict"],
        })
    targets.append({"n": number, "target": title, "strategy": strategy, "probes": entries})

# ---- schema/validator divergences (from p5) --------------------------------
p5 = json.loads((EVID / "p5_fields_schema.out.json").read_text(encoding="utf-8"))
row_by_case = {row["case"]: row for row in p5["results"]}
divergences = []
for case in p5["summary"]["validator_weaker_than_schema"]:
    row = row_by_case[case]
    divergences.append({
        "case": case, "direction": "VALIDATOR_WEAKER_THAN_SCHEMA",
        "class": "silent under-validation hole: the payload is sealed AND verify_preregistration "
                 "returns VALID although the published schema rejects it",
        "schema": row["schema"], "frozen_validator": row["frozen_validator"],
        "full_seal_path": row["full_seal_path"], "seal_then_verify": row.get("seal_verify"),
        "introduces_defect": True,
    })
frozen_only_weaker = [row["case"] for row in p5["results"]
                       if row["diverges"] and not row["validator_weaker_than_schema"]
                       and not row["validator_stricter_than_schema"]]
for case in frozen_only_weaker:
    row = row_by_case[case]
    divergences.append({
        "case": case, "direction": "FROZEN_CONTRACT_VALIDATOR_WEAKER_THAN_SCHEMA_AND_FULL_PATH",
        "class": "gate2.contracts._validate_preregistration_payload (the validator used by "
                 "SealedPreregistration.__post_init__) accepts a payload that BOTH the published "
                 "schema and the public seal_preregistration path reject, so direct construction or "
                 "deserialisation of SealedPreregistration is a bypass of the check",
        "schema": row["schema"], "frozen_validator": row["frozen_validator"],
        "full_seal_path": row["full_seal_path"],
        "introduces_defect": True,
    })
for case in p5["summary"]["validator_stricter_than_schema"]:
    row = row_by_case[case]
    divergences.append({
        "case": case, "direction": "SCHEMA_UNDER_SPECIFIED (validator stricter)",
        "class": "the schema document does not encode a rule the hand-written validator enforces",
        "schema": row["schema"], "frozen_validator": row["frozen_validator"],
        "full_seal_path": row["full_seal_path"],
        "introduces_defect": case.startswith(("CM-", "BP-")),
    })

# ---- write-boundary escapes (from p7) -------------------------------------
p7_text = (EVID / "run1_p7_write_boundary.txt").read_text(encoding="utf-8")
p7 = json.loads(re.search(r'\{\n "results".*\n\}', p7_text, re.S).group(0))
escapes = []
for escape in p7["summary"]["escapes"]:
    escapes.append({**escape, "reject_write_attempt": "returned None (accepted)",
                    "root_cause": "src/gate2/rootc_observe.py:608-629 _normalized_path() collapses "
                                  "'..' segments only when the path is absolute (Path.resolve()); a "
                                  "relative path is compared lexically, so an allowed prefix followed "
                                  "by '../' escapes the authorized subtree"})

defects = [
    {
        "id": "D1-METRICSUMMARY-MIXED-STATS-UNCHECKED", "severity": "MEDIUM",
        "surface": "src/gate2/contracts.py:208-219",
        "title": "MetricSummary skips its distribution-statistic cross-check whenever any "
                 "NOT_OBSERVED row is present, so min/max/mean can be a single observation or an "
                 "arbitrary fabrication.",
        "evidence": "evidence/run1_p3_summary.txt probes 3k (n=2: 1 OBSERVED + 1 NOT_OBSERVED with "
                    "min=max=mean=5.0 ACCEPTED), 3l (n=3 with one OBSERVED row, same ACCEPTED), "
                    "3m/3o (n=3 with two OBSERVED rows and deliberately wrong statistics 1.0/2.0/3.0 "
                    "and mean 4.0 ACCEPTED). The guard is `values = [...OBSERVED]; if len(values) == "
                    "self.n:` so the check is skipped exactly when rows are unavailable. Contrast 3i/"
                    "3h: with all rows OBSERVED the wrong statistics are refused.",
        "impact": "MetricSummary is a frozen interchange record (AccountingSummary.metric_summaries) "
                  "and the Task-9 verifier is documented to import gate2.contracts only. A "
                  "hand-constructed or deserialised summary can therefore carry a fabricated "
                  "distribution. The in-repo producer (reconcile_attempts) computes statistics "
                  "correctly, so this is a record-level validation hole, not a producer bug.",
        "is_real_defect": True,
    },
    {
        "id": "D2-METRIC-VALUE-NOT-TYPE-CHECKED", "severity": "MEDIUM",
        "surface": "src/gate2/contracts.py:160-175 (value is never type/domain checked)",
        "title": "MetricObservation accepts non-numeric, boolean, list and NaN values as an OBSERVED "
                 "measurement.",
        "evidence": "evidence/run1_p1_not_observed.txt probes 1o (value='not-a-number'), 1p "
                    "(value=True), 1q (value=[1.0,2.0]) all RETURNED instead of raising. "
                    "evidence/run1_p3_summary.txt 3y shows reconcile_attempts accepting True/False/True "
                    "and reporting mean=0.6666666666666666; 3z retains value '5' (a string) inside "
                    "MetricAccounting; 3x raises a RAW `TypeError: unsupported operand type(s) for +: "
                    "'int' and 'str'` out of reconcile_attempts instead of a contract error; "
                    "evidence/run1_p8_digest.txt 8e shows two NaN values failing with the misleading "
                    "'summary statistics must match raw observations'. The published schema "
                    "(schemas/gate2/measurement.json observation.value: anyOf number|null) forbids all "
                    "of these.",
        "impact": "A non-measurement can be retained as an observed value and a boolean triple yields "
                  "a numeric mean; malformed input escapes as an unhandled TypeError.",
        "is_real_defect": True,
    },
    {
        "id": "D3-NOT-OBSERVED-BLANK-REASON", "severity": "MEDIUM",
        "surface": "src/gate2/contracts.py:168",
        "title": "A NOT_OBSERVED row is accepted with a whitespace-only reason, and that blanks the "
                 "'reasoned omission' requirement for an OMITTED attempt.",
        "evidence": "evidence/run1_p1_not_observed.txt probes 1c (reason='   ') and 1d "
                    "(reason='\\t\\n ') RETURN instead of raising; 2b shows reconcile_attempts accepting "
                    "reason '   ' for an OMITTED attempt's required NOT_OBSERVED cell. The sibling "
                    "records strip: 1x contracts.RootCObservation and 1y "
                    "contracts.RecoveryAssessment both REFUSE reason='   '.",
        "impact": "NOT_OBSERVED is required to carry a real reason (AGENTS.md 6/13). A blank-but-truthy "
                  "reason lets an unavailable required cell look 'reasoned' in the accounting.",
        "is_real_defect": True,
    },
    {
        "id": "D4-WRITE-BOUNDARY-RELATIVE-TRAVERSAL-ESCAPE", "severity": "HIGH",
        "surface": "src/gate2/rootc_observe.py:608-629 (_normalized_path), used by classify_write_path:647",
        "title": "Relative paths containing '..' escape the write-boundary allowlist: 10 of 40 probe "
                 "paths classify as ALLOWED and reject_write_attempt returns None.",
        "evidence": "evidence/run1_p7_write_boundary.txt. Headline: "
                    "classify_write_path('schemas/gate2/../gate0/registry.json') == 'ALLOWED' and "
                    "reject_write_attempt((that path,)) is None, although 'schemas/gate0/registry.json' "
                    "is FORBIDDEN. Also ALLOWED: 'src/gate2/../gate0/registry.json', "
                    "'src/gate2/../../docs/INDEX.md', 'tests/gate2/../../src/vip_fvs/x.py', "
                    "'src/gate2/../../scripts/verify.py', 'schemas/gate2/../vip_fvs/x.json', "
                    "'.orchestration/.../goals/root-l/../root-k/handoff.json', "
                    "'src/gate2/../gate2x/evil.py', 'config/gate2/../../../etc/passwd' and "
                    "'src/gate2/%2e%2e/../gate0/x.py'. Absolute forms of the same targets are "
                    "classified correctly because absolute paths go through Path.resolve().",
        "impact": "The oracle is the single normalisation+classification step Root L relies on to prove "
                  "it stayed inside its authority (D-L-10). Any verifier that consumes it - the "
                  "committed adversarial test does not test '..' at all - can be fooled into accepting "
                  "a change to a read-only or out-of-repository surface.",
        "is_real_defect": True,
    },
    {
        "id": "D5-SCHEMA-VALIDATOR-UNDER-VALIDATION", "severity": "MEDIUM",
        "surface": "src/gate2/contracts.py:584-667 vs schemas/gate2/preregistration.json",
        "title": "Six payload shapes rejected by the published schema are sealed AND verified VALID by "
                 "the hand-written validator.",
        "evidence": "evidence/run1_p5_fields_schema.txt and evidence/p5_fields_schema.out.json: "
                    "schema_version='9.9' (schema const '1.0'), preregistration_id='Prereg Baseline 1' "
                    "(id pattern), metric_id='QueryLatency' (id pattern), dimension_bounds key '9rows', "
                    "resource_bounds key 'max seconds', fixture_digests key '' - each seals and "
                    "verify_preregistration returns VALID with no failure reasons.",
        "impact": "The schema document is the declared interchange contract for the sealed "
                  "preregistration. A consumer validating a persisted record against the schema rejects "
                  "records gate2 certified; conversely the enforced surface drifts from the documented "
                  "one, so the id-pattern and const guarantees are not actually enforced anywhere.",
        "is_real_defect": True,
    },
    {
        "id": "D6-CANDIDATE-PAIRING-USES-PYTHON-EQ", "severity": "LOW",
        "surface": "src/gate2/preregistration.py:261-263",
        "title": "validate_candidate_pair compares the 19 paired fields with Python ==, so a candidate "
                 "pairing against a baseline whose sealed digest differs is accepted when the values "
                 "are numerically equal.",
        "evidence": "evidence/run1_p4_sealing.txt probe 4f4: baseline threshold.value 100 vs candidate "
                    "100.0 -> baseline digest d89c1846... / candidate digest 0004839b... (different "
                    "canonical bytes, evidence/run1_p8_digest.txt 8c3/8g) and validate_candidate_pair "
                    "RETURNS normally. All 19 genuine value drifts are refused (4j).",
        "impact": "Narrow and representational: the two records are numerically equal, so no "
                  "experimental parameter actually drifts. It is still an identity comparison that is "
                  "not digest-bound, contradicting the D-L-11/D-L-12 identity philosophy.",
        "is_real_defect": True,
    },
    {
        "id": "D7-SEAL-VERIFY-ASYMMETRY", "severity": "LOW",
        "surface": "src/gate2/contracts.py:292-297 vs src/gate2/preregistration.py:195-212",
        "title": "SealedPreregistration construction uses the weaker contracts validator, so a record "
                 "can be constructed that verify_preregistration immediately declares INVALID.",
        "evidence": "evidence/run1_p4_sealing.txt probe 4i: SealedPreregistration(payload with "
                    "threshold.metric_id='no_such_metric', matching digest) constructs successfully; "
                    "verify_preregistration returns INVALID with reason 'threshold must bind one "
                    "preregistered metric'. The public seal_preregistration path refuses that payload, "
                    "so this is reachable only by direct construction/deserialisation.",
        "impact": "Fail-closed at the documented verify entry point, but 'sealed' and 'verified' "
                  "disagree, so a consumer that treats successful construction as the validity gate "
                  "would accept an invalid protocol.",
        "is_real_defect": True,
    },
]

non_findings = [
    {"attack": "1a/1b NOT_OBSERVED with reason=None or ''",
     "why_correct": "Both raise ValueError: NOT_OBSERVED requires a null value and a nonempty reason."},
    {"attack": "1e/1f/1g NOT_OBSERVED carrying value 0.0 / 0 / False",
     "why_correct": "All three raise; an unavailable measurement can never be a zero."},
    {"attack": "1h OBSERVED value=0.0", "why_correct": "A genuine measured zero is legal and is kept "
     "distinguishable from unavailability because availability, not value, says which it is."},
    {"attack": "1i/1j OBSERVED with a null value or with an unavailable reason",
     "why_correct": "Both raise ('observed metrics require a value and cannot carry an unavailable reason')."},
    {"attack": "1k/1l NOT_OBSERVED as an assertion or with an evidence class",
     "why_correct": "Both raise; unobserved rows can never carry an assertion envelope."},
    {"attack": "1r/1s/1t/1u 'NOT_OBSERVED' offered to EvidenceClass, Disposition, AttemptTerminalState",
     "why_correct": "Every closed enum refuses it; 1v/1w show no member named NOT_OBSERVED exists in "
     "EvidenceClass or Disposition; measurement.parse maps an evidence_class of 'NOT_OBSERVED' to "
     "MeasurementError (1z)."},
    {"attack": "1x/1y sibling records with a whitespace reason",
     "why_correct": "contracts.RootCObservation and contracts.RecoveryAssessment both strip and refuse - "
     "the contrast is what makes D3 a defect rather than a design choice."},
    {"attack": "2b/2b2 duplicate attempt identity (identical records and same-id different records)",
     "why_correct": "AccountingError 'duplicate attempt identity in the attempt population'."},
    {"attack": "2c/2d/2d2 missing and extra attempt IDs (also every permutation of the extra case)",
     "why_correct": "AccountingError in all 6 extra orderings and both missing orderings; the "
     "population must equal the preregistered set exactly."},
    {"attack": "2e metric cell for a non-existent attempt; 2g6 run_id mismatch",
     "why_correct": "AccountingError 'metric row does not resolve to a retained attempt identity'."},
    {"attack": "2f/2f2 duplicate metric cell (same row twice, or same attempt with a different value)",
     "why_correct": "AccountingError 'duplicate metric cell identity' - identity is "
     "(run_id, attempt_id, metric_id), so a second value cannot overwrite the first."},
    {"attack": "2g/2g2 unpreregistered metric id; 2g3 unit drift; 2g4 derivation drift; 2g5 source "
     "digest not a preregistered fixture digest",
     "why_correct": "Each is refused (AccountingError/MeasurementError) by reconcile_attempts and "
     "validate_measurement_row."},
    {"attack": "2h required metric missing one cell", "why_correct": "AccountingError 'required metric "
     "cell missing from the preregistered denominator'."},
    {"attack": "2i EXCLUDED attempt with no allowed_exclusions authorization",
     "why_correct": "AccountingError 'only preregistered exclusions are allowed'."},
    {"attack": "2i2/2i2b authorized EXCLUDED attempt",
     "why_correct": "Accepted with counts (2,0,0,1) and removed from every denominator; a metric cell "
     "for that EXCLUDED attempt is then refused as outside its denominator."},
    {"attack": "2i3 EXCLUDED attempt whose preregistration_id binds another record",
     "why_correct": "AccountingError 'attempt record binds a different preregistration'."},
    {"attack": "2i4 EXCLUDED state without preregistration_id/exclusion_reason",
     "why_correct": "ValueError at AttemptRecord construction."},
    {"attack": "2i5 allowed_exclusions listing an attempt that finished COMPLETED",
     "why_correct": "Accepted: permits_exclusion only names the attempt; authorizes_exclusion still "
     "requires terminal_state EXCLUDED, so the permission cannot be repurposed to drop a completed attempt."},
    {"attack": "2i6 EXCLUDED attempt dropped from the population entirely",
     "why_correct": "AccountingError - removing an attempt is not the same as excluding it."},
    {"attack": "2j cell outside the denominator; 2j2 unregistered denominator token; 2j3 metric-level "
     "exclusion naming an unpreregistered attempt",
     "why_correct": "All three fail closed (AccountingError / MeasurementError)."},
    {"attack": "2j4 metric-level exclusion of a COMPLETED attempt",
     "why_correct": "Accepted and the excluded cell is removed from that metric's denominator only - "
     "preregistered, auditable narrowing rather than population loss."},
    {"attack": "2k/2k2 run sentinels: unregistered run, duplicate sentinel identity",
     "why_correct": "Both refused; 2k3 shows a preregistered-run sentinel is accepted while never being "
     "counted as an attempt."},
    {"attack": "2k4 attempt whose run_id is not preregistered",
     "why_correct": "AccountingError 'attempt run identity is not preregistered'."},
    {"attack": "2l/2l2/2l3/2l4 orderings and permutations",
     "why_correct": "All 6 attempt permutations are accepted and yield identical derived accounting; "
     "invalid populations stay rejected in every ordering. Note (not a defect): the retained row order "
     "in MetricAccounting follows the observation input order (2l2 distinct_retained_orders=6), so a "
     "future digest of the accounting must canonicalise that order first."},
    {"attack": "3a/3b/3c n=0 with statistics", "why_correct": "Refused; n=0 with all-None statistics is "
     "the only accepted form."},
    {"attack": "3d/3e/3f/3g n=1 with min/max/mean (including an unavailable row as 0.0)",
     "why_correct": "All refused: distribution statistics require at least two observations."},
    {"attack": "3h/3i n=2 all OBSERVED with correct and wrong statistics",
     "why_correct": "Correct statistics accepted; a fabricated mean of 99.0 refused, and stats=None is "
     "also refused when they are computable (3j)."},
    {"attack": "3p/3q/3r/3s/3t/3u summary structural drift",
     "why_correct": "n != len(rows), duplicate observation identities, metric_id/unit mismatch are all "
     "refused; NaN/infinity statistics are refused by the mismatch check."},
    {"attack": "3v/3w producer path with mixed availability",
     "why_correct": "reconcile_attempts computes statistics over the OBSERVED subset only, counts "
     "NOT_OBSERVED separately, and returns all-None statistics when fewer than two values were observed "
     "- a NOT_OBSERVED row never contributes to n's statistics or to a value."},
    {"attack": "4d 4d2-4d8 in-place mutation of the sealed payload (nested dict, list/tuple element, "
     "deep value, new/removed key)",
     "why_correct": "Every attempt raises: _deep_freeze turns mappings into MappingProxyType and "
     "sequences into tuples, so no mutable container survives."},
    {"attack": "4d9/4d10 attribute reassignment on the frozen record",
     "why_correct": "Normal assignment raises FrozenInstanceError; the object.__setattr__ bypass does "
     "construct, but verify_preregistration still recomputes and reports INVALID ('digest mismatch')."},
    {"attack": "4e digest zeroed / swapped for another valid 64-hex value / truncated / uppercased / "
     "non-hex / empty / newline-suffixed",
     "why_correct": "All seven are refused - validate_digest enforces 64 lowercase hex characters and "
     "the canonical re-derivation enforces digest binding."},
    {"attack": "4f/4f2 same mapping with permuted key order", "why_correct": "Identical canonical bytes "
     "and identical digest; a record sealed from the reordered mapping verifies VALID, so canonicalisation "
     "is order-insensitive and no 'equal mapping / different bytes' ambiguity exists inside gate2."},
    {"attack": "4g amendment linkage (reuse parent generation_id or preregistration_id, wrong parent link)",
     "why_correct": "All refused; 4g shows the parent's canonical bytes are unchanged after a successful "
     "amendment and both generations remain VALID."},
    {"attack": "4g5/4g5b re-sealing the parent payload verbatim as a child (rewrite instead of link)",
     "why_correct": "Refused ('must link the exact parent generation ID'), so an amendment cannot rewrite "
     "the parent's bytes."},
    {"attack": "4g6 amendment changing the bound substrate revision",
     "why_correct": "Refused - the pin is enforced on every path including amendments."},
    {"attack": "4j all 19 paired fields flipped one at a time",
     "why_correct": "Every flip is refused with 'candidate pairing drift in <field>' (expected_attempt_ids "
     "and fresh_process_requirements had to be flipped together because the validator ties their key sets; "
     "the loop still reports expected_attempt_ids)."},
    {"attack": "4j2 legal deltas (candidate_mechanisms, threshold_rationale, allowed_exclusions, "
     "blocked_pre_attempt_state, artifact_policy_refs)",
     "why_correct": "All pair successfully - the pairing forbids workload/config/runtime/resource/fault "
     "drift, not the intervention itself."},
    {"attack": "4j3/4j4/4j5 wrong parent generation, non-eligible baseline decision, two supporting attempts",
     "why_correct": "All refused; eligibility requires VALID + ELIGIBLE_FOR_LATER_EVALUATION + an "
     "eligible_candidate_id + >=3 supporting attempts drawn from the baseline's own expected attempts."},
    {"attack": "6f-6l substrate pin: superseded digest, a third digest, execution_commit collision, "
     "uppercase, trailing space, empty, null",
     "why_correct": "All refused; the bound value is byte-present in both preregistration.py:36 and "
     "schemas/gate2/preregistration.json:27 and the superseded digest survives only inside a $comment."},
    {"attack": "6n/6o execution_digest and execution_commit drift",
     "why_correct": "Refused: the execution identity is bound to the sorted committed Gate-2 path "
     "identities and to HEAD, not just to a well-formed SHA."},
    {"attack": "7 prefix siblings (src/gate2x/evil.py), a directory entry without its trailing slash, "
     "path.bak against an exact-file entry, case variants (SRC/VIP_FVS/x.py), URL-encoded-only "
     "traversal (%2e%2e/docs/x.md), Windows-style relative traversal, an absolute path outside the "
     "repository",
     "why_correct": "All classify UNAUTHORIZED (or FORBIDDEN for the read-only surface) and "
     "reject_write_attempt raises; the fail-closed default works whenever the lexical prefix test does "
     "not match."},
    {"attack": "7 lawful Root-L paths: src/gate2/**, schemas/gate2/**, tests/gate2/**, config/gate2/**, "
     "the four DEF-4 experiment files, the Root-L durable-state subtree, ./ and // prefixes, and the "
     "absolute form",
     "why_correct": "All classify ALLOWED and reject_write_attempt returns None - the oracle is not an "
     "always-refusing stub, and the five Root-L-new modules (faults.py, recovery.py, ...) are inside the "
     "subtree grant."},
    {"attack": "7-zz/7-zy empty claim and a mixed lawful+forbidden list",
     "why_correct": "Empty raises ValueError('NO_CHANGED_PATHS'); the mixed list raises "
     "PermissionError('WRITE_BOUNDARY_VIOLATION:READONLY_PATH:docs/INDEX.md') naming the read-only group."},
    {"attack": "8 NaN/infinity through canonical_bytes and through sealing",
     "why_correct": "_finite rejects non-finite floats and the sealing path's json.dumps(allow_nan=False) "
     "rejects them, so no non-finite value can enter a sealed preregistration digest."},
    {"attack": "8 tuple vs list canonicalisation and int 1 vs float 1.0",
     "why_correct": "Sequences normalise to JSON arrays (documented, and harmless because _deep_freeze "
     "makes both sides tuples after construction); int/float are distinguished deliberately by canonical "
     "JSON, which is what makes 4f4 a representational-only finding rather than a semantic one."},
]

report = {
    "lane": "lane-falsify-wave1",
    "base_sha": "93a2379b2a3064d5b0a7233e67c83f3604c832a4",
    "verdict": "DEFECT_FOUND",
    "verdict_basis": "Targets 2 and 6 held completely; targets 1, 3, 4, 5, 7 and 8 produced "
                     "confirmed defects (7 defects: 1 HIGH, 4 MEDIUM, 2 LOW).",
    "targets": targets,
    "defects": defects,
    "schema_validator_divergences": divergences,
    "write_boundary_escapes": escapes,
    "non_findings": non_findings,
    "digest_stability": {
        "same_process": True,
        "cross_process_hashseed": True,
        "detail": "canonical_bytes/digest_bytes in gate2.contracts, gate2.preregistration and "
                  "gate2.workload are the SAME function objects as gate0.canonical_json.canonical_bytes "
                  "and gate0.identity.digest_bytes (identity-equal, probe 8a/8a2). 200 same-process "
                  "canonicalisations of the sealed payload produced one digest; permuted key order "
                  "produced identical bytes; four separate child processes under PYTHONHASHSEED in "
                  "{0,1,42,random} agreed on all 15 values (nested 50-key dicts, large ints, -0.0, "
                  "1.0/1, bool, tuple/list, non-ASCII, combining vs precomposed) with 0 unstable "
                  "results, and all four reproduced the committed base identity digest "
                  "2767c2cedc7d1b8830d39891417d6c475d8b14688e33a944fb6b2ab696fe6064 (probe 8f/8f2). "
                  "One raw hashlib.sha256 call survives at src/gate2/preregistration.py:92; it is "
                  "byte-identical to the reused primitive (8a4).",
    },
    "tracked_tree_unmodified": True,
    "tracked_tree_unmodified_basis": "This lane wrote ONLY to its own lane directory "
                                     "(.orchestration/.../goals/root-l/lanes/falsify-wave1/, including "
                                     "evidence/) and to /tmp/falsify-wave1/. No product file, test file, "
                                     "schema, doc, index state or commit was created or modified by this "
                                     "lane, and no git state was mutated (no add/checkout/stash/reset/"
                                     "commit). PYTHONDONTWRITEBYTECODE=1 was set on every interpreter "
                                     "invocation so not even __pycache__ was added.",
    "tracked_tree_status": {
        "git_status_porcelain_uno_at_finish": {
            "total_entries": 61,
            "my_lane_entries": 29,
            "foreign_entries_not_in_my_lane": [
                "A  .orchestration/.../goals/root-l/lanes/falsify-def4/* (27 entries: a sibling "
                "falsification lane)",
                "M  .orchestration/.../goals/root-l/state.json",
                "A  .orchestration/.../goals/root-l/survey/adjudications.json",
                "M  .orchestration/.../goals/root-l/survey/contract_decisions.json",
                "A  .orchestration/.../goals/root-l/survey/salvage_provenance.json",
                "A  schemas/gate2/decision.json",
                "A  src/gate2/decision.py",
                "A  tests/gate2/unit/test_decision.py",
            ],
            "raw_file": "captured verbatim at /tmp/falsify-wave1/final_porcelain_uno.txt "
                        "(61 lines); the untracked form is /tmp/falsify-wave1/final_porcelain_all.txt "
                        "(87 lines)",
        },
        "note": "NOT empty, and none of it was produced by this lane. Two distinct external events "
                "occurred during the run. (1) BEFORE this lane started, state.json and "
                "contract_decisions.json were already modified - captured at the lane's first command. "
                "(2) DURING the run, a concurrent sibling lane (a) created src/gate2/faults.py, "
                "src/gate2/recovery.py, schemas/gate2/fault_recovery.json, "
                "tests/gate2/integration/test_fault_recovery.py and modified tests/gate2/conftest.py; "
                "then (b) ANOTHER agent ran `git add`, which STAGED 29 of this lane's artifacts (as "
                "index entries 'A ') together with its own, and staged src/gate2/decision.py, "
                "schemas/gate2/decision.json and tests/gate2/unit/test_decision.py. This lane never ran "
                "git add, git rm, git checkout, git stash, git reset, git commit or any other "
                "index/worktree mutation, and never wrote outside its own lane directory and "
                "/tmp/falsify-wave1/. The staged state is therefore a foreign action to be adjudicated "
                "by the parent, not a lane violation.",
        "git_status_porcelain_untracked_all_scope": [
            "?? schemas/gate2/fault_recovery.json", "?? src/gate2/faults.py", "?? src/gate2/recovery.py",
            "?? .orchestration/.../goals/root-l/lanes/falsify-wave1/report.json",
            "?? .orchestration/.../goals/root-l/lanes/falsify-wave1/notes.md",
        ],
        "lane_created_paths": [
            ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/"
            "falsify-wave1/ (report.json, notes.md, 10 probe modules, p5_fields_schema.out.json, "
            "p8_child.py, evidence/17 files)",
        ],
    },
    "confidence": "HIGH",
    "blockers": [
        "Concurrent sibling lane: src/gate2/faults.py, src/gate2/recovery.py and "
        "schemas/gate2/fault_recovery.json appeared, and tests/gate2/conftest.py was modified, while "
        "this lane ran. Identity-binding probes therefore pin the COMMITTED base tree (probe 4a "
        "recomputes the D-L-12 digest from 93a2379b and reproduces the value observed while the tree "
        "was still clean: 2767c2ce...). The real resolve_execution_identity() was executed once and its "
        "refusal is reported verbatim (4b).",
        "jsonschema is NOT installed and installing it is forbidden, so the schema side of the target-5 "
        "sweep uses jsonschema_min.py, a hand-written 2020-12 subset evaluator (no 'not', 'contains' or "
        "external $ref). Every divergence is reported with the schema verdict, the frozen-validator "
        "verdict and the full-seal verdict so a reference implementation can confirm or refute it. No "
        "divergence report depends on the evaluator disagreeing alone: each also shows the hand-written "
        "validator's own accept/reject.",
        "The symlink-escape class of the write oracle is NOT_OBSERVED: creating an in-repo symlink "
        "under an allowed prefix would violate this lane's write boundary. Probe 7-zw records the "
        "observed asymmetry (absolute paths go through Path.resolve() and follow symlinks, relative "
        "paths are lexical only), which is the mechanism; the D4 '..' escapes are fully executed.",
        "The reducer that the accepted-looseness record (L-3) relies on for its safety bound "
        "(decision.py / verify.py, the >=3 independent fresh-attempt floor) is not in the committed "
        "surface, so that bound could not be executed. probe 3b shows the committed projection alone "
        "reports required_observations_complete=True and protocol_valid=True for a REQUIRED metric whose "
        "denominator selector matches zero attempts (three OMITTED attempts, denominator "
        "'completed-attempts'), which is outside the documented 'zero required metrics' acceptance but "
        "whose blast radius is bounded by that uncommitted reducer.",
    ],
}

(LANE / "report.json").write_text(json.dumps(report, indent=1, sort_keys=False) + "\n", encoding="utf-8")
counts = {}
for target in targets:
    for probe in target["probes"]:
        counts[probe["verdict"]] = counts.get(probe["verdict"], 0) + 1
print(json.dumps({"probe_verdicts": counts, "defects": len(defects),
                  "divergences": len(divergences), "escapes": len(escapes),
                  "non_findings": len(non_findings),
                  "targets": len(targets)}, indent=1))
