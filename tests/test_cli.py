import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from videosummarizer.cli import main

class CliTests(unittest.TestCase):
    def test_json_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"notes.txt"; out=Path(d)/"notes.json"; src.write_text("Data science analyzes patterns in datasets.",encoding="utf-8")
            args=["--text",str(src),"--format","json","--output",str(out)]
            self.assertEqual(main(args),0)
            self.assertEqual(json.loads(out.read_text())["method"],"extractive")
            before=out.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()): self.assertEqual(main(args),1)
            self.assertEqual(out.read_bytes(),before)
    def test_youtube_requires_authorization(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            main(["--youtube","https://youtu.be/abcdefghijk"])
        self.assertEqual(caught.exception.code,2)
