# Required Outputs from the Fresh ChatGPT G/H Evaluation

The user does not want the fresh ChatGPT to jump directly to a prompt based on prior ChatGPT conclusions.

The fresh ChatGPT must produce durable reasoning first.

## Output 1 — independent assessment

Create and push:

docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-1/INDEPENDENT_G_H_ASSESSMENT.md

Minimum content:
- exact refs fetched;
- authority files read;
- Root G independent verdict;
- Root H independent verdict;
- contradictions/findings reproduced;
- statements in the DeepSeek reports that are accepted/rejected/uncertain;
- owner decisions genuinely required;
- dependency/write-domain consequences;
- Six-Cycle summary;
- explicit assertion that bias-gated material was not read before this file was written.

## Output 2 — comparative synthesis

After Output 1 is pushed, read the bias-gated prior material and create:

docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/FINAL_G_H_SYNTHESIS.md

Minimum content:
- fresh assessment vs prior portfolio result;
- fresh assessment vs prior ChatGPT partial notes;
- points of agreement;
- points of disagreement;
- evidence resolving each disagreement;
- rejected alternatives and reconsideration triggers;
- final Root G status/action;
- final Root H status/action;
- whether an owner/admin authority amendment is a common precursor;
- whether existing G/H DeepSeek chats continue or new chats are required;
- whether spec/writing-plan gates are next.

## Output 3 — actionable prompt files

Do not paste long final prompts only in chat.

Write each actual next-action prompt to GitHub first.

File names should reflect the actual conclusion, not a pre-decided workflow.

Examples only:
outputs/ROOT_G_NEXT_ACTION_PROMPT.txt
outputs/ROOT_H_NEXT_ACTION_PROMPT.txt
outputs/PORTFOLIO_ADMIN_AUTHORITY_AMENDMENT_PROMPT.txt
outputs/ROOT_G_SPEC_PROMPT.txt
outputs/ROOT_H_SPEC_PROMPT.txt

If G and H both require one common admin precursor, it is valid to create:
- one shared precursor prompt;
- plus separate follow-up prompts if needed.

If G or H needs no action, do not manufacture a prompt.

## Output 4 — final chat response

The final chat response to the user should be in Turkish.

It should NOT dump the long prompt text inline.

It should state:
- what the fresh analysis concluded;
- what action is next for G;
- what action is next for H;
- which DeepSeek session receives each prompt:
  - existing Root G;
  - existing Root H;
  - fresh Root G;
  - fresh Root H;
  - fresh admin/portfolio session;
- links to the GitHub prompt files;
- link to FINAL_G_H_SYNTHESIS.md.

The user will click the GitHub file link and copy the prompt from there.

## Important

Do not use a generic "new portfolio" merely because the prior session did.

The fresh synthesis is allowed to conclude:
- continue existing G;
- continue existing H;
- create fresh replacements;
- run admin authority amendment first;
- write specs/plans first;
- or defer one root.

The conclusion must come from current evidence, not handoff expectations.
