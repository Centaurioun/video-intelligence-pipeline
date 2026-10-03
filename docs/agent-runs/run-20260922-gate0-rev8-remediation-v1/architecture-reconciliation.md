# Gate-0 Revision-8 Remediation — Architecture Reconciliation

**Run:** `run-20260922-gate0-rev8-remediation-v1`  
**Role:** exclusive specification-remediation author  
**Base:** `e70b46aa3607d8719f06eecb0828f53b066ace0d`  
**Failed Revision-8 spec blob:** `db7436be7e538fb2d1dc401db900109567c45cd7`

## 1. Verified authority state

Before authoring, live repository refs were re-resolved:

- canonical `main` = `12e3b199591511f46c9e885008ad69237f462fb7`;
- `controller/gate0/portfolio-v1` = `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`;
- target remediation branch did not exist;
- the remediation branch was created from the exact failed review subject, not from a reviewer branch or
  the later Revision-8 freeze-record commit.

The moderator finding register blob
`117279f3e8a5783a43eb5202190a0df77913d269` and owner-delegated direction blob
`8f1120cca42e3391219b0f221f540823f2a90700` were read in full. Reviewer claims were checked against the
frozen Revision-8 bytes before adopting any remedy.

## 2. Receiving-review reconciliation

| Finding | Frozen-subject verification | Remediation direction |
|---|---|---|
| CR-01 / R8-R2-F01 | confirmed: rows 2/4/5/19 can accept a matching primitive without proving same-invocation N4a→N4b source continuity | add a named Tier-1 continuity obligation that carries all four N4a results through N4b and adversarially rejects recomputation, replay, matching injection and alternate sources |
| CR-02 / R8R3-MC-01 | confirmed: N1/P1 point to §7.3 instead of §7.2; DR-6 points to §4.2 instead of §12.4 | repair all identical stale echoes found in the successor |
| CR-03 / R8R3-MC-02 | confirmed: P24/row17 require `target_safety_validation_ref` while exact S3 census omits it; §7.4 falsely assigns `argv` to P3a/P3b | add the existing envelope reference to the exact S3 schema and describe `argv` as recorded run configuration rather than inventing a security check |
| CR-04 / R8R3-MC-03 | confirmed: V-20 names no closed marker set | freeze `{TODO,TBD,FIXME,XXX}` as normative scanner data; preserve own-row exclusion |
| CR-05 / R8-R4-A1 | confirmed: “B alone” cannot be the event-time operational `codesign` subject while B omits the complete app | apply AD-R8-01 two-surface event-time/durable-audit model |
| CR-06 / R8-R4-A2 | confirmed: exact absolute S1 can leak a user-home prefix under ordinary local layout | apply AD-R8-02 using one verifier-materialized canonical root |
| CR-07 / R8-R4-M1 | confirmed: P20 total two-mode partition is contradicted by the design-record exemption | apply AD-R8-03: authority-record bytes/digest are ordinary Mode A through existing arm (d) |
| CR-08 / R8-R1-NB1 | confirmed nonblocking lower-authority handoff staleness | no candidate change required; live ref is recorded, historical handoff left untouched |

## 3. Constrained brainstorming result

The owner-delegated decisions are frozen; this author did not reopen them. Brainstorming was used only to
select the minimum deterministic representation needed by AD-R8-02 and to stress incompatible
alternatives.

### Selected

`VERIFIER_MATERIALIZED_CANONICAL_ROOT_V1` with generation root
`/private/tmp/vip-gate0/<generation_identity>/root`.

The verifier materializes the renderer-visible local layout there and the renderer consumes those exact
absolute paths. Paths outside that root and indirections resolving outside it fail closed before tracked
generation evidence is committed.

### Rejected

- **Post-hoc S1 redaction:** rejected because the retained object would no longer be the exact
  renderer-consumed S1.
- **User-home symlink/alias as the canonical path:** rejected because it reintroduces path-substitution,
  personal-path and TOCTOU ambiguity and creates a producer/caller-selectable bypass surface.
- **Track the complete signed application to make N5 easy:** rejected because the predecessor privacy
  architecture and AD-R8-01 explicitly prohibit that retention.
- **Make payload→S8 reconstruction load-bearing:** rejected because AD-R8-01 keeps it optional/extra and
  exact event-time S8 is retained directly.
- **Create a third P20 mode or fifth P19 class:** rejected because AD-R8-03 explicitly freezes the existing
  two/four cardinalities.

## 4. Authority boundaries

This run writes only the successor ruling, governed specification, and its own remediation evidence. It
does not modify the implementation plan, implementation code, reviewer/moderator records, historical
rulings, canonical main or the Gate-0 controller. It performs no build/sign, Generation B, live Stage B,
provider/model activity, protected-media processing or runtime-policy decision.
