"""scan.py must never call a file clean without reading it."""
import pathlib
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCAN = ROOT / "plugins/rag-agent-builder/skills/rag-agent-builder/scripts/scan.py"
SECRET = "password: example-only"


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = pathlib.Path(self.tmp.name)
        self.files = base / "files"
        self.files.mkdir()
        self.patterns = base / "p.yaml"
        self.patterns.write_text('name: t\npatterns:\n  - name: pw\n    re: "password:"\n')

    def scan(self, *extra):
        r = subprocess.run([sys.executable, SCAN, "--patterns", self.patterns,
                            "--path", self.files, *extra], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_clean_text_passes(self):
        (self.files / "a.md").write_text("nothing here")
        code, out = self.scan()
        self.assertEqual(code, 0, out)
        self.assertIn("clean across 1 file(s)", out)

    def test_secret_found_whatever_the_suffix(self):
        for name in ("a.md", "b.log", "c.conf", "noext", "d.docx"):
            with self.subTest(name):
                f = self.files / name
                f.write_text(SECRET)
                code, out = self.scan()
                self.assertEqual(code, 1, out)
                self.assertIn(name, out)
                f.unlink()

    def test_secret_found_in_utf16_and_latin1(self):
        for enc, text in (("utf-16", SECRET), ("latin-1", "café " + SECRET)):
            with self.subTest(enc):
                (self.files / "a.txt").write_bytes(text.encode(enc))
                code, out = self.scan()
                self.assertEqual(code, 1, out)
                self.assertIn("FAIL  pw", out)

    def test_unreadable_files_fail_and_are_named(self):
        with zipfile.ZipFile(self.files / "real.docx", "w") as z:
            z.writestr("word/document.xml", SECRET)
        (self.files / "guide.pdf").write_bytes(b"%PDF-1.7\n" + SECRET.encode())
        (self.files / "blob.bin").write_bytes(b"\x01\x02\xff\xfe\x90")
        (self.files / "ok.md").write_text("fine")
        code, out = self.scan("--quiet")
        self.assertEqual(code, 1, out)
        self.assertIn("NOT SCANNED  3 file(s)", out)
        for name in ("real.docx", "guide.pdf", "blob.bin"):
            self.assertIn(name, out)
        self.assertNotIn("clean across", out)

    def test_exclude_accepts_a_file(self):
        (self.files / "guide.pdf").write_bytes(b"%PDF-1.7\n")
        (self.files / "ok.md").write_text("fine")
        code, out = self.scan("--exclude", r"guide\.pdf$")
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
