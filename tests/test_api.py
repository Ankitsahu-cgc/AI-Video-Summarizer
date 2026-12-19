import unittest
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
from videosummarizer.api import app
from videosummarizer.core import make_result, Segment

class ApiTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def tearDown(self): self.client.close()
    def test_health_and_static(self):
        self.assertEqual(self.client.get("/api/health").json()["status"],"ok")
        self.assertIn("AI Video Summarizer",self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code,200)
    def test_summary(self):
        response=self.client.post("/api/summarize",json={"transcript":"Models learn patterns from data. Regression predicts continuous numerical values."})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()["summary"])
        self.assertEqual(response.headers["Cache-Control"],"no-store")
    def test_schema_validation(self):
        self.assertEqual(self.client.post("/api/summarize",json={"transcript":"t","points":21}).status_code,422)
        self.assertEqual(self.client.post("/api/summarize",json={"transcript":" "}).status_code,400)
        self.assertEqual(self.client.post("/api/summarize",json={"transcript":"x"*250001}).status_code,422)
    def test_cross_origin(self):
        r=self.client.post("/api/summarize",json={"transcript":"t"},headers={"Origin":"https://example.invalid"})
        self.assertEqual(r.status_code,403)
    def test_same_origin(self):
        r=self.client.post("/api/summarize",json={"transcript":"This is a transcript."},headers={"Origin":"http://testserver"})
        self.assertEqual(r.status_code,200)
    def test_invalid_host(self):
        self.assertEqual(self.client.get("/api/health",headers={"Host":"attacker.invalid"}).status_code,400)
    def test_upload_suffix(self):
        self.assertEqual(self.client.post("/api/transcribe",files={"file":("x.exe",b"data")}).status_code,415)
    def test_upload_too_large(self):
        with patch("videosummarizer.api.MAX_BYTES",3):
            r=self.client.post("/api/transcribe",files={"file":("x.wav",b"data")})
        self.assertEqual(r.status_code,413)
    def test_media_success_and_cleanup(self):
        seen=[]
        def fake(source,workspace,**kw):
            self.assertEqual(source.read_bytes(),b"clip")
            seen.append(Path(workspace))
            return make_result("Example source statement.",segments=[Segment(0,2,"Example source statement.")])
        with patch("videosummarizer.api.transcribe",side_effect=fake):
            r=self.client.post("/api/transcribe",files={"file":("../../../lecture.wav",b"clip")})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["segments"][0]["end"],2)
        self.assertFalse(seen[0].exists())
    def test_media_error_and_cleanup(self):
        seen=[]
        def fake(source,workspace,**kw):
            seen.append(Path(workspace)); raise ValueError("No speech")
        with patch("videosummarizer.api.transcribe",side_effect=fake):
            r=self.client.post("/api/transcribe",files={"file":("clip.wav",b"x")})
        self.assertEqual(r.status_code,400)
        self.assertFalse(seen[0].exists())
