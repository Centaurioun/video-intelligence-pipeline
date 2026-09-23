# V3 residual root cause

## Reproduction

At the V3 base (`d7d5da59ba50d40b8a9b73a0492f06206c436720`),
`prepare_real_source()` projected probe PTS directly into a compact ReviewBundle
record and never called `refine_retrieval_candidate(...)`.  The resulting record
was not the Gate-3 C2 byte-bound refinement authority.

`build_real_edit_plan()` then applied `gate3.refinement.is_binding_eligible()` to
that compact summary.  Its construction helper temporarily replaced the
predicate imported by `gate3.plan`, and the unit tests masked the defect with a
monkeypatch.  Thus the natural prepare -> sealed bundle -> ACCEPT -> plan path
could not establish authority.

The CLI also converted `--pilot-authorization` into opaque policy-reference
strings, so source revision/SHA, query, model/weights/semantic-space, index,
operation scope, and local-only policy were not validated before retrieval.

Finally, the verifier admitted a terminal interval whenever `end > start` even
without a measured Gate-3 stream-tail derivation.

Root-cause token: `TASK3_COMPACT_REFINEMENT_BYPASSED_AUTHORITATIVE_REFINEMENT_BOUNDARY`

## V3 remediation boundary

The service now invokes the existing refinement adapter against the named source,
persists the complete measured record canonically, and seals the compact summary
to that artifact's Gate-3 evidence digest.  Plan construction resolves and
revalidates the full artifact and uses Gate-3's production predicate directly;
there is no predicate replacement.  Prepare authorization is checked against
the exact current source/query/runtime/index scope.  The verifier explicitly
refuses unsupported terminal stream-tail intervals.
