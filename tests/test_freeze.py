import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "freeze-anything" / "scripts"))

from freeze import EXIT_DRIFT, EXIT_NEEDS_JUDGE, EXIT_OK, EXIT_USAGE, Workflow, expect


def build(sent, fallback=True):
    wf = Workflow("t", inputs={"n": None})

    @wf.step("a")
    def a(ctx):
        return int(ctx.inputs["n"])

    @wf.step("b")
    def b(ctx):
        expect(ctx["a"] > 0, "n must be positive")
        return ctx["a"] * 2

    @wf.step("c", judgment=True)
    def c(ctx):
        return ctx.judge("x", fallback=(lambda: "fb") if fallback else None)

    @wf.step("d", side_effect=True)
    def d(ctx):
        sent.append(ctx["b"])
        return "sent"

    return wf


class TestFreeze(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        os.environ.pop("FREEZE_JUDGE_CMD", None)

    def last_run(self):
        return json.loads(sorted((self.dir / ".freeze" / "runs").glob("*.json"))[-1].read_text())

    def drift(self):
        return json.loads((self.dir / ".freeze" / "drift.json").read_text())

    def test_dry_run_skips_side_effects(self):
        sent = []
        self.assertEqual(build(sent).run({"n": "3"}, workdir=self.dir), EXIT_OK)
        self.assertEqual(sent, [])
        self.assertEqual(self.last_run()["steps"][-1]["status"], "skipped")

    def test_live_runs_side_effects(self):
        sent = []
        self.assertEqual(build(sent).run({"n": "3"}, live=True, workdir=self.dir), EXIT_OK)
        self.assertEqual(sent, [6])

    def test_failed_check_is_drift(self):
        sent = []
        self.assertEqual(build(sent).run({"n": "-1"}, live=True, workdir=self.dir), EXIT_DRIFT)
        self.assertEqual(self.drift()["step"], "b")
        self.assertTrue(self.drift()["check_failed"])
        self.assertEqual(sent, [])

    def test_exception_is_drift(self):
        self.assertEqual(build([]).run({"n": "abc"}, workdir=self.dir), EXIT_DRIFT)
        self.assertFalse(self.drift()["check_failed"])

    def test_clean_run_clears_drift(self):
        build([]).run({"n": "-1"}, workdir=self.dir)
        build([]).run({"n": "2"}, workdir=self.dir)
        self.assertFalse((self.dir / ".freeze" / "drift.json").exists())

    def test_judgment_without_judge_or_fallback(self):
        self.assertEqual(build([], fallback=False).run({"n": "1"}, workdir=self.dir), EXIT_NEEDS_JUDGE)

    def test_judge_cmd(self):
        script = self.dir / "judge.sh"
        script.write_text("#!/bin/sh\ncat >/dev/null\necho hello from model\n")
        script.chmod(0o755)
        os.environ["FREEZE_JUDGE_CMD"] = str(script)
        self.assertEqual(build([]).run({"n": "1"}, workdir=self.dir), EXIT_OK)
        self.assertEqual(self.last_run()["judge_calls"], 1)
        self.assertIn("hello from model", self.last_run()["steps"][2]["preview"])

    def test_cli_inputs(self):
        cwd = os.getcwd()
        os.chdir(self.dir)
        try:
            self.assertEqual(build([]).main(["run"]), EXIT_USAGE)
            self.assertEqual(build([]).main(["run", "-i", "zzz=1"]), EXIT_USAGE)
            self.assertEqual(build([]).main(["run", "-i", "n=4", "--only", "a"]), EXIT_OK)
        finally:
            os.chdir(cwd)

    def test_duplicate_step(self):
        wf = Workflow("dup")
        wf.step("x")(lambda ctx: 1)
        with self.assertRaises(ValueError):
            wf.step("x")(lambda ctx: 2)


if __name__ == "__main__":
    unittest.main()
