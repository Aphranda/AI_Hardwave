"""Planning is independent of Cadence and PDF rendering libraries."""

import importlib.util
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "illustrated",
    Path(__file__).resolve().parents[1] / "workflows/sch_illustrated/run.py",
)
wf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wf)


def row(k, origin="new", severity=2):
    return dict(
        id=k,
        origin=origin,
        severity=severity,
        status="确认",
        title="x",
        action="a",
        verify="v",
        evidence="e",
        figures=[{}],
    )


def plan(*items):
    return wf.plan(dict(event=wf.EVENT, project="test", event_id="one", findings=items))


class Illustrated(unittest.TestCase):
    def test_subworkflow_exit_and_receipt_must_agree(self):
        module = importlib.util.spec_from_file_location(
            "capture_test", Path(wf.__file__).with_name("capture.py")
        )
        cap = importlib.util.module_from_spec(module)
        module.loader.exec_module(cap)
        with tempfile.TemporaryDirectory() as temp:
            report = Path(temp) / "receipt.json"
            checks = {}
            wf.dump(report, {"verdict": "WARN"})
            cap.check_result("sch_erc_power", 4, [report], checks)
            cap.check_result("sch_erc_single", 0, [report], checks)
            self.assertEqual(checks["sch_erc_power"]["verdict"], "WARN")
            for result, rc in [
                ("FAIL", 4),
                ("FAIL", 0),
                ("PASS", 4),
                ("WARN", 0),
                (None, 0),
            ]:
                wf.dump(report, {"verdict": result})
                with self.assertRaises(RuntimeError):
                    cap.check_result("sch_review_topology", rc, [report], checks)
            with self.assertRaises(RuntimeError):
                cap.check_result("sch_erc_power", 0, [], checks)

    def test_watch_does_not_reuse_stale_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            out = base / "results" / "first"
            out.mkdir(parents=True)
            source = base / "board.review.json"
            design = base / "board.DSN"
            pdf = out / "report.pdf"
            for p in [source, design, pdf]:
                p.write_text("v1")
            key = (str(source.resolve()), wf.digest(source))
            wf.dump(
                out / "receipt.json",
                dict(
                    verdict="PASS",
                    source=key[0],
                    sha256=key[1],
                    inputs={design.name: wf.digest(design)},
                    artifacts={pdf.name: wf.digest(pdf)},
                ),
            )
            done = wf.history(out.parent)
            cache, warnings = {}, {}

            def scan():
                wf.poll(base, out.parent, done, cache, warnings)

            with patch.object(
                wf, "run", return_value=dict(run_id="second", verdict="FAIL")
            ) as run:
                scan()
                design.write_text("new revision")
                scan()
                self.assertEqual(warnings[key], design.name)
                run.assert_not_called()
                design.write_text("v1")
                pdf.write_text("corrupt")
                scan()
                scan()
                run.assert_called_once()
                self.assertFalse(warnings)
                source.write_text("revised event")
                scan()
                self.assertEqual(run.call_count, 2)

    def test_design_fingerprint_before_cadence(self):
        module = importlib.util.spec_from_file_location(
            "capture_test", Path(wf.__file__).with_name("capture.py")
        )
        cap = importlib.util.module_from_spec(module)
        module.loader.exec_module(cap)
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.dict(os.environ, CDSROOT=temp),
        ):
            base = Path(temp)
            for name in (
                "tools/bin/tclsh.exe",
                "tools/capture/allegro.cfg",
                "original.DSN",
            ):
                p = base / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.touch()
            with patch.object(cap.subprocess, "run") as process:
                with self.assertRaisesRegex(ValueError, "版本不符"):
                    cap.prepare([(p, dict(board="主", sha256="wrong"))], base, {})
                process.assert_not_called()
                self.assertFalse((base / "capture/1/work").exists())

    def test_failure_keeps_separate_receipts(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "invalid.review.json"
            source.write_text("{}", encoding="utf8")
            for _ in range(2):
                self.assertEqual(wf.run(source, root)["verdict"], "FAIL")
            logs = list(root.glob("*/receipt.json"))
            self.assertEqual(len(logs), 2)
            self.assertTrue(
                all("error" in json.loads(f.read_text(encoding="utf8")) for f in logs)
            )

    def test_partition(self):
        sections, skipped = plan(
            row("E", "excel"), row("B"), row("C", "project", 1), row("A", severity=1)
        )
        self.assertEqual(skipped, ["E"])
        self.assertEqual(
            [[s["id"] for s in rows] for _, rows in sections], [["A", "B"], ["C"]]
        )

    def test_no_silent_loss(self):
        items = [row(str(i)) for i in range(21)]
        self.assertEqual([len(x) for _, x in plan(*items)[0]], [20, 1])
        for args in [
            [row("x"), row("x")],
            [row("x", severity=0)],
            [dict(row("x"), figures=[])],
            [dict(row("x"), action="")],
            [row("x", "excel")],
        ]:
            with self.assertRaises(ValueError):
                plan(*args)

    def test_rect(self):
        for r in [[-1, 1, 5, 5], [0, 0, 4, 11], [0, 0, 0, 2], [0, 1, float("nan"), 2]]:
            with self.assertRaises(ValueError):
                wf.rect(r, [0, 0, 10, 10])
