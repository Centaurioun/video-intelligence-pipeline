# Revision-10 Successor — Authority Mapping and Checkpoint A

**Run:** `run-20260922-gate0-rev10-successor-v1`  
**Checkpoint:** `A`  
**Role:** `G0_REV10_SUCCESSOR_AUTHOR`  
**Branch:** `chatgpt/gate0-rev10-successor-v1`  
**Branch base:** `44efd6276193590f21ad17620ed8e33111ee579a`

This is static architecture/specification authoring evidence only. No implementation, build/sign,
Generation B, live Stage B, provider/model call, protected/archive-media processing, runtime policy
approval, Gate promotion, or canonical-main mutation is authorized or claimed.

## 1. Exact base and mutable repository facts

Fresh repository resolution before authoring established:

| Subject | Resolved value |
|---|---|
| required Revision-9 targeted-review subject / branch base | `44efd6276193590f21ad17620ed8e33111ee579a` |
| failed Revision-9 spec blob | `b241a73a80a51ab2bc477dae0730e62beaf8c65f` |
| certified Revision-7 subject | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| certified Revision-7 spec blob | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| later Revision-9 freeze-record commit, metadata only | `d350f984abcdbb3c63e2d8175bf00b4612430586` |
| canonical `main` at authoring start | `12e3b199591511f46c9e885008ad69237f462fb7` |
| Gate-0 controller at authoring start | `246bc4abadbc74a7ff0690cd45b7b606c5354bbc` |

The requested author branch did not exist before this run and was created from the exact failed
Revision-9 subject, not from a reviewer branch and not from the later freeze-record commit.

## 2. Review evidence independently consumed

| Evidence | Required identity | Author check |
|---|---|---|
| RR9-1 authority/mechanical | head `6ad8c92fd20eeb1caa43a0b33ff472a7b9ac6e58`; blob `6ff39a4883e0bc7a3a63152380bfab569b43492a` | full memo read; PASS mechanics accepted as evidence |
| RR9-2 evidence semantics | head `caa0c26032ea1d6e554e5bb9dae40bf6a48ba196`; blob `6a10d524a4a5173b2ff87e6e71bc37cd21904876` | full memo read; F01 reproduced conceptually; F02 stale reference confirmed |
| RR9-3 privacy/retention | head `fdc18815572fbe58711dd0e2505cc94105d2df0e`; blob `bd35a31e28cbafe7051a22edbe1b03ab330e6c6a` | full memo read; path/B1 contradiction accepted; arm-(d) ambiguity confirmed |
| moderator adjudication | head `a7df39951f8e7dbbf444962e63210f89715c19b8`; blob `ecef25c11ab0dd50fc2688626087b6588752ce9e` | full record read; AD-R9-01..05 selected within owner-delegated scope |

The review remedies were not treated as self-proving. The author checked each finding against the
Revision-9 specification and governing authority before using it.

## 3. Preserved authority identities

| Authority | Verified blob |
|---|---|
| historical B+D1 ruling | `82f035fbe45f4af99a72174b7af7bdb54609789e` |
| Revision-8 review-convergence ruling | `9570052f5b3af5a180f13bbdcd1dc246566e2c1d` |
| governing C² rev-6 specification | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` |
| frozen recovery Evidence-DAG implementation plan | `827ad4e19f56812562dc93376a36f33204800a8d` |
| frozen entitlement renderer | `77451d264f37d0290175bedacfe7c090371760a8` |

The historical root ruling remains preserved at its existing path. No predecessor ruling is changed.

## 4. Successor authority map

The new ruling
`docs/gates/gate0/rulings/2026-09-22-rev9-targeted-review-successor-design-ruling.md`
is drafted as the bounded current successor authority. It:

- preserves Revision 7 as the certified semantic predecessor;
- preserves failed Revision 8 and failed Revision 9 as historical review evidence;
- exercises the recorded `FUTURE_OD1_B_REQUIRES_NEW_OWNER_RULING_AND_SPEC_REVISION` trigger through
  the owner-delegated moderator direction;
- fixes `OD_1_B_ONLY` at design time with no runtime selector or fallback;
- preserves historical B1 as truthful historical evidence while superseding it as a universal future
  pass condition;
- freezes `VERIFIER_DERIVED_ENTITLEMENT_POLICY_CLOSURE_V1`;
- freezes the test-only origin-sensitive measurement-oracle requirement without adding a field/node;
- retains the generation-scoped privacy root and closes exact role paths;
- clarifies P19 arm (d) without a fifth class or third P20 mode.

## 5. Higher-authority C² check

The C² rev-6 file contains neither a `B1` requirement nor the historical `c6e5d058...` literal. Its
§28 requires the unchanged renderer, byte-identical rendered policy where applicable, preserved signing/
bundle/designated-requirement form, and no network-entitlement widening. The unchanged renderer directly
serializes the current resolved absolute S1 path values.

The successor is compatible because it preserves **same-S1 generation-local byte reproducibility** and
exact signer/payload binding while independently deriving the expected policy from that generation's
exact S1. It does not require cross-generation equality to one historical S8 literal. Therefore:

`C2_AMENDMENT_REQUIRED = NO`.

## 6. Checkpoint-A scope verification

Checkpoint A changes only:

1. the new Revision-10 successor design ruling; and
2. this run's authority-mapping evidence.

The governed specification is intentionally unchanged at this checkpoint. Implementation plan and code
remain untouched. Checkpoint B owns the specification remediation.
