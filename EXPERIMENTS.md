# pw3n experiment log

pw3n and the PINGI runs it compares against, oldest first. **The checks are separate. Do not average them.**
Settings live in [configs/eval.v1.json](configs/eval.v1.json). PINGI details: [lyffseba/pingi EXPERIMENTS.md](https://github.com/lyffseba/pingi/blob/main/EXPERIMENTS.md).

| ID | Date | Model | Backend | Settings | Manifest | Score | Cost | Decision |
|---|---|---|---|---|---|---|---|---|
| `pingi-smoke` | 2026-11-21 | Inkling-2-Mini, LoRA r32 | Tinker RL + local Docker | 3 steps, thinking `none` | Terminal-Bench 2.0 | infrastructure only | ~$0.25 estimate | Not a benchmark. |
| `pilot-train` | 2026-11-21 | Inkling-2-Mini, LoRA r32 | Tinker RL + Modal | 20 batches, thinking `none`, lr 1e-5 | scale800 + termgrade training mix | completed | $18.73 Tinker, excl. Modal | Checkpoint private. |
| `eval-20` | 2026-11-22 | pilot vs base Inkling-2-Mini | Tinker sampling + Modal | thinking `none`, temperature 0.0, 25 turns, 4096 tokens | PINGI 20-task manifest | pilot 11/20, base 10/20 | not recorded separately | Reference columns for pw3n. |
| `eval-60` | 2026-11-27 | pilot vs base Inkling-2-Mini | Tinker sampling + Modal | thinking `none`, temperature 0.0, 25 turns, 4096 tokens | 60 fresh tasks | pilot 23/60, base 27/60 | not recorded separately | Do not scale the pilot. |
| `high-check` | 2026-11-28 | pilot vs base Inkling-2-Mini | Tinker sampling + Modal | thinking `high`, 8192 tokens | 10 disagreements from `eval-60` | 1/10 vs 0/10 (at `none`: 3/10 vs 7/10) | $0.35 Tinker | Not a held-out score. |
| `pw3n-qwen-20` | 2026-12-01 | Qwen3.8-27B-FP8 (base) | River inference + Modal | `reasoning_effort=none`, temperature 0.0, 25 turns, 4096 tokens, concurrency 4 | [data/heldout_tasks.json](data/heldout_tasks.json), same 20 as `eval-20` | Qwen **8/20**, base 10/20, pilot 11/20 | River + Modal, not recorded | Do not train a Qwen adapter from this table. [docs/RESULTS.md](docs/RESULTS.md) |

## Known gaps

- The recorded rows did not save trajectories or per-task token usage. Future runs save trajectories by default.
- 10 of 20 Qwen tasks hit the 25-turn cap.
- Qwen was not run on the 60-task set.
