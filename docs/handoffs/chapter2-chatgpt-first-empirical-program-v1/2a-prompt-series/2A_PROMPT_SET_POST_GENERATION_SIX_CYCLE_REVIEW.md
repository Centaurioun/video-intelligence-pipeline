# Chapter 2A Prompt Set — Post-Generation Six-Cycle Review

**Prompt-set immutable commit:** `7ccc696daeee0b4bab31da3246b147b6f0fea593`  
**Prompt count:** 30  
**Roots:** P/Q/R/S/T, six prompts each  
**Purpose:** verify that the generated prompt files implement the approved decomposition and remain bounded enough for sequential ChatGPT execution.

## Cycle 1 — Authority / anchor

**Builder:** generated all 30 prompts with the same frozen 2A anchor, approved design/plan/decomposition blobs, root-specific branch, and root-specific write family.

**Critic/Falsifier:** checked for accidental main mutation authority, sibling writes, product-code writes, provider/model/protected-media/scored execution authority.

**Refinement:** no authority widening was required. Every prompt remains planning/protocol-only and says not to rebase onto newer main.

## Cycle 2 — Granularity / timeout containment

**Builder:** measured the actual generated files.

Observed approximate prompt sizes at the frozen prompt-set commit:

- P: 8.2–8.4 KB;
- Q: 5.8–6.0 KB;
- R: 5.1–5.3 KB;
- S: 5.3–5.4 KB;
- T: 5.3–5.7 KB.

**Critic/Falsifier:** tested whether P should be split further because it is larger.

**Refinement:** retained six prompts/root. P is larger because the Gate-0 diagnostic protocol carries baseline/query/label/estimand context, but each P slice still owns one coherent milestone and remains far smaller than the rejected one-root mega-prompt. Splitting P alone would create asymmetric operator churn without a clear dependency benefit.

## Cycle 3 — Sequential recovery / state

**Builder:** each prompt writes a unique stage receipt and later prompts verify the previous receipt.

**Critic/Falsifier:** tested interruption/retry behavior and unknown future SHA problems.

**Refinement:** no future stage SHA is hard-coded. Branch ancestry + prior durable receipt govern continuation. Re-sending the same stage prompt must verify and resume, or return `STAGE_ALREADY_COMPLETE`, rather than duplicate work.

## Cycle 4 — Scientific coverage / root specificity

**Builder:** prompt sequences were compared against orchestration Tasks 2–6.

**Critic/Falsifier:** checked for generic copy/paste that would omit Gate-specific scientific risk.

**Refinement:** retained root-specific substantive slices:

- P separates population/baseline/query/labels from estimands/missingness and machine-readable preregistration;
- Q separates treatment/capability/population from quality/failure/cost/latency and the treatment matrix;
- R separates workload/resource measurement from restart/recovery/idempotency and mechanism eligibility;
- S separates editorial/reviewer protocol from source-native temporal QC and human visual/audio observation;
- T separates identity/lineage from freeze/missingness/exclusion rules and statistical defaults.

Each root has an independent adversarial Stage 05 and a terminal reconciliation Stage 06.

## Cycle 5 — Superpowers / hard-stop behavior

**Builder:** every prompt begins with literal `@superpowers` and includes trigger-based skill routing.

**Critic/Falsifier:** checked all prompt batches for:
- `@superpowers`;
- assigned branch;
- stage receipt;
- `verification-before-completion`;
- hard STOP / no-convergence boundary;
- no-main/no-provider terminal fields;
- placeholder markers.

Two automated STOP checks initially flagged P and Q terminal wording. Manual inspection showed the prompts already contained explicit:
- `STOP. Do not execute Stage ...`, or
- `DO_NOT_RUN_CONVERGENCE` plus `STOP. Do not perform 2A convergence.`

The issue was the audit regex, not prompt content. No content change was needed.

## Cycle 6 — Final composition

The surviving execution model is:

```
one ChatGPT instance per root
  P01 -> P02 -> P03 -> P04 -> P05 -> P06
  Q01 -> Q02 -> Q03 -> Q04 -> Q05 -> Q06
  R01 -> R02 -> R03 -> R04 -> R05 -> R06
  S01 -> S02 -> S03 -> S04 -> S05 -> S06
  T01 -> T02 -> T03 -> T04 -> T05 -> T06

all five roots may progress in parallel with each other
but stages inside one root are sequential
```

Every stage:
1. reads the immutable full prompt from GitHub;
2. verifies branch/receipt prerequisites;
3. performs one bounded milestone;
4. writes a stage receipt;
5. non-force pushes and reads back;
6. stops before the next stage.

## Final disposition

```
PROMPT_SET_STATUS=READY_FOR_OWNER_LAUNCH
PROMPT_SET_SHA=7ccc696daeee0b4bab31da3246b147b6f0fea593
PROMPT_COUNT=30
PROMPTS_PER_ROOT=6
ROOTS=P,Q,R,S,T
SUPERPOWERS_PRESENT=YES
STAGE_RECEIPTS=YES
HARD_STOP=YES
PLACEHOLDER_DEFECTS=NONE_OBSERVED
AUTHORITY_WIDENING=NONE
MAIN_MUTATION=NONE
```

This review does not authorize scored empirical execution or any Chapter-1 product mutation.
