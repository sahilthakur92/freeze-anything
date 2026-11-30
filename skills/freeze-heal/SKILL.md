---
name: freeze-heal
description: Fix a freeze-anything workflow after it failed with exit code 3 (drift), changing only the broken step, then re-check it and bump the version. Use when a workflow run fails, .freeze/drift.json exists, or the user says the workflow broke.
---

# freeze-heal

A failed check means something changed. First decide whether the workflow
should change at all.

1. Read `.freeze/drift.json`: which step, the error, whether a check failed
   (`check_failed: true`) or something crashed, the inputs, and what the
   earlier steps returned. Read that step in workflow.py and the steps it uses.
2. Rerun up to that step: `python workflow.py run -i ... --only <step>`.
   If it passes now, it was a blip (network, rate limit). Say so and stop.
3. Work out the cause before editing anything:
   - Upstream format changed (field or column renamed, API response
     reshaped, page selector moved): fix the step.
   - Environment (missing env var, expired token, moved path): tell the user.
     No code change.
   - Bad inputs: fix the inputs. No code change.
   - The data really is wrong (negative amounts, empty export, totals don't
     add up): don't touch it. The check did its job. Tell the user.
   - The user wants something different now: that's a new run plus
     freeze-anything again, not a heal.
4. If it's a format change, change only that step, or the constant it checks.
   Don't remove or loosen a check unless the user agrees after you've
   explained what it guards against. If the expected value really changed,
   update it and keep the check. Keep step names and order.
5. Run the whole workflow as a dry run. It has to exit 0.
6. Bump `version` in `Workflow(...)` and add a line to the changelog in FROZEN.md:
   `vN (date): <step> fixed, <what changed upstream>`.
7. Tell the user in two or three lines. If you didn't fix it because it's
   their data or their environment, lead with that.
