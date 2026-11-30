---
name: freeze-anything
description: Turn a task you just finished successfully into a workflow.py that reruns it with plain code and no model calls, except at a few marked judgment steps. Use when the user says "freeze this", "make this repeatable", "turn this into a script", or the task is clearly something they will run again.
---

# freeze-anything

The task already worked once. Write down what worked as code so the next run
doesn't need you.

Output: a folder with `workflow.py`, a copy of `freeze.py` and a `FROZEN.md`.

## Rules

- Only do this for a run that actually succeeded and that you checked. If it
  didn't, say so and stop.
- Don't add steps that didn't happen in this session. If something seems
  missing, put it under "Open questions" in FROZEN.md.
- Default to code. Only mark a step `judgment=True` when it needs to understand
  free text or images (summaries, classifying emails, reading screenshots).
  Parsing, filtering, maths, formatting, API calls and file work are code.
- Every step checks what you saw in the real run with `expect(...)`: headers,
  status codes, counts, totals that add up, files that exist.
- Anything that sends, posts, deletes, pays or touches production gets
  `side_effect=True`. Those steps only run with `--live`.
- No secrets in the file. Read them from env vars named in `inputs`.

## Steps

1. List what you actually did that led to the result, in order. Leave out
   dead ends and retries. Note the real values you saw (column names,
   response shape, counts).
2. Mark each action as code, judgment, or human (a login, an approval, a 2FA
   code). Human actions go in FROZEN.md as prerequisites.
3. Replace the one-off values (dates, paths, ids, recipients) with inputs.
   An input with default `None` is required.
4. Make the folder and copy the runtime in:
   `cp <skill dir>/scripts/freeze.py <workflow dir>/`
   Then write `workflow.py`. Start from `templates/workflow.py`. One
   `@wf.step` per action, a one-line docstring each, later steps read earlier
   ones with `ctx["step_name"]`. Judgment steps use `ctx.judge(...)` and get
   a `fallback` whenever one makes sense. Standard library only, unless the
   original run already used a package (then add `requirements.txt`).
   `references/patterns.md` has examples for http, csv, sql, shell, browser
   and judgment steps.
5. Run it with the original inputs and compare the output with what the
   session produced. It should match, or differ only in ways you can name
   (timestamps, ordering). If it doesn't match, fix the code, not the checks.
   Then break something on purpose (wrong path, say) and confirm it exits 3
   and writes `.freeze/drift.json`.
6. Fill in FROZEN.md from `templates/FROZEN.md`.
7. Tell the user where it is, how to run it, how many steps are code vs
   judgment, which steps need `--live`, and roughly what it saves per run.
   If it's a recurring job, suggest putting the command on a schedule.

## Exit codes

0 ok, 2 bad input, 3 drift (use freeze-heal), 4 judgment step needs `FREEZE_JUDGE_CMD`.

## Don't use it when

- It was a one-off, or every run genuinely needs fresh thinking.
- The run only worked by luck you can't check for (flaky page, fuzzy match).
  Say what would need to change first.
- It touches regulated data and the user hasn't said where it will run.
