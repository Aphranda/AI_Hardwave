"""输入盘点工具的正反用例。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.abspath(os.path.join(HERE, "..", "domains", "input",
                                    "inventory", "run.py"))


class InputInventoryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "lib")
        os.makedirs(os.path.join(self.root, "sub"))
        for rel, data in (("a.dra", b"x" * 10),
                          ("sub/b.psm", b"y" * 20),
                          ("sub/c.txt", b"")):
            path = os.path.join(self.root, rel)
            with open(path, "wb") as f:
                f.write(data)
        self.out = os.path.join(self.tmp.name, "out")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_tool(self, *extra: str) -> tuple[int, dict | None]:
        proc = subprocess.run([sys.executable, TOOL, "--root", self.root,
                               "--out", self.out, *extra],
                              capture_output=True, text=True, encoding="utf-8")
        path = os.path.join(self.out, "inventory.json")
        payload = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
        return proc.returncode, payload

    def test_counts_and_fingerprint(self) -> None:
        rc, payload = self.run_tool()
        self.assertEqual(rc, 0)
        root = payload["roots"][0]
        self.assertEqual(root["files"], 3)
        self.assertEqual(root["bytes"], 30)
        self.assertEqual(root["empty_files"], 1)
        self.assertEqual(root["key_artifacts"]["allegro_footprint"], 2)
        self.assertEqual(len(root["metadata_fingerprint"]), 64)
        self.assertTrue(os.path.exists(os.path.join(self.out, "summary.md")))

    def test_bad_root(self) -> None:
        proc = subprocess.run([sys.executable, TOOL, "--root",
                               os.path.join(self.tmp.name, "nope"),
                               "--out", self.out],
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 2)

    def test_hash_flag(self) -> None:
        rc, payload = self.run_tool("--hash")
        self.assertEqual(rc, 0)
        hashes = payload["roots"][0]["content_hashes"]
        self.assertEqual(len(hashes), 3)
        self.assertEqual(len(hashes["a.dra"]), 64)


if __name__ == "__main__":
    unittest.main()
