# Where River fits

River does not replace Modal, and it does not replace pi.

| Piece | Who | What it does in pwendi |
|---|---|---|
| Tool contract | [pi](https://docs.pi.dev/latest) | `read`, `bash`, `edit`, `write`. Same names, same exact-edit rule, same system prompt as the PINGI eval. |
| Computer | [Modal sandboxes](https://modal.com/docs/guide/sandboxes) | One container per Harbor task. `test.sh` runs there. An exec whose status cannot be read is terminated after the deadline. |
| Model | [River inference](https://docs.river.ai/guides/inference.md) | `Qwen/Qwen3.8-27B-FP8` at `https://api.river.ai/v1/chat/completions`. |

The call is inference, not training. River's default for this model is reasoning `xhigh`. pwendi sends `reasoning_effort=none`, temperature `0`, and 4096 max tokens, matching the PINGI eval's thinking-off setting. Tool calls come back in the assistant message. This process runs them in the Modal sandbox and sends the tool result back to River. River's own docs say the application executes tools. That application is pwendi.

## What River is not doing

- It is not hosting the Harbor image. That is Modal, in environment `pingi`, app `pwendi`.
- It is not the pi CLI. We use pi's tool contract, not a second agent runtime with a different prompt.
- It is not a training run. River sampling for this model is about $1.80 / $5.50 per million tokens. Inference is about $0.10 / $2.00. Training is about $4.10. Using the training API to answer "how does base Qwen score?" would repeat the PINGI cost mistake.

## When River training would help

After this table exists. If Qwen is clearly ahead of `pingi-pilot`'s 11/20, a later LoRA belongs on River because the weights can leave with you. The environment would still be this Modal loop. River's RL library can call it. That is a different budget, and it is not this command.
