# Smoke

Two different checks. Do not mix them.

## 1. Local harness smoke — ran

Date: 2026-12-01. Command: `PYTHONPATH=src python3 -m pw3n.smoke`.

This ran the `write` tool and the Harbor grade path against an in-memory sandbox. The fixture task was "write `hello` to `hello.txt`". The grader returned reward `1`. No River request was sent. No Modal sandbox was created. This is not a Qwen score.

Record: [smoke-results/local.json](smoke-results/local.json).

## 2. Live 20-task run — ran

Date: 2026-12-01, about 14:23–14:32 +0100. Qwen solved 8/20. The score, the disagreements, and the caveats are in [RESULTS.md](RESULTS.md). This is not the local smoke above.

A separate probe after that run, not one of the 20 tasks, sent `reasoning_effort=none` and got `reasoning_tokens=0`.
