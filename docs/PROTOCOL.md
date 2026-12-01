# Protocol

pw3n scores base Qwen on the same agent loop PINGI used for its 20-task paired eval. It does not retrain PINGI, and it does not replace the later 60-task finding.

## What is held fixed

| Setting | Value | Source |
|---|---|---|
| Tasks | The 20 names in [`data/heldout_tasks.json`](../data/heldout_tasks.json) | [PINGI pilot manifest](https://github.com/lyffseba/pingi/blob/main/docs/pilot-results/heldout_tasks.json) |
| Tools | `read`, `bash`, `edit`, `write` | [pi](https://docs.pi.dev/latest) tool contract, as implemented for the PINGI eval |
| System prompt | The PINGI prompt plus `<cwd>` | Same wording, so the comparison is not a prompt change |
| Thinking | Off | PINGI `none`. On River this must be sent as `reasoning_effort=none` |
| Temperature | `0.0` | PINGI eval |
| Generation cap | 4096 tokens | PINGI eval |
| Turn cap | 25 | PINGI eval |
| Grader | Harbor `tests/test.sh`, pass if reward `>= 1` | Same verifier |
| Sandbox | Modal, environment `pingi`, app `pw3n` | [Modal sandboxes](https://modal.com/docs/guide/sandboxes). Environment `main` killed PINGI sandboxes before exec. |
| Model call | River inference `Qwen/Qwen3.8-27B-FP8` | [River inference](https://docs.river.ai/guides/inference.md). Not the training API. |

The published Inkling rows are vendored at [`data/reference/`](../data/reference/) so the comparison does not depend on a live Tinker session.

## What this does not claim

PINGI's own later checks are separate and are not averaged into this table.

| Check | Result | Record |
|---|---|---|
| 20-task, 2026-11-22 | Pilot 11/20, base 10/20, +1 / −0 | [pilot-results](https://github.com/lyffseba/pingi/blob/main/docs/PILOT.md) |
| 60 fresh tasks, 2026-11-27 | Pilot 23/60, base 27/60, +3 / −7 | [FINDINGS.md](https://github.com/lyffseba/pingi/blob/main/docs/FINDINGS.md) |
| 10 disagreements at `high` | Both worse than their `none` scores on that slice | [high-check](https://github.com/lyffseba/pingi/blob/main/docs/high-check/README.md) |

pw3n asks a different question: on the original 20 tasks, what does base Qwen3.8 score under this same loop? The 2026-12-01 run scored 8/20. The record is [RESULTS.md](RESULTS.md). It is not a Terminal-Bench score, a SWE-bench score, or a comparison with `harness-hub/Qwen3.8-27B-pi-adapted` until those protocols are matched too.

## Who does which job

```text
instruction.md
    → River chat/completions (Qwen, thinking off)
    → tool call
    → Modal sandbox (pi tool)
    → tool result back to River
    → Harbor test.sh in the same sandbox
    → one jsonl row
```

River does not run the container. Modal does not host the weights. pi is the tool contract, not a second model.
