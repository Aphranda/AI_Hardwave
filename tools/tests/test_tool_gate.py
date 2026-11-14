"""工具登记/判型门禁的正反用例。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.abspath(os.path.join(HERE, "..", "gates", "tool_gate",
                                   "check_tools.py"))


def tool(tid: str) -> dict:
    return {
        "id": tid,
        "purpose": "测试工具",
        "domain": "gov",
        "owner": "测试",
        "lifecycle": "EXPERIMENTAL",
        "operation": "OFFLINE",
        "entrypoints": ["tools/demo/run.py"],
        "files": [{"path": "tools/demo/run.py", "role": "entrypoint"}],
        "depends_on": [],
        "external_dependencies": ["python>=3.10"],
        "dependency_review": "PENDING",
        "aliases": [],
        "validation": [],
        "handoff_evidence": None,
        "notes": "测试",
    }


class ToolGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        os.makedirs(os.path.join(self.repo, "tools", "demo"))
        with open(os.path.join(self.repo, "tools", "demo", "run.py"), "w",
                  encoding="utf-8") as f:
            f.write("print('x')\n")
        with open(os.path.join(self.repo, "tools", "tool_registry.schema.json"),
                  "w", encoding="utf-8") as f:
            f.write("{}\n")
        self.write_registry([tool("TOOL-DEMO")])
        self.write_triage([{"tool": "TOOL-DEMO", "form": "STANDALONE",
                            "entry": "tools/demo/run.py",
                            "evidence_root": "out/demo/",
                            "reason": "单次命令"}])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_registry(self, tools: list[dict]) -> None:
        with open(os.path.join(self.repo, "tools", "tool_registry.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"schema_version": 1, "tools": tools}, f,
                      ensure_ascii=False)

    def write_triage(self, entries: list[dict]) -> None:
        with open(os.path.join(self.repo, "tools",
                               "tool_workflow_triage.json"), "w",
                  encoding="utf-8") as f:
            json.dump({"schema": "TOOLS_WORKFLOW_TRIAGE_V1", "entries": entries},
                      f, ensure_ascii=False)

    def run_gate(self) -> tuple[int, dict]:
        proc = subprocess.run([sys.executable, GATE, "--repo", self.repo,
                               "--json"], capture_output=True, text=True,
                              encoding="utf-8")
        return proc.returncode, json.loads(proc.stdout)

    def test_positive(self) -> None:
        rc, payload = self.run_gate()
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["summary"]["verdict"], "PASS")

    def test_missing_triage_row(self) -> None:
        self.write_triage([])
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("未判型" in f for f in payload["failures"]))

    def test_workflow_entry_must_be_workflow(self) -> None:
        os.makedirs(os.path.join(self.repo, "tools", "demo"), exist_ok=True)
        with open(os.path.join(self.repo, "tools", "demo", "demo_workflow.py"),
                  "w", encoding="utf-8") as f:
            f.write("print('x')\n")
        t = tool("TOOL-DEMO")
        t["entrypoints"] = ["tools/demo/demo_workflow.py"]
        t["files"] = [{"path": "tools/demo/demo_workflow.py",
                       "role": "entrypoint"}]
        self.write_registry([t])
        self.write_triage([{"tool": "TOOL-DEMO", "form": "STANDALONE",
                            "entry": "tools/demo/demo_workflow.py",
                            "reason": "故意判错"}])
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("必须是 WORKFLOW" in f for f in payload["failures"]))

    def test_missing_entrypoint(self) -> None:
        t = tool("TOOL-DEMO")
        t["entrypoints"] = ["tools/demo/missing.py"]
        self.write_registry([t])
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertTrue(any("entrypoint 不存在" in f for f in payload["failures"]))


if __name__ == "__main__":
    unittest.main()
