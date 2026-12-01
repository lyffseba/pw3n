---
base_model: Qwen/Qwen3.8-27B
tags:
- pi
- qwen
- river
- modal
- benchmark
---

# pwendi

**Benchmark record. Not a trained model. No weights in this repository.**

pwendi scores base `Qwen/Qwen3.8-27B` on the same 20 held-out Harbor tasks, `pi` tools, and thinking-off settings used for the PINGI paired eval. River serves the model. Modal runs the sandbox.

| | |
|---|---|
| Code | https://github.com/lyffseba/pwendi |
| Protocol | https://github.com/lyffseba/pwendi/blob/main/docs/PROTOCOL.md |
| PINGI findings | https://github.com/lyffseba/pingi/blob/main/docs/FINDINGS.md |
| Research notes | https://github.com/lyffseba/xai |

## Status

Local harness smoke passed on 2026-12-01. That smoke did not call River or Modal. The Qwen column is not filled in. Do not read this page as a model score.

The PINGI reference vendored for the comparison is the 20-task check: base Inkling 10/20, `pingi-pilot` 11/20. A later separate 60-task check put that same pilot behind base Inkling, 23/60 vs 27/60. Do not average those checks.
