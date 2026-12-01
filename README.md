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

## Commands

```bash
make test
make smoke
PYTHONPATH=src python3 -m pw3n plan
```

`make smoke` is the local harness check. It does not call River or Modal. The live one-task smoke and the 20-task table both need keys, the Harbor cache, and a machine that will not sleep.
