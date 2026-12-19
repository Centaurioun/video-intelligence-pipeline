# RUL-399 P14/P15 generated resource/stop probe

Python 3.13.18 arm64 on Darwin 27.0; source `resource_stop.py`; raw observation `result.json`. Generated child processes only. No VIP product code, model, media, or system-wide memory pressure was used.

The parent sampled child RSS with `/bin/ps -o rss= -p PID` (reported in KiB, converted to bytes) on a 5 ms polling loop, using a 32 MiB generated threshold. The touched 64 MiB bytearray crossed the threshold; an observation reached 88,096,768 bytes before the parent sent SIGTERM, and `wait()` confirmed exit status -15/process termination. This demonstrates independent sampling, threshold detection and direct-child enforcement in this fixture. It also demonstrates material overshoot between samples (54,542,336 bytes (52.0 MiB) above threshold in the recorded sample), so it is not a hard ceiling or a product tuning recommendation. The capture records monotonic sample timestamps; no attempt was made to infer production MPS allocation.

P15 generated SIGTERM injections reached three explicit worker phases (`construction`, `inference`, `idle`). All three returned -15 and parent `wait()` confirmed termination. Measured signal-to-wait completion was 1.539 ms, 1.550 ms and 10.648 ms. These are one-shot local generated observations; no native model or non-cooperative inference was present. SIGTERM is cooperative at the OS process level and is not evidence about an EG2/MPS teardown contract.

Reproduction: `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python resource_stop.py` from the project root. The script writes its temporary fixture directory under `/tmp` and leaves no intentional persistent service. Raw run is retained as generated evidence, not a reliability qualification.
