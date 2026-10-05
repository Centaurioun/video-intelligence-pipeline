# Independent Phase 0 Harness Review

- Task: `H3-B05-224-PROCESSOR-BINDING-CLEAN-CERTIFICATION-GEN2`
- Generation: 2
- Lane: `H3-B05-224-GEN2-PHASE0-REVIEW`
- Reviewed base: `1458e814f7779f23b72377f58c369903fbd7a37c`
- Disposition: **BLOCK**
- Model process authorization disposition: **NOT READY; do not start or authorize the single model process based on this harness snapshot.** This review itself grants no execution authority.

## Findings

### BLOCK — Warning IDs are inferred from substring presence, not a matched warning

[harness.py](/Users/yusuf/Repos/video-intelligence-pipeline/docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen2/harness.py:397) through line 404 concatenates all stderr and considers an ID observed whenever `str(token_id)` occurs anywhere in that text. It does not establish that the text is a warning, that the complete numeric token is `49406`/`49407`, or that either ID is identified in the warning's model-config context. An unrelated warning or another number containing these digits can satisfy the gate, after which the harness records the warning as the expected BOS/EOS warning and asserts `warning_unsuppressed`.

This makes the central warning-disposition evidence non-discriminating and can produce a false PASS. Before the one permitted model process, bind the check to captured warning records or exact, structured warning lines and assert both IDs as complete tokens in the relevant warning. Preserve the original stderr and keep warnings unsuppressed. Then update the frozen harness identity and Phase 0 evidence consistently; do not execute this snapshot.

## Checks that passed by static inspection

- Text and image call kwargs are explicitly passed in `TEXT_KWARGS` and `IMAGE_KWARGS` ([harness.py](/Users/yusuf/Repos/video-intelligence-pipeline/docs/agent-runs/run-20261005-h3-b05-224-processor-binding-clean-certification-gen2/harness.py:38)); the frozen/default manifests enumerate their explicit values and declared defaults.
- Model loads have one static `SiglipModel.from_pretrained` entrypoint and no retry loop (lines 339–343); processor loading has one entrypoint (line 335).
- Offline environment variables are set before the Transformers import (lines 78–94, 119–127, 315–320). Socket and urllib guards are installed before Transformers, and network attempts are recorded.
- Python warnings are configured to always emit and tee to the warning stream; stderr is forwarded while captured (lines 130–166). No warning suppression is present.
- The harness checks model weights, processor assets/digest, image preprocessing digest, model/processor/tokenizer classes, and distinguishes configured `SiglipImageProcessor` from expected runtime `SiglipImageProcessorPil` (lines 27–37, 296–309, 332–343, 390–392).
- It retains raw and normalized text/image embeddings, runs exactly two evaluations in the same process, and checks repeatability and normalization tolerances (lines 203–220, 382–388, 409–453, 476–485).
- The normalization implementation is explicitly bound to `persistent_local_index.embedding.l2_normalize` (line 328; frozen-config identity fields).
- Process-count output includes PID, timestamps, command, harness digest, load-event count and repeat count (lines 505–519), but it is harness-authored evidence rather than independent OS-level invocation evidence. The process count record also hardcodes `MODEL_PROCESS_INVOCATIONS: 1` in both success and failure output (lines 255–269, 506–519); it should be interpreted only as this harness-run record, not proof from an independent process monitor. This limitation reinforces the need to fix the warning gate before execution but is not an additional blocker by itself.

## Final readiness

**BLOCK.** The warning gate can falsely certify the required warning observation. Repair and re-freeze the harness and its identity/Phase 0 records, then obtain a new independent Phase 0 review. No model process was started by this reviewer.
