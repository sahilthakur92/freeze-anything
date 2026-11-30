# Step patterns

Keep each step to one action, its checks, and its return value.

## HTTP

```python
@wf.step("orders")
def orders(ctx):
    """Orders since a date."""
    import json, os, urllib.request
    req = urllib.request.Request(
        f"{BASE}/orders?since={ctx.inputs['since']}",
        headers={"Authorization": f"Bearer {os.environ[ctx.inputs['token_env']]}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        expect(r.status == 200, f"http {r.status}")
        body = json.load(r)
    expect(isinstance(body.get("orders"), list), "no orders list in response")
    return body["orders"]
```

Check the shape of the response, not just the status. For paging, loop until
the cursor is empty and put an upper limit on pages.

## CSV / Excel

Check the exact header. For Excel, only use openpyxl if the original run did,
and fix the sheet name and header row you saw.

## SQL

```python
@wf.step("claims")
def claims(ctx):
    """Last week's claims."""
    import sqlite3
    con = sqlite3.connect(ctx.inputs["db"])
    rows = con.execute(SQL, (ctx.inputs["start"], ctx.inputs["end"])).fetchall()
    expect(0 < len(rows) < 1_000_000, f"odd row count {len(rows)}")
    return rows
```

Always use bind parameters.

## Shell

```python
@wf.step("build")
def build(ctx):
    """npm build."""
    import subprocess
    p = subprocess.run(["npm", "run", "build"], capture_output=True, text=True, cwd=ctx.inputs["repo"])
    expect(p.returncode == 0, p.stderr[-500:])
    return p.stdout[-2000:]
```

Pass a list, not `shell=True`.

## Browser

Write a Playwright script with the selectors that worked in the session.
Prefer role or text selectors. Check the page is what you expect (heading,
url, row count) so a site change shows up as drift.

## Judgment

```python
@wf.step("triage", judgment=True)
def triage(ctx):
    """Ticket text is free-form, rules can't route it."""
    out = ctx.judge(
        f'Reply json {{"queue": one of {QUEUES}}}\n\n{ctx["ticket"]["body"]}',
        required_keys=("queue",),
        fallback=lambda: {"queue": "manual"},
    )
    expect(out["queue"] in QUEUES, f"unknown queue {out['queue']}")
    return out
```

Limit what the model can answer, check it, and fall back to a human.

## Side effects

`side_effect=True`, and make it safe to rerun where you can: check whether
the record, message or file already exists before creating it.
