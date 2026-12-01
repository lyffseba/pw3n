# Smoke

Two different checks. Do not mix them.

## 1. Local harness smoke — ran

Date: 2026-12-01. Command: `PYTHONPATH=src python3 -m pwendi.smoke`.

This ran the `write` tool and the Harbor grade path against an in-memory sandbox. The fixture task was "write `hello` to `hello.txt`". The grader returned reward `1`. No River request was sent. No Modal sandbox was created. This is not a Qwen score.

Record: [smoke-results/local.json](smoke-results/local.json).

## 2. Live Qwen smoke — not run

A live smoke is one Harbor task, not the 20-task table. It needs:

- `RIVER_API_KEY`
- `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET`
- both Harbor datasets already in `~/.cache/harbor/tasks/`
- a machine that will not sleep

None of those credentials or the Harbor cache were present on the machine that published this record. No live score is invented here.

When they are present, the live check is still not the full benchmark. Run one task, confirm River returns a tool call with `reasoning_effort=none`, confirm Modal executes it, then stop. The 20-task table is a separate paid run.
