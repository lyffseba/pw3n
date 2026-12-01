# Result

On 2026-12-01, base `Qwen/Qwen3.8-27B-FP8` solved **8/20** of the PINGI held-out tasks. Base Inkling solved **10/20**. The private `pingi-pilot` solved **11/20**.

Against the pilot that is **+1 newly solved / −4 lost**. Against base Inkling it is **+1 / −3**. No task row has an error. This is not a reason to train another adapter, and it is not averaged with the later 60-task check.

| Column | Solved | Host | Thinking |
|---|---|---|---|
| Base Inkling-2-Mini | 10/20 | Tinker sampling, 2026-11-22 | `none` |
| `pingi-pilot` | 11/20 | Tinker sampling, 2026-11-22 | `none` |
| `Qwen/Qwen3.8-27B-FP8` | 8/20 | River inference, 2026-12-01 | `reasoning_effort=none` |

The rows are [`results/qwen-none.jsonl`](results/qwen-none.jsonl). The reference hashes match [`data/reference/run.json`](../data/reference/run.json). The run record is [`results/run.json`](results/run.json).

## What was held fixed

Same 20 names as the [PINGI pilot manifest](https://github.com/lyffseba/pingi/blob/main/docs/pilot-results/heldout_tasks.json). Same `pi` tools: `read`, `bash`, `edit`, `write`. Same system prompt, including the words "You are PINGI", plus `<cwd>`. Temperature `0.0`. 4096 generation tokens. 25 turns. Harbor `tests/test.sh`, pass if `/logs/verifier/reward.txt` is at least `1`. Modal environment `pingi`. Concurrency 4.

River served `Qwen/Qwen3.8-27B-FP8` at `POST https://api.river.ai/v1/chat/completions`. Every request sent `reasoning_effort=none`. Omitting that field would have run River's default, `xhigh`, which is a different benchmark. This was inference, not training, and not Tinker.

## Where the losses are

| Slice | Base | Pilot | Qwen |
|---|---|---|---|
| `scale800-harbor`, repair an existing repository | 6/10 | 7/10 | 4/10 |
| `termgrade-train-harbor`, write a new tool from a contract | 4/10 | 4/10 | 4/10 |
| All 20 | 10/20 | 11/20 | 8/20 |

The whole deficit against both Inkling columns is in the repository-repair slice. The contract-writing slice is tied at 4/10. That is the opposite shape of the later 60-task finding, where the pilot's deficit was the contract-writing slice. Do not merge the two stories.

Ten Qwen tasks hit the 25-turn cap. One of those still passed: `task_01611_9224d2`. The grader ran after the cap, which is how that pass exists. Median turns were 25. Wall time per task was 64 to 552 seconds. One edit failed to apply. Trajectories were not saved, so the missed line inside a failing task is not named here.

## The five disagreements

| Task | Base | Pilot | Qwen | Qwen turns |
|---|---|---|---|---|
| `task_01773_7c283a` | fail | fail | pass | 11 |
| `life4__textdistance.c3aca916.combine_file__bbyj98tv` | fail | pass | fail | 25 |
| `mahmoud__glom.fb3c4e76.combine_file__22kf0vki` | pass | pass | fail | 25 |
| `life4__textdistance.c3aca916.combine_module__qalqa7jl` | pass | pass | fail | 25 |
| `task_12173_7a5616` | pass | pass | fail | 8 |

`task_01773_7c283a` is the only task Qwen solved that neither Inkling column solved. `life4__textdistance.c3aca916.combine_file__bbyj98tv` is the only task the pilot had gained over base Inkling. Qwen missed it, at the turn cap, with no edits. `task_12173_7a5616` is the other kind of miss: both Inkling columns passed, and Qwen stopped at turn 8 without an edit.

## All 20

`1` is a pass. Order is the held-out manifest.

| Task | Source | Base | Pilot | Qwen | Turns | Tools |
|---|---|---|---|---|---|---|
| `life4__textdistance.c3aca916.combine_file__bbyj98tv` | scale800 | 0 | 1 | 0 | 25 | 25 |
| `task_00306_9b93c1` | termgrade | 0 | 0 | 0 | 25 | 25 |
| `mahmoud__glom.fb3c4e76.combine_file__22kf0vki` | scale800 | 1 | 1 | 0 | 25 | 25 |
| `task_01773_7c283a` | termgrade | 0 | 0 | 1 | 11 | 10 |
| `life4__textdistance.c3aca916.combine_module__qalqa7jl` | scale800 | 1 | 1 | 0 | 25 | 25 |
| `task_01506_b50d8e` | termgrade | 0 | 0 | 0 | 25 | 25 |
| `marshmallow-code__marshmallow.9716fc62.combine_module__dp2codi1` | scale800 | 1 | 1 | 1 | 10 | 11 |
| `task_01775_d1e5c9` | termgrade | 1 | 1 | 1 | 9 | 9 |
| `mahmoud__glom.fb3c4e76.func_basic__45wk4nw1` | scale800 | 1 | 1 | 1 | 9 | 8 |
| `task_01611_9224d2` | termgrade | 1 | 1 | 1 | 25 | 25 |
| `lepture__mistune.bf54ef67.combine_file__5hjze0in` | scale800 | 0 | 0 | 0 | 25 | 25 |
| `task_02724_1eafb5` | termgrade | 0 | 0 | 0 | 25 | 25 |
| `marshmallow-code__marshmallow.9716fc62.combine_module__ss70fuvj` | scale800 | 0 | 0 | 0 | 8 | 7 |
| `task_12173_7a5616` | termgrade | 1 | 1 | 0 | 8 | 7 |
| `marshmallow-code__apispec.8b421526.combine_file__3ju0wa8a` | scale800 | 0 | 0 | 0 | 25 | 25 |
| `task_07721_727fe7` | termgrade | 1 | 1 | 1 | 11 | 10 |
| `Masterminds__squirrel.1ded5784.func_pm_op_change__sdfcg12h` | scale800 | 1 | 1 | 1 | 8 | 7 |
| `task_01996_353c25` | termgrade | 0 | 0 | 0 | 25 | 25 |
| `Suor__funcy.207a7810.combine_file__5c2gq3ju` | scale800 | 1 | 1 | 1 | 12 | 11 |
| `task_00513_7d03b3` | termgrade | 0 | 0 | 0 | 10 | 9 |

## What this check does not show

- It does not show that thinking was off inside each of the 20 replies. The client always sends `reasoning_effort=none`. A separate one-call probe after the run returned `reasoning_tokens=0` and no reasoning text. Per-task usage was not saved.
- It does not use Tinker's renderer. The tool names, limits, prompt, and Harbor grader match. The token path is River chat completions. That is the comparison that was missing, not a claim that the bytes on the wire match Tinker.
- The served checkpoint is the FP8 River model, not an unquantized local `Qwen/Qwen3.8-27B`.
- `shaped_reward` in these rows equals `correctness`. The published Inkling rows use a training-shaped reward that can differ from the pass bit. Compare `passed` only.
- River returned HTTP 429 during the run. Those calls were retried. No finished row has an error. The recorded client used a 180-second timeout and a 5-second backoff. Honoring `Retry-After` was added after this table and does not change it. One Modal log line said an exec status could not be retrieved and would be retried. It is not tied to a task name, and no row records an error.
- It is not Terminal-Bench, SWE-bench, or a comparison with `harness-hub/Qwen3.8-27B-pi-adapted`.
- It is not the 60-task check, and not the 10-task `high` rerun. Do not average 8/20 with 23/60 or 27/60.
