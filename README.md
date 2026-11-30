# Freeze Anything

![test](https://github.com/sahilthakur92/freeze-anything/actions/workflows/test.yml/badge.svg)

Let your agent do it once. Then freeze it and run it forever, with no tokens.

I kept asking Claude Code to do the same jobs every week: pull an export, crunch
it, write a report, post it. Every time it worked the whole thing out again from
scratch. Same tokens, same wait, and not always the same answer.

Freeze Anything is a small set of agent skills that fixes that. After the agent
gets a task right once, you say "freeze this" and it writes the steps that
worked into a plain `workflow.py`. From then on you run the file. No model, no
tokens, same result every time. If something upstream changes, the file stops
with a clear error and the agent fixes just that step.

It isn't tied to one kind of task. Reports, data pulls, API syncs, file
processing, ops checks, ticket or email routing: if an agent did it right once
and you'll need it again, you can freeze it. Parts that need real judgment
(summarising text, classifying an email) stay as marked model steps, and
everything else becomes code.

Works with Claude Code, Codex, Cursor, Gemini CLI, or anything else that reads `SKILL.md` skills.

## Install

```bash
npx skills add sahilthakur92/freeze-anything
```

Or copy the folders in `skills/` into your agent's skills directory
(for Claude Code that's `~/.claude/skills/` or `.claude/skills/` in your project).

## How it goes

```
you:    pull last week's sales export, total by region, write the report, post it to the channel
agent:  (does it)
you:    freeze this
agent:  wrote weekly-sales-report/workflow.py
        6 steps: 4 code, 1 judgment, 1 side effect
        matches the original output, and exits 3 when I break the input on purpose
```

Every Monday after that:

```
$ python workflow.py run -i csv=exports/sales.csv --live
  ok load
  ok totals
  ok top_rep
  ok summary
  ok write
  ok post
OK weekly-sales-report v1 in 0.4s, model calls: 0
```

## The skills

| Skill | When | What it does |
|---|---|---|
| `freeze-anything` | "freeze this", "make this repeatable" | Writes the task you just did as `workflow.py` + `FROZEN.md` and checks it matches the original run |
| `freeze-run` | "run the weekly report" | Runs the file, dry run first, reads the result |
| `freeze-heal` | a run exits with code 3 | Works out what changed and fixes only that step |
| `freeze-scout` | "what should I automate?" | Finds jobs you keep redoing and ranks them by how much they'd save |

## What a workflow looks like

```python
@wf.step("load")
def load(ctx):
    """Read the export and check the header."""
    ...
    expect(set(reader.fieldnames) == COLUMNS, f"header changed: {reader.fieldnames}")

@wf.step("summary", judgment=True)      # the only place a model can be called
def summary(ctx):
    return ctx.judge(prompt, fallback=template)

@wf.step("post", side_effect=True)      # skipped unless you pass --live
def post(ctx):
    ...
```

Full example in [examples/weekly-sales-report](examples/weekly-sales-report):

```bash
cd examples/weekly-sales-report
python workflow.py steps
python workflow.py run -i csv=data/sales.csv
```

## A few rules it sticks to

- Only steps that actually happened in a run that actually worked. Anything it isn't sure about goes in an "open questions" list instead of being made up.
- Plain code by default. A model is only used at steps marked `judgment=True`, and those can have a fallback.
- Every step checks what was true the first time (headers, status codes, counts, totals). When that stops being true you get exit code 3 and `.freeze/drift.json`, not a wrong report.
- Anything that posts, sends, deletes or pays is skipped unless you pass `--live`.
- Secrets come from env vars, never the file.
- Each run leaves a log in `.freeze/runs/`.
- The runtime is one file (`freeze.py`), standard library only. It gets copied next to each workflow, so you don't need Freeze Anything installed to run one.

| Exit | Meaning |
|---|---|
| 0 | ok |
| 2 | bad or missing input |
| 3 | drift, use `freeze-heal` |
| 4 | a judgment step needs `FREEZE_JUDGE_CMD` (e.g. `claude -p`) |

## Tests

```bash
python tests/test_freeze.py
```

## Next

- TypeScript runtime
- Playwright helpers for browser steps
- scout support for Codex / Cursor / Gemini logs
- a savings summary across runs
- a proper benchmark: same task 100 times, agent vs workflow

PRs welcome, especially real example workflows and step patterns. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
