import unittest
from videosummarizer.core import Segment, make_result, quiz, summarize, timecode, to_markdown, to_srt

class CoreTests(unittest.TestCase):
    def test_long_input_includes_ending(self):
        text = " ".join(f"Topic {i} explains a distinct concept in machine learning." for i in range(100)) + " Final special concept concerns generalization."
        r = make_result(text, points=5)
        self.assertEqual(r["transcript"], text)
        self.assertEqual(len(r["summary"]), 5)
        self.assertIn(r["summary"][-1], ". ".join(text.split(". ")[80:]))
    def test_summary_is_extractive(self):
        text = "Gradient descent minimizes a loss function. Classification assigns examples to categories. Regression predicts a number."
        self.assertTrue(all(s in text for s in summarize(text, 3)))
    def test_duplicate_summary_removed(self):
        self.assertEqual(summarize("Same sentence. Same sentence. Same sentence.", 10), ["Same sentence."])
    def test_quiz_deterministic_source(self):
        text = "Gradient descent is a useful optimization method. Classification algorithms predict categories with labeled data."
        self.assertTrue(quiz(text, 4))
        self.assertEqual(quiz(text, 4), quiz(text, 4))
        for item in quiz(text):
            self.assertIn(item["answer"], item["source"])
            self.assertIn("_____", item["question"])
            self.assertNotIn(item["answer"].casefold(), item["question"].casefold())
    def test_quiz_zero_or_short(self):
        self.assertEqual(quiz("This is a sufficiently long sentence for a question.", 0), [])
        self.assertEqual(quiz("Hi.", 5), [])
    def test_unicode_preserved(self):
        text = "मशीन लर्निंग में डेटा से सीखते हैं। मॉडल भविष्यवाणी करता है।"
        r = make_result(text)
        self.assertEqual(r["transcript"], text)
        self.assertTrue(r["summary"])
    def test_chapters_and_srt(self):
        spans = [Segment(601, 610.125, "Later statement."), Segment(0, 2.25, "First statement."), Segment(301, 304, "Middle statement.")]
        r = make_result("First statement. Middle statement. Later statement.", segments=spans)
        self.assertEqual([x["start"] for x in r["chapters"]], [0, 301, 601])
        self.assertEqual(r["statistics"]["duration_seconds"], 610.125)
        self.assertIn("00:10:01,000 --> 00:10:10,125", to_srt(r))
        self.assertIn("Later statement.", to_markdown(r))
    def test_text_srt_empty(self):
        self.assertEqual(to_srt(make_result("Plain text.")), "")
    def test_blank_or_oversize(self):
        with self.assertRaises(ValueError): make_result(" ")
        with self.assertRaises(ValueError): make_result("x" * 250001)
        with self.assertRaises(ValueError): summarize("test", 21)
    def test_invalid_timestamp(self):
        for a, b in [(-1,2),(10,9),(float("nan"),1),(0,float("inf"))]:
            with self.subTest(a=a,b=b), self.assertRaises(ValueError): Segment(a,b,"x")
        self.assertEqual(timecode(59.9999), "00:01:00.000")
