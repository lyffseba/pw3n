# pwendi

The PINGI held-out benchmark, scored on base `Qwen/Qwen3.8-27B` instead of Inkling.

Same 20 tasks. Same `pi` tools (`read`, `bash`, `edit`, `write`). Same thinking-off, temperature `0`, 25-turn cap. Modal runs the Harbor container. River only answers the model call.

Published reference, already measured: base Inkling **10/20**, `pingi-pilot` **11/20**, one new solve, none lost. pwendi adds the Qwen column. It does not retrain either model.

## Why River, and why not only River

River hosts Qwen and speaks tool calls. It does not run `test.sh`. Modal does. See [docs/RIVER.md](docs/RIVER.md).

Send `reasoning_effort=none`. If that field is omitted, River runs this model at `xhigh`, which is a different benchmark and a larger bill.

## Commands

```bash
make test
PYTHONPATH=src python3 -m pwendi plan
PYTHONPATH=src python3 -m pwendi doctor
```

`plan` and `doctor` do not call River or Modal. The paid run is `pwendi.runner.run_all` after the keys and the Harbor cache are present, on a machine that will not sleep.
