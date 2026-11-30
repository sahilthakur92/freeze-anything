# Contributing

Most useful right now:

- Example workflows in `examples/<name>/` (workflow.py, FROZEN.md, small sample data). They should run offline as a dry run.
- More step patterns in `skills/freeze-anything/references/patterns.md`.
- A runtime in another language that behaves the same way (steps, expect, judgment, side effects, run logs, exit codes 0/2/3/4).

Please keep `freeze.py` standard library only, and run `python tests/test_freeze.py` before opening a PR.
