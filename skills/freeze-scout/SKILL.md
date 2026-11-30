---
name: freeze-scout
description: Look through what the user keeps asking agents to do and rank which tasks are worth freezing, with rough savings. Use when the user asks what to automate, where their tokens go, or how to cut agent costs.
---

# freeze-scout

A lot of agent spend is the same job done again with different dates.

## Sources

Only look where the user points you or agrees to:
- agent session logs (e.g. Claude Code transcripts in `~/.claude/projects/`),
- shell history, cron files, CI jobs, scripts folders,
- or just ask them to list the things they do every week. Often the best source.

Don't quote private transcripts beyond what the summary needs.

## How

1. Pull out the requests, with dates, and tokens or time if the logs have them.
2. Group the ones that are the same job with different values. The values
   that change become inputs.
3. For each group estimate: runs per month, cost per run, how much of it is
   mechanical vs real judgment, and how stable the sources are.
4. Rank by runs/month x cost/run x mechanical share. Push unstable ones down.
   Things with side effects or sensitive data go up, not down: a checked,
   dry-run-by-default script is safer than improvising each time.

## Output

A short table: task, runs/month, cost/run, % mechanical, monthly saving,
and do it now / after one more clean run / leave it to the agent. Then offer
to run freeze-anything on the top one the next time they do it.
