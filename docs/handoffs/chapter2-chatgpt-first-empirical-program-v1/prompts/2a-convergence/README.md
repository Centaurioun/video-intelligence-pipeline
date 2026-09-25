# Chapter 2A Convergence — Prompt Series Index

**Immutable prompt set:** `d3ad22e53d547c0ebb25d9c5445bd939728d9061`  
**Convergence branch:** `planning/chapter2-empirical-program-20260925-v1/2a-convergence`  
**Execution model:** C01 -> C02 -> C03 -> C04 -> C05, sequential inside one convergence branch.

You may use a **fresh ChatGPT instance for every stage**. Do not start the next stage until the prior stage is durably complete. If a stage times out, resend the same launcher; the full prompt requires receipt/branch recovery.

## C01

Full immutable prompt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C01_TERMINAL_INTAKE_AND_INPUT_PINNING.md

Expected prompt blob: `74bd3c4a4f52069ca7a4df3dd9259e3ddf16d806`

Launcher:

```text
@superpowers

Continue Chapter 2A convergence stage C01 on the assigned convergence branch.

Read and execute exactly the instructions at:
https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C01_TERMINAL_INTAKE_AND_INPUT_PINNING.md

Expected prompt blob: 74bd3c4a4f52069ca7a4df3dd9259e3ddf16d806

Do not execute any later convergence stage.
Do not start 2B.
Do not merge main.
```

## C02

Full immutable prompt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C02_IDENTITY_LINEAGE_MISSINGNESS_EVIDENCE_RECONCILIATION.md

Expected prompt blob: `9731a3f24210dd5ee39237d8034572cc96519a51`

Launcher:

```text
@superpowers

Continue Chapter 2A convergence stage C02 on the assigned convergence branch.

Read and execute exactly the instructions at:
https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C02_IDENTITY_LINEAGE_MISSINGNESS_EVIDENCE_RECONCILIATION.md

Expected prompt blob: 9731a3f24210dd5ee39237d8034572cc96519a51

Do not execute any later convergence stage.
Do not start 2B.
Do not merge main.
```

## C03

Full immutable prompt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C03_STATISTICS_MULTIPLICITY_INTERRATER_DECISION_RECONCILIATION.md

Expected prompt blob: `f0ec5fd36a7c5057b5f69ce6bd468a6d06cb71a7`

Launcher:

```text
@superpowers

Continue Chapter 2A convergence stage C03 on the assigned convergence branch.

Read and execute exactly the instructions at:
https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C03_STATISTICS_MULTIPLICITY_INTERRATER_DECISION_RECONCILIATION.md

Expected prompt blob: f0ec5fd36a7c5057b5f69ce6bd468a6d06cb71a7

Do not execute any later convergence stage.
Do not start 2B.
Do not merge main.
```

## C04

Full immutable prompt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C04_FROZEN_PROTOCOL_SET_COMPOSITION.md

Expected prompt blob: `83adbcf3772b182b75e45d8c6dcbcafecb33e186`

Launcher:

```text
@superpowers

Continue Chapter 2A convergence stage C04 on the assigned convergence branch.

Read and execute exactly the instructions at:
https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C04_FROZEN_PROTOCOL_SET_COMPOSITION.md

Expected prompt blob: 83adbcf3772b182b75e45d8c6dcbcafecb33e186

Do not execute any later convergence stage.
Do not start 2B.
Do not merge main.
```

## C05

Full immutable prompt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C05_ADVERSARIAL_VERIFICATION_AND_TERMINAL_FREEZE.md

Expected prompt blob: `8aff97b4730014c6650d3dc59b17be5ab2e22374`

Launcher:

```text
@superpowers

Continue Chapter 2A convergence stage C05 on the assigned convergence branch.

Read and execute exactly the instructions at:
https://github.com/Centaurioun/video-intelligence-pipeline/blob/d3ad22e53d547c0ebb25d9c5445bd939728d9061/docs/handoffs/chapter2-chatgpt-first-empirical-program-v1/prompts/2a-convergence/C05_ADVERSARIAL_VERIFICATION_AND_TERMINAL_FREEZE.md

Expected prompt blob: 8aff97b4730014c6650d3dc59b17be5ab2e22374

Do not execute any later convergence stage.
Do not start 2B.
Do not merge main.
```

## Operating rule

- C01 must run first.
- C02 requires C01 receipt.
- C03 requires C02 receipt.
- C04 requires C03 receipt and no blocking conflict.
- C05 requires C04 receipt and performs the terminal cold verification.
- P/Q/R/S/T roots remain sealed throughout convergence.
