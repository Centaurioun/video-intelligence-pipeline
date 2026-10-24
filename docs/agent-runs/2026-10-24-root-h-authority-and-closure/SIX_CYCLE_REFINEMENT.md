# SIX-CYCLE REFINEMENT — Root-H Authority and Final Closure

Each cycle records what changed as a result of the cycle, not just what was read.

## Cycle 1 — Identity and authority

- Re-read `origin/main` = `17edacbe`, admin bootstrap = `621385b4`, all three rulesets, and the eight historical PR heads.
- Re-read `manifest.json` at the admin ref: 44 root slots, three pinned canonical-main observations, one
  candidate-scoped source authorization (`t9`, different branch).
- Recovered the frozen candidate by digest-verifying the published patch (`c02d63f9…`) and confirming the applied tree
  is bit-identical to `5160bbee`.
- **Change produced:** a verified, reproducible base of facts; the previous "174 tests" figure was replaced by a
  measured `162/162` under direct execution, exposing a real defect (Cycle 4).

## Cycle 2 — Security contract reconciliation

- Built the requirement matrix separating development authority / process grant / Owner Witness / source-path admission /
  canonical merge approval. They are five different things and were kept distinct in every artifact.
- Established that the resolver treats the manifest root slot + task packet + expansion record + observation pin as one
  atomic authority tuple, and that `scripts/`+`tests/` grants are process-scoped (only `src/**` is re-verified per path).
- **Change produced:** the packet design was changed from "one JSON record" to the exact four-part tuple the resolver
  actually consumes; a record that looked plausible but was not loadable would have been worthless.

## Cycle 3 — Minimal authorized implementation

- Applied the verified candidate to `9715d57f`, published branch + draft PR #143 with the real code and tests.
- Authored the prospective administrative packet (root slot, observation pin, task packet, additive manifest patch) plus
  an Owner approval packet and a publish procedure.
- **Change produced:** the manifest was rewritten with the exact serialization
  (`json.dumps(indent=2, sort_keys=False, ensure_ascii=False)`) after four other formats were measured to reproduce a
  wrong byte stream; the result is a **78-insertion, 0-deletion** diff.

## Cycle 4 — Adversarial verification

- Found the duplicate `__main__` runner block and proved the truncation (162 of 174 tests, exit 0, silent skip). Fixed it;
  direct execution now runs all 174.
- Ran an A/B resolution test in a throwaway clone: packet as canonical ref → both granted paths authorized, every control
  path denied; real canonical ref → `NOT_OBSERVED`, both paths denied.
- Attacked the packet itself: control paths, `src/**` paths, neighbouring `tests/` paths — all denied, confirming no
  wildcard leakage.
- **Change produced:** the packet's correctness is now demonstrated, not asserted; and the candidate's test-efficacy is
  real rather than a collection artifact.

## Cycle 5 — Cross-root compatibility

- Compared with #121, #128, #130, #131, #132, #138, #139. #131 is the authorized ancestor and is preserved unchanged;
  #138 stays the docs/artifact surface; #139 remains DENY with an exact proposed mechanism.
- Confirmed the frozen three-state vocabulary and overall PASS/FAIL are intact, and that the two conflicting PRs
  (#121 `AUTHORIZED_CANDIDATE`, #128 `AUTHORIZED_DEPENDENCY`) were not absorbed.
- **Change produced:** no new authority state was invented; the two vocabulary conflicts are recorded as Owner
  architecture decisions instead of being silently normalized.

## Cycle 6 — Independent final review and freeze

- Independent LOW-reasoning reviewer challenged every authority claim and success condition; findings and dispositions are
  in `INDEPENDENT_REVIEW.md`.
- Froze: PR #143 head, PR #144 head, the A/B evidence, the P0 matrix (P0-X1 still PARTIAL), and the integration order.
- **Change produced:** the final claim set was reduced to what is measurable; anything unverifiable is marked
  `NOT_OBSERVED` rather than promoted.

## Cycle 6 addendum — two-reviewer outcome

Two independent read-only reviewers ran against the published artifacts. Review 1 passed all five challenged claims.
Review 2 challenged the claims harder and produced nine findings, of which five were accepted and repaired before the
final publication: F1 (the inherited `AUTHORIZED_DEPENDENCY` class is data-gated, not dead code — corrected in
`FINAL_REPORT.md` §5, `P0_CLOSURE_MATRIX.md` and D7), F3 (the publication procedure diffed against the wrong base),
F4 (a `src/**` admission proposal was bundled into the administrative packet and has been moved to `proposals/` here as
documentation), F5 (task packet `initial_head_sha` corrected to `9715d57f`), F7 (wording about editing `manifest.json`).
F2, F6, F8 and F9 are recorded as disclosures. F9 is deliberately **not** "fixed": making `_expansion_authorizes()` inspect
`authenticated_owner_witness_present` is an Owner architecture decision (D2), not a change this Goal may make
unilaterally.
