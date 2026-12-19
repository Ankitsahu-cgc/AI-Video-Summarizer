import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import wave
from types import SimpleNamespace
from videosummarizer import media

class MediaTests(unittest.TestCase):
    def test_youtube_allowlist(self):
        self.assertEqual(media.normalize_youtube("https://youtu.be/abcdefghijk?list=x"), "https://www.youtube.com/watch?v=abcdefghijk")
        for u in ["http://youtube.com/watch?v=abcdefghijk","https://localhost/watch?v=abcdefghijk","https://youtube.com.evil.test/watch?v=abcdefghijk","https://youtube.com:abc/watch?v=abcdefghijk","https://u@youtube.com/watch?v=abcdefghijk","https://youtube.com/playlist?list=abc"]:
            with self.subTest(url=u), self.assertRaises(media.MediaError): media.normalize_youtube(u)
    def test_invalid_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.txt"; p.write_text("data")
            with self.assertRaises(media.MediaError): media.check_source(p)
    def test_media_size(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.mp3"; p.write_bytes(b"abcd")
            with patch.object(media, "MAX_BYTES", 3), self.assertRaises(media.MediaError): media.check_source(p)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_decode_complete_95_second_audio(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/"clip.wav"; dst=root/"out.wav"
            with wave.open(str(src),"wb") as wav:
                wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(16000)
                wav.writeframes(b"\x00\x00"*(95*16000))
            self.assertAlmostEqual(media.extract_audio(src,dst),95,places=1)
            with wave.open(str(dst),"rb") as wav:
                self.assertAlmostEqual(wav.getnframes()/wav.getframerate(),95,places=1)
    def test_mock_transcription_full_segments(self):
        fake=SimpleNamespace(transcribe=lambda *a,**k:(iter([SimpleNamespace(start=0,end=8,text="Initial lecture topic explains a model."),SimpleNamespace(start=95,end=102,text="Final chapter describes generalization and evaluation.")]),SimpleNamespace(language="en")))
        with tempfile.TemporaryDirectory() as d, patch.object(media,"extract_audio"), patch.object(media,"_model",return_value=fake):
            r=media.transcribe(Path(d)/"clip.wav",Path(d))
        self.assertEqual(r["statistics"]["duration_seconds"],102)
        self.assertIn("Final chapter",r["transcript"])
    def test_invalid_model(self):
        with self.assertRaises(media.MediaError): media.transcribe(Path("x.wav"),Path("."),model="large")
