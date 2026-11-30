# Weekly sales report: total the export by region, write a markdown
# report, post it to the team channel.
#
#   python workflow.py run -i csv=data/sales.csv
#   python workflow.py run -i csv=data/sales.csv --live    # also posts

import csv
import json
import os
import urllib.request
from collections import defaultdict
from pathlib import Path

from freeze import Workflow, expect

wf = Workflow(
    "weekly-sales-report",
    version="1",
    description="Total a sales csv by region and publish a markdown report.",
    inputs={"csv": None, "out": "out/report.md", "webhook_env": "TEAM_WEBHOOK_URL"},
)

COLUMNS = {"date", "region", "rep", "amount"}


@wf.step("load")
def load(ctx):
    """Read the export and check the header."""
    path = Path(ctx.inputs["csv"])
    expect(path.exists(), f"no such file: {path}")
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        expect(set(reader.fieldnames or []) == COLUMNS, f"header changed: {reader.fieldnames}")
        rows = list(reader)
    expect(rows, "export is empty")
    return rows


@wf.step("totals")
def totals(ctx):
    """Sum amount per region."""
    by_region = defaultdict(float)
    for r in ctx["load"]:
        amt = float(r["amount"])
        expect(amt >= 0, f"negative amount for {r['rep']}: {amt}")
        by_region[r["region"]] += amt
    return {
        "by_region": {k: round(v, 2) for k, v in sorted(by_region.items())},
        "total": round(sum(by_region.values()), 2),
    }


@wf.step("top_rep")
def top_rep(ctx):
    """Rep with the highest total for the week."""
    per_rep = defaultdict(float)
    for r in ctx["load"]:
        per_rep[r["rep"]] += float(r["amount"])
    name, amt = max(per_rep.items(), key=lambda kv: kv[1])
    return {"rep": name, "amount": round(amt, 2)}


@wf.step("summary", judgment=True)
def summary(ctx):
    """Two sentence summary. Uses a model if configured, otherwise a template."""
    t, top = ctx["totals"], ctx["top_rep"]
    best = max(t["by_region"].items(), key=lambda kv: kv[1])

    def template():
        return (f"Total sales were {t['total']:,.2f}, led by {best[0]} at {best[1]:,.2f}. "
                f"Top rep this week: {top['rep']} ({top['amount']:,.2f}).")

    text = ctx.judge(
        f"Two plain sentences summarising this week's sales for the team. Data: {t}. Top rep: {top}.",
        fallback=template,
    )
    expect(0 < len(text) < 600, "summary empty or too long")
    return text


@wf.step("write")
def write(ctx):
    """Write the markdown report."""
    t = ctx["totals"]
    lines = ["# Weekly sales report", "", ctx["summary"], "", "| Region | Total |", "|---|---:|"]
    lines += [f"| {k} | {v:,.2f} |" for k, v in t["by_region"].items()]
    lines += [f"| **All** | **{t['total']:,.2f}** |", ""]
    out = Path(ctx.inputs["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    return str(out)


@wf.step("post", side_effect=True)
def post(ctx):
    """Post the report to the team webhook."""
    url = os.environ.get(ctx.inputs["webhook_env"])
    expect(url, f"{ctx.inputs['webhook_env']} is not set")
    body = json.dumps({"text": Path(ctx["write"]).read_text()}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        expect(200 <= resp.status < 300, f"webhook returned {resp.status}")
    return "posted"


if __name__ == "__main__":
    raise SystemExit(wf.main())
