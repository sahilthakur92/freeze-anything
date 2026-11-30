# weekly-sales-report

Frozen on 2026-11-30. Version 1.

Originally asked: "every monday read the sales export, total it by region, write a report and post it to the team channel"

## Run

    python workflow.py run -i csv=data/sales.csv
    python workflow.py run -i csv=data/sales.csv --live

## Inputs

| Input | Required | Default | What |
|---|---|---|---|
| csv | yes | | the weekly export |
| out | no | out/report.md | where the report goes |
| webhook_env | no | TEAM_WEBHOOK_URL | env var holding the channel webhook |

Env vars: `TEAM_WEBHOOK_URL` for live runs. `FREEZE_JUDGE_CMD` if you want a model to write the summary.

## Steps

| # | Step | Kind | Checks |
|---|---|---|---|
| 1 | load | code | file exists, header is date/region/rep/amount, not empty |
| 2 | totals | code | no negative amounts |
| 3 | top_rep | code | |
| 4 | summary | judgment | not empty, under 600 chars |
| 5 | write | code | |
| 6 | post | side effect | webhook set, 2xx |

Judgment steps: `summary`. Nicer with a model; without one it uses a template, so the run still needs zero model calls.

Side effects: `post` sends the report to the channel.

## Checked against the original run

Same totals as the original run: North 1,910.75, South 925.75, West 2,850.00, all 5,686.50.
Renamed the amount column on purpose: exited 3 at `load`.

## Open questions

- Never saw a week with no sales. Right now an empty export counts as drift.

## Changelog

- v1 (2026-11-30) first version
