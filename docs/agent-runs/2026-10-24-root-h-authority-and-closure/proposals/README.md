# Documentation-only proposals (NOT administrative authority)

These two files are **documentation**, not administrative records, and nothing in this PR loads or references them.

They were originally bundled inside the administrative packet (PR #144). An independent reviewer flagged that shipping a
ready-to-apply `src/**` admission proposal inside a packet that explicitly authorizes no `src/**` invites
misreading (finding F4 in
[`../../../owner-approval-packet/FINDINGS_AND_DISPOSITIONS.md`](../../2026-10-24-owner-approval-packet/FINDINGS_AND_DISPOSITIONS.md)).
They were therefore removed from PR #144 and moved here, where they are clearly marked as proposals.

- `pr139-source-snapshot-admission-proposal.json` — a *proposed* mechanism for admitting PR #139's
  `src/vip_fvs/source_snapshot.py` (30 exact paths, **no wildcard directory authorization**). Its own fields say
  `proposed_not_effective`, `effective_only_after_owner_merge`, and `requires_owner_signature_or_witness: false`
  because no Owner witness exists to attach.
- `pr139-owner-witness-template.json` — the empty template an Owner witness would have to fill and sign out-of-band.

**Admission of PR #139 remains DENY.** These proposals create no authority, are not referenced by
`manifest.json`, and are not read by `scripts/verify-workspace.sh`.
