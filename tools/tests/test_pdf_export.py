"""HTML → PDF 导出工具的正反用例（不真正启动 Edge）。"""

from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WF = os.path.join(REPO, "tools", "reports", "pdf_export")
if WF not in sys.path:
    sys.path.insert(0, WF)

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pdf_export_run", os.path.join(WF, "run.py"))
pdf_export = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pdf_export)


class PdfExportTest(unittest.TestCase):
    def test_build_cmd_contains_print_flag(self):
        cmd = pdf_export.build_cmd(r"C:\edge.exe", r"H:\a\b.html", r"H:\a\b.pdf", r"C:\tmp\p")
        self.assertIn("--print-to-pdf=H:\\a\\b.pdf", cmd)
        self.assertIn("--no-pdf-header-footer", cmd)
        self.assertTrue(cmd[-1].startswith("file:///"))

    def test_missing_html_returns_2(self):
        rc = pdf_export.main(["--html", "nope.html", "--pdf", "x.pdf"])
        self.assertEqual(rc, 2)

    def test_find_edge_explicit(self):
        self.assertEqual(pdf_export.find_edge(r"C:\edge.exe"), r"C:\edge.exe")


if __name__ == "__main__":
    unittest.main()
