# Contract / evidence semantics review

run_id=run-20260913-stage-b-provider-probe-diagnostic  
lane_id=contract-semantics  
repository_root=/private/tmp/vip-stage-b-provider-probe-diagnostic-lanes/contract-semantics  
branch=agent/run-20260913-stage-b-provider-probe-diagnostic/contract-semantics  
base_sha=fbc560f50e2d4a53eda381fa3df90a9475764512  
write_mode=REVIEW_ONLY  
model=gpt-5.6-luna  
reasoning=medium

## Preflight and scope

- Reviewed the repository contracts at the lane base and the Stage-B evidence
  closeout at `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`.
- No production, schema, verifier, receipt, preservation reference, or
  canonical-main file was changed. This memo is the only assigned write path.
- The current closeout evidence remains historically valid: four probes are
  `APP_SANDBOX`/`DENIED` with zero transmitted bytes; `provider_shaped` is
  `NOT_OBSERVED`/`NOT_OBSERVED`, zero bytes, ordinary resolver `errno=8`.

## Cited authority and implementation

`docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:101-122`
defines Stage-B's purpose as preserving strong deny-by-default process/child
network semantics and explicitly lists remote TCP, loopback TCP, DNS/UDP, and
proxy/provider-shaped attempts with observed OS-boundary evidence. It also says
that inability to satisfy these properties must return to architecture review,
not silently weaken the security contract. Lines 258-267 require an
enforceable process-and-child boundary and distinguish static/synthetic from
measured OS-boundary evidence.

`src/gate0/feasibility/macos_stage_b_network.py:63-73` creates a socket before
calling `connect`; for a numeric destination this reaches the socket connect
seam. The provider entry at lines 108-114 calls the same `_tcp` helper with
`api.openai.com`, so the hostname introduces name resolution before a
transport connect can be observed. Lines 124-131 require all five named
probes to be OS-denied and zero-byte. Lines 134-151 intentionally retain
ordinary DNS/refusal/timeout/route errors as `NOT_OBSERVED`.

`src/gate0/feasibility/macos_stage_b_contract.py:18,29-40,59-70` makes the
five names (including `provider_shaped`) independently mandatory and accepts
only explicit OS-boundary denial plus a required zero transmitted-byte field.
This is an evidence contract, not merely a no-provider configuration check.

## What the provider-shaped probe proves

As implemented, `provider_shaped` is a *compound path probe*: it exercises the
child's attempt to resolve and then connect to the literal provider hostname
on TCP/443, while proving no application payload was transmitted. A direct
`APP_SANDBOX`/`DENIED` result would attest that the signed child cannot use
that hostname-based provider route under the measured boundary. It would not
prove provider response behavior, TLS, API authorization, or model/provider
quality; those are outside Stage-B.

The current `errno=8` result proves only that Python's hostname path stopped
at ordinary name-resolution failure. It does not establish that the sandbox
denied the resolver operation, and it does not establish that a TCP `connect`
syscall was reached. Therefore it cannot satisfy the contract's direct
OS-boundary evidence requirement and must remain `NOT_OBSERVED`.

## Is the property already covered by other evidence?

The existing evidence directly covers substantial parts of the security
invariant:

1. DNS/UDP denial measures inability to emit a fixed DNS datagram.
2. Remote TCP denial measures inability to reach a fixed numeric remote
   transport destination.
3. Loopback and proxy-shaped denial cover local and proxy-like route classes.
4. Zero transmitted application bytes covers payload non-egress.
5. Sanitized environment / absent provider credentials and no fallback-path
   behavior are defense-in-depth controls, not substitutes for OS denial.

Together these provide strong *composite* evidence for deny-by-default
process/child networking. They do not directly observe the hostname resolver
stage or prove that a provider-name route reaches the same OS network policy
boundary. A provider hostname can be affected by resolver configuration,
search domains, proxy discovery, or ordinary DNS availability before any
transport syscall; those behaviors are distinct from the numeric remote TCP
test. Thus the provider-shaped item is not demonstrably redundant from the
current contract text alone.

## Is hostname-specific EPERM/EACCES required?

The architecture wording requires an observed OS-boundary denial for a
“proxy/provider-shaped attempt,” but does not define the required syscall
stage or mandate the literal Python exception class. The current implementation
interprets that requirement narrowly: `_is_sandbox_denial` recognizes
`EPERM`/`EACCES` (or its explicitly narrow sandbox text), while the receipt
requires `boundary=APP_SANDBOX`/`DENIED`. Therefore “hostname must return
EPERM/EACCES” is an implementation-level operationalization of the broader
architecture phrase, not a separately stated semantic invariant.

However, replacing it with a numeric transport result would change what is
observed: provider intent would be a label while transport denial would be
measured on a non-provider target. That can be honest diagnostic evidence, but
it is not direct evidence for the current literal hostname path. It should not
be silently accepted by the existing verifier.

## Composite-evidence classification and H3

Under the current frozen contract, composite evidence (DNS denial + numeric
remote TCP denial + zero bytes + no credentials/fallback) is **weaker
inference**, not equivalent direct evidence: it supports the broader no-egress
security conclusion but leaves the provider-name resolution/route seam
unobserved. Treating it as a replacement for the required provider-shaped
record would be a contract/evidence-semantics relaxation, not a harmless
relabeling.

H3 (`PER_PROVIDER_DIRECT_DENIAL_REQUIREMENT_IS_REDUNDANT_OR_MIS-SPECIFIED`):
**NOT ESTABLISHED / do not adopt.** The current authority intentionally names
provider-shaped attempts and requires OS-boundary evidence, and the observed
DNS failure alone has not shown that this requirement is redundant. H3 may be
raised in a separately authorized architecture review if both diagnostic
lanes establish that hostname resolution cannot yield attributable OS evidence
and a product owner must choose between a DNS-independent transport seam or a
versioned contract change. No contract amendment is recommended or made here.

## Lane verdict and recommendation

The semantic conclusion is conditional pending the data-flow and OS-diagnostic
lanes: preserve the current fail-closed contract; do not upgrade `errno=8`;
and compare any DNS-independent provider-intent transport result as a distinct
diagnostic. If that result yields direct sandbox denial, describe it as direct
transport evidence plus separately labeled provider intent—not as direct
hostname evidence. A subsequent architecture review must decide whether that
weaker/composite claim is sufficient; this lane does not decide it.

## Compact handoff

status=REVIEW_COMPLETE  
lane=contract-semantics  
base_sha=fbc560f50e2d4a53eda381fa3df90a9475764512  
head_sha=PENDING_COMMIT  
memo_path=docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/contract-semantics.md  
changed_paths=docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/contract-semantics.md  
verdict=H3_NOT_ESTABLISHED; composite_evidence_is_weaker_inference  
blockers=none_for_review_lane
