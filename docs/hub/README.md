---
base_model: Qwen/Qwen3.8-27B
tags:
- pi
- qwen
- river
- modal
- benchmark
---

# pw3n

**Benchmark record. Not a trained model. No weights in this repository.**

pw3n scores base `Qwen/Qwen3.8-27B` on the same 20 held-out Harbor tasks, `pi` tools, and thinking-off settings used for the PINGI paired eval. River serves the model. Modal runs the sandbox.

| | |
|---|---|
| Code | https://github.com/lyffseba/pw3n |
| Protocol | https://github.com/lyffseba/pw3n/blob/main/docs/PROTOCOL.md |
| PINGI findings | https://github.com/lyffseba/pingi/blob/main/docs/FINDINGS.md |
| Research notes | https://github.com/lyffseba/xai |

## Status

On 2026-12-01, `Qwen/Qwen3.8-27B-FP8` solved 8 of the 20 held-out tasks with thinking off. Base Inkling solved 10. `pingi-pilot` solved 11. Against the pilot that is +1 / −4. No weights are in this repository. The row file is [docs/results/qwen-none.jsonl](https://github.com/lyffseba/pw3n/blob/main/docs/results/qwen-none.jsonl). The write-up is [docs/RESULTS.md](https://github.com/lyffseba/pw3n/blob/main/docs/RESULTS.md).

A later separate 60-task check put that same pilot behind base Inkling, 23/60 vs 27/60. Do not average those checks.
