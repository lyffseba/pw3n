# pw3n

The missing Qwen column for the PINGI bench.

PINGI trained Inkling-2-Mini before anyone scored base `Qwen/Qwen3.8-27B` on the same tasks. pw3n is that comparison. It does not train a model and it does not release weights.

| | |
|---|---|
| Result | [docs/RESULTS.md](docs/RESULTS.md) |
| Protocol | [docs/PROTOCOL.md](docs/PROTOCOL.md) |
| River, Modal, and pi | [docs/RIVER.md](docs/RIVER.md) |
| Smoke | [docs/SMOKE.md](docs/SMOKE.md) |
| Keys | [docs/KEYS.md](docs/KEYS.md) |
| PINGI record | [FINDINGS.md](https://github.com/lyffseba/pingi/blob/main/docs/FINDINGS.md) |
| Research notes | [lyffseba/xai](https://github.com/lyffseba/xai) |
| Experiment log | [EXPERIMENTS.md](EXPERIMENTS.md) |
| Settings | [configs/eval.v1.json](configs/eval.v1.json) |

## What is held fixed

Same 20 held-out Harbor tasks. Same `pi` tools: `read`, `bash`, `edit`, `write`. Thinking off, temperature `0`, 25 turns, 4096 generation tokens. Modal runs `test.sh`. River only answers the model call, at inference prices, with `reasoning_effort=none`.

If that field is omitted, River runs Qwen3.8 at `xhigh`. That would not be this benchmark.

## What PINGI already measured

Do not average these.

| Check | Result |
|---|---|
| 20-task paired eval | Pilot 11/20, base Inkling 10/20, +1 / −0 |
| 60 fresh tasks | Pilot 23/60, base 27/60, +3 / −7 |
| 10 disagreements at `high` | Both worse than their `none` scores on that slice |

pw3n adds Qwen on the original 20. The live run on 2026-12-01 scored 8/20. Base Inkling scored 10/20. The pilot scored 11/20. Against the pilot that is +1 / −4. The full table is [docs/RESULTS.md](docs/RESULTS.md).

## Tests

Tests: `make test` or `PYTHONPATH=src python3 -m pytest -q tests` (no River or Modal calls). Runs now save each task's full message list to `artifacts/evals/trajectories/<index>-<task>-<hash>.json` by default; see [EXPERIMENTS.md](EXPERIMENTS.md).

## Continue on another machine

The 20-task table is already recorded. Cloning this repo is enough to read it. Do not run `pw3n run` again unless a new paid table is intended: that command spends River and Modal money and overwrites `artifacts/evals/qwen-none.jsonl`. The committed rows are [docs/results/qwen-none.jsonl](docs/results/qwen-none.jsonl).

No API key belongs in this file. Put keys only in `pw3n/.env`, which is gitignored. Create new keys on the new machine. Do not copy them into chat or a commit.

```bash
git clone https://github.com/lyffseba/pw3n
cd pw3n
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# fill RIVER_API_KEY, MODAL_TOKEN_ID, MODAL_TOKEN_SECRET, HF_TOKEN
PYTHONPATH=src .venv/bin/python -m pw3n doctor
PYTHONPATH=src .venv/bin/python -m pw3n plan
```

`requirements.txt` is `modal>=1.7` and `huggingface_hub>=0.20`. The pi CLI is not installed and is not the runtime. pw3n implements the pi tool contract itself.

### River inference call

This is `POST https://api.river.ai/v1/chat/completions`. It is not the training API and not Tinker. Docs: [inference](https://docs.river.ai/guides/inference.md), [controls](https://docs.river.ai/guides/inference-controls.md), [tools](https://docs.river.ai/guides/inference-tools.md), [limits](https://docs.river.ai/guides/inference-limits.md). Keys: https://console.river.ai/keys. Billing: https://console.river.ai.

```bash
curl https://api.river.ai/v1/chat/completions \
  -H "Authorization: Bearer $RIVER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen3.8-27B-FP8",
    "messages": [{"role": "user", "content": "Reply with the single word ok."}],
    "temperature": 0,
    "max_tokens": 32,
    "reasoning_effort": "none"
  }'
```

`GET https://api.river.ai/v1/models` lists what the key can see. The eval model id is exactly `Qwen/Qwen3.8-27B-FP8`. Context is 262,144 tokens. Maximum output is 262,143. This run caps generation at 4,096.

Every eval request sends these fields. Omitting `reasoning_effort` is not the same benchmark: River's default for this model is `xhigh`.

| Field | Value |
|---|---|
| `model` | `Qwen/Qwen3.8-27B-FP8` |
| `temperature` | `0.0` |
| `max_tokens` | `4096` |
| `reasoning_effort` | `none` |
| `tool_choice` | `auto` |
| `tools` | `read`, `bash`, `edit`, `write` |
| Client timeout | 600 seconds |
| On HTTP 429 or 503 | Read `Retry-After`. Otherwise wait 5s, then 10, 20, 40, 60. Stop after 8 attempts. Do not replay a tool that already ran. |

A successful reply is `choices[0].message`. If `tool_calls` is empty, the turn ends. If not, pw3n runs each call in the Modal sandbox and appends one tool result:

```json
{"role": "tool", "tool_call_id": "<id from tool_calls>", "content": "<tool text>"}
```

The next request resends the whole message list and the same tools. Thinking-off is confirmed only when `usage.completion_tokens_details.reasoning_tokens` is `0`. The 20-task rows did not save that field. A separate probe after the run returned `0`.

### Tools sent on this run

These four functions are the whole tool list. Names and edit rules match the PINGI eval. The application executes them. River does not.

| Tool | Required arguments | What pw3n does |
|---|---|---|
| `read` | `path` | Read a sandbox file. Optional `offset` and `limit`, 1-based line numbers. Truncates at 500 lines or 24 KiB. |
| `bash` | `command` | `bash -lc` in the task workdir. Optional `timeout`, otherwise 120 seconds. Truncates at 400 lines or 16 KiB. |
| `edit` | `path`, `edits` | Each edit is `oldText` and `newText`. `oldText` must match the file exactly, once, and edits in one call must not overlap. |
| `write` | `path`, `content` | Create or overwrite a file. Parent directories are created. |

The system prompt is the PINGI prompt, including the words "You are PINGI", plus a `<cwd>` block. It is in `src/pw3n/protocol.py`. Do not change it to chase a score.

### Modal and the task files

River does not run the container. Modal does, in environment `pingi`, app `pw3n`. Environment `main` killed PINGI sandboxes before exec. Set `PW3N_MODAL_ENVIRONMENT=pingi` if the default is not already that. Tokens: https://modal.com/settings. Usage: https://modal.com/settings/lyffseba/usage.

The 20 names are in `data/heldout_tasks.json`. The files are not in git. Download only those task directories, not the whole snapshot if Hugging Face returns 429:

```bash
# after HF_TOKEN is in the environment
hf download harness-hub/scale800-harbor --repo-type dataset \
  --local-dir ~/.cache/harbor/tasks/harness-hub__scale800-harbor
hf download harness-hub/termgrade-train-harbor --repo-type dataset \
  --local-dir ~/.cache/harbor/tasks/harness-hub__termgrade-train-harbor
```

Pass if `/logs/verifier/reward.txt` is at least `1` after `tests/test.sh`. 25 turns. Concurrency 4. Sandbox timeout 2400 seconds. Command timeout 120. Grader timeout 300.

```bash
PYTHONPATH=src .venv/bin/python -m pw3n run
PYTHONPATH=src .venv/bin/python -m pw3n compare --results docs/results/qwen-none.jsonl
```

`make test` and `make smoke` do not call River or Modal. `make smoke` is an in-memory fixture, not the 8/20 score.
