"""The PDF converter rebuilds headings from bookmarks on the installed PyMuPDF."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

import pymupdf

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONVERT = ROOT / "plugins/rag-agent-builder/skills/rag-agent-builder/scripts/pdf_to_markdown.py"


class Pdf(unittest.TestCase):
    def test_bookmarks_become_headings(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = pathlib.Path(d, "g.pdf"), pathlib.Path(d, "g.md")
            doc, toc = pymupdf.open(), []
            for i in range(1, 9):
                page = doc.new_page()
                page.insert_text((72, 60), "Coppermine Guide")
                page.insert_text((72, 110), f"Chapter {i}")
                page.insert_text((72, 140), f"Body text for part {i}.")
                toc.append([1, f"Chapter {i}", i])
            doc.set_toc(toc)
            doc.save(str(src))
            r = subprocess.run([sys.executable, CONVERT, "--in", src, "--out", out,
                                "--title", "Coppermine Guide"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            text = out.read_text(encoding="utf-8")
            for i in range(1, 9):
                self.assertIn(f"## Chapter {i}", text)
                self.assertIn(f"Body text for part {i}.", text)


if __name__ == "__main__":
    unittest.main()
