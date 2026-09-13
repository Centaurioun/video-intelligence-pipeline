# Run ledger: run-20260913-gate0-host-model-resolution

Start branch: planning/superpowers-orchestration-v2
Start SHA: ab0a1118ca0437bd09ff012f218e61e236f77d14
Start sync: planning branch equal to origin/planning/superpowers-orchestration-v2; canonical origin/main observed at 4736b2e7ef3fa4646acc4ccfe3f767a0cc823359.
Pre-existing untracked: .agents/, video-intelligence-pipeline-prompt.md (preserved; not in scope).

| lane | status | disposition |
|---|---|---|
| host_contract | HANDOFF_READY | INTEGRATED; memo commit c37cbec4809bc2e635dc7bf495cc6a09a1ae8449 |
| model_envelope | HANDOFF_READY | INTEGRATED; memo commit 1421f69f28e0b18802e7745ea6f1edfaa2744cf7 |
| compatibility_matrix | HANDOFF_READY | INTEGRATED; memo commit 9e40cb02eb7aa3700ccbef11e32952f1c72b0b9b |
| critical_path | HANDOFF_READY | INTEGRATED; memo commit 8751c4ffc3c7554dbdd09720103e80a574b8d22e |

All four lanes were REVIEW_ONLY, isolated from the canonical checkout, and
used verified gpt-5.6-luna / medium. No lane provisioned, installed,
downloaded, accessed protected media, called providers, or executed inference.
