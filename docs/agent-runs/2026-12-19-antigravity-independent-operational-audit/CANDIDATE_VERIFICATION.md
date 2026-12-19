# Candidate Verification

Verified independently at campaign start via read-only `git` and `gh` commands on 2026-12-19.

## 1. Git References and Ancestry

| Reference | Expected | Independently Observed | Match |
|---|---|---|---|
| Operational candidate commit (`codex/vip-operational-delivery-20261219`) | `d63a8e726186c6ef757916504238bc42a481596e` | `d63a8e726186c6ef757916504238bc42a481596e` | YES |
| Operational candidate Git tree | `7ed9a9a3f78b934727be5525735d56d38fac2ebb` | `7ed9a9a3f78b934727be5525735d56d38fac2ebb` | YES |
| Canonical `origin/main` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | YES |
| Engineering branch (`codex/vip-personal-product-completion-20261219`) | PR #388 head | `ff7dd46a3f9b3ac080c76228833c0788ce188d94` | YES |
| Ancestry: `main` in candidate | Ancestor | `git merge-base --is-ancestor` exited `0` (ancestor) | YES |
| Audit branch prior existence | Did not exist | Absent on local and `origin` before creation | YES |
| New audit branch base | `d63a8e726186c6ef757916504238bc42a481596e` | `antigravity/vip-independent-operational-audit-20261219` created directly from candidate | YES |

## 2. Pull Request Verification

| PR | State | Head Branch | Head SHA | Base Branch | URL |
|---|---|---|---|---|---|
| #388 | OPEN | `codex/vip-personal-product-completion-20261219` | `ff7dd46a3f9b3ac080c76228833c0788ce188d94` | `main` | https://github.com/Centaurioun/video-intelligence-pipeline/pull/388 |
| #389 | OPEN | `codex/vip-operational-delivery-20261219` | `d63a8e726186c6ef757916504238bc42a481596e` | `main` | https://github.com/Centaurioun/video-intelligence-pipeline/pull/389 |

Candidate commit subject: `Require lock-bound RSS authorization before model construction and recheck readiness`.

## 3. Recent Operational Commit Stack

- `d63a8e726` — Require lock-bound RSS authorization before model construction and recheck readiness
- `a2fe43f05` — Bind Discovery launch to pinned offline runtime and document operational evidence
- `8ee2ed1eb` — Verify individual sources through pinned directories and reuse authenticated unchanged libraries
- `d97223055` — Measure worker RSS through native macOS task info under network sandbox
- `7f6a82143` — Guard and measure MPS allocation in the single production worker
- `69a0c0ebf` — Wire personal library preparation, shared production encoder, native playback and release launchers
- `ff7dd46a3` — Complete shared discovery, library indexing and generated qualification through CP08

## 4. Installed Runtime Manifest Digest

- Expected manifest SHA-256: `c0e51f7a36298391d7102b7e5d0aa8c70bfdb04c18787690a4304094611ea41e`
- Observed status: `NOT_OBSERVED` — No hardcoded default installed workspace path is embedded in `scripts/vip_runtime/launch.py` or `scripts/vip_runtime/runtime_release.py`, and this audit does not probe outside the repository or inspect the Owner's private operational workspace without an explicit path.

## 5. Commit Signing & GitHub Tooling

- `commit.gpgsign`: `true`
- `gpg.format`: `ssh`
- Signing key configured: YES (public key redacted)
- `gh auth status`: Logged in to `github.com` (scopes: `gist`, `project`, `read:org`, `repo`; token redacted)

## 6. Discrepancies

None observed in Git commit/tree/PR identity. Installed runtime manifest digest could not be independently hashed from repo-only paths (`NOT_OBSERVED`).
