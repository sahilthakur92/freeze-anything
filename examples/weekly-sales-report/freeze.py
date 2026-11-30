"""
freeze.py - tiny runtime for freeze-anything workflows.

Drop this file next to a workflow.py. Python 3.9+, no dependencies.

Exit codes:
    0  ok
    2  bad input
    3  drift (a step or check failed, details in .freeze/drift.json)
    4  a judgment step needs FREEZE_JUDGE_CMD
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

__version__ = "0.1.0"

EXIT_OK, EXIT_USAGE, EXIT_DRIFT, EXIT_NEEDS_JUDGE = 0, 2, 3, 4


class Drift(Exception):
    pass


class NeedsJudgment(Exception):
    pass


def expect(cond: Any, msg: str) -> None:
    if not cond:
        raise Drift(msg)


@dataclass
class _Step:
    name: str
    fn: Callable
    judgment: bool = False
    side_effect: bool = False
    doc: str = ""


@dataclass
class Context:
    inputs: dict
    results: dict = field(default_factory=dict)
    live: bool = False
    workdir: Path = field(default_factory=Path.cwd)
    judge_calls: int = 0

    def __getitem__(self, key: str) -> Any:
        return self.results[key]

    def judge(self, prompt: str, *, required_keys: tuple = (), fallback: Optional[Callable] = None) -> Any:
        # FREEZE_JUDGE_CMD gets the prompt on stdin, e.g. "claude -p"
        cmd = os.environ.get("FREEZE_JUDGE_CMD")
        if not cmd:
            if fallback is not None:
                return fallback()
            raise NeedsJudgment("set FREEZE_JUDGE_CMD or give this step a fallback")
        self.judge_calls += 1
        p = subprocess.run(shlex.split(cmd), input=prompt, capture_output=True, text=True, timeout=600)
        expect(p.returncode == 0, f"judge command failed: {p.stderr.strip()[:300]}")
        out = p.stdout.strip()
        if not required_keys:
            return out
        try:
            data = json.loads(out[out.find("{"): out.rfind("}") + 1])
        except ValueError as e:
            raise Drift(f"judge reply was not json: {e}") from e
        missing = [k for k in required_keys if k not in data]
        expect(not missing, f"judge reply missing keys: {missing}")
        return data


def _digest(v: Any) -> str:
    try:
        raw = json.dumps(v, sort_keys=True, default=str)
    except TypeError:
        raw = repr(v)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _preview(v: Any, limit: int = 300) -> str:
    s = v if isinstance(v, str) else json.dumps(v, default=str)
    return s if len(s) <= limit else s[:limit] + "..."


class Workflow:
    def __init__(self, name: str, version: str = "1", *, inputs: Optional[dict] = None, description: str = ""):
        # inputs: {name: default}, default None means required
        self.name = name
        self.version = version
        self.description = description
        self.input_spec = inputs or {}
        self.steps: list[_Step] = []

    def step(self, name: str, *, judgment: bool = False, side_effect: bool = False):
        def deco(fn):
            if any(s.name == name for s in self.steps):
                raise ValueError(f"duplicate step: {name}")
            self.steps.append(_Step(name, fn, judgment, side_effect, (fn.__doc__ or "").strip()))
            return fn
        return deco

    def _args(self, argv):
        p = argparse.ArgumentParser(prog=self.name, description=self.description or None)
        sub = p.add_subparsers(dest="cmd", required=True)
        r = sub.add_parser("run")
        r.add_argument("-i", "--input", action="append", default=[], metavar="KEY=VALUE")
        r.add_argument("--live", action="store_true", help="actually run side effect steps")
        r.add_argument("--only", metavar="STEP", help="stop after this step")
        sub.add_parser("steps")
        return p.parse_args(argv)

    def main(self, argv: Optional[list] = None) -> int:
        args = self._args(sys.argv[1:] if argv is None else argv)

        if args.cmd == "steps":
            for i, s in enumerate(self.steps, 1):
                tags = [t for t, on in (("judgment", s.judgment), ("side effect", s.side_effect)) if on]
                tag = f" [{', '.join(tags)}]" if tags else ""
                first = s.doc.splitlines()[0] if s.doc else ""
                print(f"{i:>2}. {s.name}{tag}  {first}")
            return EXIT_OK

        inputs = dict(self.input_spec)
        for kv in args.input:
            k, sep, v = kv.partition("=")
            if not sep:
                print(f"bad input {kv!r}, expected KEY=VALUE", file=sys.stderr)
                return EXIT_USAGE
            if k not in self.input_spec:
                print(f"unknown input {k!r} (known: {', '.join(sorted(self.input_spec))})", file=sys.stderr)
                return EXIT_USAGE
            inputs[k] = v
        missing = [k for k, v in inputs.items() if v is None]
        if missing:
            print(f"missing inputs: {', '.join(missing)}", file=sys.stderr)
            return EXIT_USAGE
        return self.run(inputs, live=args.live, only=args.only)

    def run(self, inputs: dict, *, live: bool = False, only: Optional[str] = None, workdir: Optional[Path] = None) -> int:
        workdir = workdir or Path.cwd()
        state = workdir / ".freeze"
        (state / "runs").mkdir(parents=True, exist_ok=True)
        ctx = Context(inputs=inputs, live=live, workdir=workdir)
        t_start = time.time()
        stamp = dt.datetime.now().strftime("%Y%m%dT%H%M%S%f")
        log = {
            "workflow": self.name, "version": self.version, "freeze": __version__,
            "started": dt.datetime.now().isoformat(timespec="seconds"),
            "inputs": inputs, "live": live, "steps": [],
        }

        code = EXIT_OK
        for s in self.steps:
            t0 = time.time()
            rec = {"step": s.name, "judgment": s.judgment, "side_effect": s.side_effect}

            if s.side_effect and not live:
                rec.update(status="skipped", seconds=0.0)
                log["steps"].append(rec)
                print(f"  -  {s.name} (skipped, use --live)")
                if only == s.name:
                    break
                continue

            try:
                val = s.fn(ctx)
                ctx.results[s.name] = val
                rec.update(status="ok", digest=_digest(val), preview=_preview(val))
                print(f"  ok {s.name}")
            except NeedsJudgment as e:
                rec.update(status="needs-judge", error=str(e))
                print(f"  ?  {s.name}: {e}", file=sys.stderr)
                code = EXIT_NEEDS_JUDGE
            except Exception as e:  # anything unexpected counts as drift too
                rec.update(status="drift", error=f"{type(e).__name__}: {e}")
                (state / "drift.json").write_text(json.dumps({
                    "workflow": self.name, "version": self.version, "step": s.name,
                    "step_doc": s.doc, "error_type": type(e).__name__, "error": str(e),
                    "check_failed": isinstance(e, Drift),
                    "traceback": traceback.format_exc(), "inputs": inputs,
                    "done": {k: _preview(v) for k, v in ctx.results.items()},
                    "at": dt.datetime.now().isoformat(timespec="seconds"),
                }, indent=2, default=str))
                print(f"  !! {s.name}: {rec['error']}", file=sys.stderr)
                print("     see .freeze/drift.json", file=sys.stderr)
                code = EXIT_DRIFT

            rec["seconds"] = round(time.time() - t0, 3)
            log["steps"].append(rec)
            if code != EXIT_OK or only == s.name:
                break

        if code == EXIT_OK and (state / "drift.json").exists():
            (state / "drift.json").unlink()

        log.update(
            status={EXIT_OK: "ok", EXIT_DRIFT: "drift", EXIT_NEEDS_JUDGE: "needs-judge"}[code],
            seconds=round(time.time() - t_start, 3),
            judge_calls=ctx.judge_calls,
        )
        out = state / "runs" / f"{stamp}-{self.name}.json"
        out.write_text(json.dumps(log, indent=2, default=str))
        print(f"{log['status'].upper()} {self.name} v{self.version} in {log['seconds']}s, "
              f"model calls: {ctx.judge_calls}, log: {out.relative_to(workdir)}")
        return code
