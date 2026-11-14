"""doc_gate 的正反用例（门禁自身必须有测试，见规范 §2.11 / §4.5）。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.abspath(os.path.join(HERE, "..", "gates", "doc_gate", "check_docs.py"))

GOOD_DOC = """# 示例文档

Status: Active
Domain: sch
Canonical: `{canonical}`
Related: `docs/README.md`
Last updated: 2026-11-13

正文。
"""

INDEX = """# 文档总索引

Status: Active
Domain: gov
Canonical: `docs/README.md`
Related: `docs/sch/SCH_TODO.md`
Last updated: 2026-11-13

- [SCH_TODO](sch/SCH_TODO.md)
- [契约登记表](CONTRACTS_REGISTRY.md)
"""

REGISTRY = """# 契约登记表

Status: Active
Domain: gov
Canonical: `docs/CONTRACTS_REGISTRY.md`
Related: `docs/README.md`
Last updated: 2026-11-13

## 1. 登记表

| contract_id | domain | contract | ver | clause_loc | code_anchor | check | registered | status |
|---|---|---|---|---|---|---|---|---|
"""


class DocGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        os.makedirs(os.path.join(self.repo, "docs", "sch"))
        self.write("docs/README.md", INDEX)
        self.write("docs/CONTRACTS_REGISTRY.md", REGISTRY)
        self.write("docs/sch/SCH_TODO.md",
                   GOOD_DOC.format(canonical="docs/sch/SCH_TODO.md"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, rel: str, text: str) -> str:
        path = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def run_gate(self) -> tuple[int, dict]:
        proc = subprocess.run([sys.executable, GATE, "--repo", self.repo, "--json"],
                              capture_output=True, text=True, encoding="utf-8")
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc.returncode, payload

    def codes(self, payload: dict) -> set[str]:
        return {i["code"] for i in payload.get("items", [])}

    def test_positive(self) -> None:
        rc, payload = self.run_gate()
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["summary"]["verdict"], "PASS")

    def test_missing_metadata(self) -> None:
        self.write("docs/sch/SCH_TODO.md", "# 缺元数据\n\n正文\n")
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertIn("METADATA-ORDER", self.codes(payload))

    def test_wrong_canonical(self) -> None:
        self.write("docs/sch/SCH_TODO.md",
                   GOOD_DOC.format(canonical="docs/sch/OTHER_TODO.md"))
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertIn("METADATA-CANONICAL", self.codes(payload))

    def test_bad_naming(self) -> None:
        self.write("docs/sch/foo-notes.md",
                   GOOD_DOC.format(canonical="docs/sch/foo-notes.md"))
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertIn("NAMING-FORM", self.codes(payload))

    def test_index_missing_row(self) -> None:
        self.write("docs/sch/SCH_ARCHITECTURE.md",
                   GOOD_DOC.format(canonical="docs/sch/SCH_ARCHITECTURE.md"))
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertIn("INDEX-COVERAGE", self.codes(payload))

    def test_broken_link(self) -> None:
        path = os.path.join(self.repo, "docs", "sch", "SCH_TODO.md")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + "\n见 [缺失文档](SCH_MISSING.md)\n")
        rc, payload = self.run_gate()
        self.assertEqual(rc, 1)
        self.assertIn("LINK-BROKEN", self.codes(payload))


if __name__ == "__main__":
    unittest.main()
