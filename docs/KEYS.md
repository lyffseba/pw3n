# Keys

Put these in `pw3n/.env`. That file is gitignored. Do not paste them into chat, a commit, or a Space.

The first live run needs the three required keys plus the Harbor cache. Tinker is not used. PINGI was the Tinker run. pw3n calls River for the model and Modal for the sandbox.

## Required

| Key | Where to create it |
|---|---|
| `RIVER_API_KEY` | https://console.river.ai/keys |
| `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` | https://modal.com/settings — create a token, or run `modal setup` after the CLI is installed |

River billing, so the inference call is not rejected: https://console.river.ai

Modal usage for this workspace: https://modal.com/settings/lyffseba/usage

## Needed to download the tasks

The 20 task names are already in the repo. The task files are not. Download them before the run:

```sh
hf download harness-hub/scale800-harbor --repo-type dataset \
  --local-dir ~/.cache/harbor/tasks/harness-hub__scale800-harbor
hf download harness-hub/termgrade-train-harbor --repo-type dataset \
  --local-dir ~/.cache/harbor/tasks/harness-hub__termgrade-train-harbor
```

| Key | Where |
|---|---|
| `HF_TOKEN` | https://huggingface.co/settings/tokens |

A read token is enough for the datasets. A write token is only needed to sync the xai Space. The Space is https://huggingface.co/spaces/lyffseba/xai. The public continuation notes are in the pw3n README. The xai GitHub repository is private.

## Not required for this run

| Key | Why it is not this run |
|---|---|
| `TINKER_API_KEY` | PINGI used Tinker. pw3n does not. Console: https://tinker-console.thinkingmachines.ai |

## Check without printing secrets

```sh
cd pw3n
PYTHONPATH=src .venv/bin/python -m pw3n doctor
```
