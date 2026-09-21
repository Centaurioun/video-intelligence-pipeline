# ChatGPT B — Gate-1 Preparation Run Manifest

- lane_id: `B`
- planning_ref: `c79452810718f114e3b21beed01756c602e41f27`
- base_main: `12e3b199591511f46c9e885008ad69237f462fb7`
- branch: `chatgpt/gate1-prep-v1`
- current_main_changed_from_launch: `NO`
- gate1_controller_ref: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`
- gate1_certified_synthetic_candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`
- portable_runtime_execution: `NOT_OBSERVED`

This lane performs repository/static preparation only. It does not authorize or execute a real Gate-1 benchmark, provider/model inference, model acquisition, protected-media work, Gate promotion, production/export, destructive Git, or canonical-main mutation.

The Gate-1 controller branch is divergent from current canonical `main`; its certified synthetic implementation is treated as frozen Gate-local evidence and is not silently integrated into this main-based preparation branch.

FVS dependency classification: `PARTIALLY_INFORMS`; dependency closure: `NO`.
