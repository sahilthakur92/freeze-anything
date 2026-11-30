---
name: freeze-run
description: Run an existing freeze-anything workflow (a folder with workflow.py, freeze.py and FROZEN.md) and handle the result. Use when the user asks to run or rerun a workflow they already froze, e.g. "run the weekly report".
---

# freeze-run

Don't redo the task yourself. Run the file.

1. Find the folder and read FROZEN.md for inputs, env vars and side effects.
2. Use the inputs the user gave. Only ask for required ones that are missing.
   Check the env vars are set. Never ask for a secret in chat.
3. Do a dry run unless the user asked for a live one:
   `python workflow.py run -i key=value`
4. Run with `--live` only if the user asked for the side effects, or after
   they've seen the dry run and said go.
5. Exit code:
   - 0: report it in a line or two (main output, time, model calls).
   - 2: input problem. Fix the inputs and rerun.
   - 3: drift. Don't patch it here. Use freeze-heal.
   - 4: a judgment step has no model. Set `FREEZE_JUDGE_CMD` (e.g. `claude -p`) or tell the user.
6. Each run writes a log to `.freeze/runs/`. Point to it if the user wants to
   see what ran.

To run it on a schedule, schedule the command itself (cron, CI, whatever the
user already has). Alert on any non-zero exit.
