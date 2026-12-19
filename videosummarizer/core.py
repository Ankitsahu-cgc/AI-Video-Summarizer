"""Dependency-free, deterministic extractive study notes and cloze quizzes."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import math
import re
from typing import Iterable

MAX_TEXT_CHARS = 250_000
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
_SENTENCE = re.compile(r"(?<=[.!?।！？。])(?:\s+|(?=[^\s]))|\n+")
_STOP = set(
    "a an and are as at be been but by can did do does for from had has have he her here how i if in into is it its me more most my no not of on one or our out over she so some than that the their them then there these they this those to up us very was we were what when where which who will with would you your hai hain aur par ek ke ki ka ko se mein mai bhi nahi".split()
)


@dataclass(frozen=True)
class Segment:
    start: float
    end: float
    text: str

    def __post_init__(self):
        if not math.isfinite(self.start) or not math.isfinite(self.end):
            raise ValueError("Timestamps must be finite numbers.")
        if self.start < 0 or self.end < self.start:
            raise ValueError("Invalid timestamp range.")
        if not self.text.strip():
            raise ValueError("Empty transcript segment.")


def _words(text: str) -> list[str]:
    return [w.casefold() for w in _WORD.findall(text) if len(w) > 2 and w.casefold() not in _STOP]


def _sentences(text: str) -> list[str]:
    # Bound long unpunctuated speech chunks; never discard content.
    items = []
    for part in _SENTENCE.split(text.strip()):
        words = part.split()
        if not words:
            continue
        for i in range(0, len(words), 45):
            s = " ".join(words[i:i + 45])
            # For scripts without whitespace, limit display chunk length too.
            items.extend(s[j:j + 300] for j in range(0, len(s), 300))
    return items


def _scores(sentences: list[str]) -> list[float]:
    terms = [_words(s) for s in sentences]
    counts = Counter(w for row in terms for w in row)
    docs = Counter(w for row in terms for w in set(row))
    return [
        sum((1 + math.log(counts[w])) * (1 + math.log((len(terms) + 1) / (docs[w] + 1))) for w in set(row))
        / math.sqrt(max(1, len(row))) + 0.3 / (i + 1)
        for i, row in enumerate(terms)
    ]


def summarize(text: str, max_points: int = 6) -> list[str]:
    if not 1 <= max_points <= 20:
        raise ValueError("Summary points must be between 1 and 20.")
    sentences = _sentences(text)
    if not sentences:
        raise ValueError("Provide a non-empty transcript.")
    scores = _scores(sentences)
    # Sample each chronological section: a long recording's ending matters too.
    bins = min(max_points, len(sentences))
    choices = []
    seen = set()
    chosen_terms = []
    term_sets = [set(_words(s)) for s in sentences]
    def rank(i):
        # Discount near-duplicates selected from earlier sections.
        row = term_sets[i]
        overlap = max((len(row & old) / max(1, len(row | old)) for old in chosen_terms), default=0)
        return scores[i] * (1 - 0.85 * overlap)
    for b in range(bins):
        lo, hi = b * len(sentences) // bins, (b + 1) * len(sentences) // bins
        for idx in sorted(range(lo, hi), key=lambda i: (-rank(i), i)):
            key = sentences[idx].casefold()
            if key not in seen:
                choices.append(sentences[idx])
                seen.add(key)
                chosen_terms.append(term_sets[idx])
                break
    return choices


def quiz(text: str, count: int = 4) -> list[dict]:
    """Source-derived fill-in-the-blank prompts; never invent an answer."""
    if not 0 <= count <= 10:
        raise ValueError("Quiz count must be between 0 and 10.")
    if count == 0:
        return []
    sentences = _sentences(text)
    scores = _scores(sentences)
    topics = Counter(_words(text))
    used = set()
    questions = []
    for idx in sorted(range(len(sentences)), key=lambda i: (-scores[i], i)):
        s = sentences[idx]
        if not 5 <= len(s.split()) <= 40:
            continue
        eligible = [m for m in _WORD.finditer(s) if len(m.group()) >= 4 and m.group().casefold() not in _STOP and m.group().casefold() not in used]
        if not eligible:
            continue
        m = max(eligible, key=lambda x: (topics[x.group().casefold()], len(x.group())))
        answer = m.group()
        # Blank every exact occurrence, so repeated answers aren't revealed.
        question = re.sub(r"(?<!\w)" + re.escape(answer) + r"(?!\w)", "_____", s, flags=re.IGNORECASE)
        if answer.casefold() in question.casefold():
            continue
        used.add(answer.casefold())
        questions.append({"question": question, "answer": answer, "source": s})
        if len(questions) >= count:
            break
    return questions


def timecode(seconds: float, sep: str = ".") -> str:
    ms = max(0, round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def make_result(
    text: str, *, segments: Iterable[Segment] = (), language: str | None = None,
    points: int = 6, quiz_count: int = 4, chapter_seconds: int = 300,
) -> dict:
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"Transcript exceeds {MAX_TEXT_CHARS:,} characters; split it into smaller parts.")
    text = text.strip()
    if not text:
        raise ValueError("No speech or transcript was found.")
    if not 30 <= chapter_seconds <= 3600:
        raise ValueError("Chapter interval must be 30–3600 seconds.")
    ordered = sorted(segments, key=lambda s: (s.start, s.end))
    chapters = []
    buckets: dict[int, list[Segment]] = {}
    for s in ordered:
        buckets.setdefault(int(s.start // chapter_seconds), []).append(s)
    for spans in buckets.values():
        notes = summarize(" ".join(s.text for s in spans), 2)
        chapters.append({"start": spans[0].start, "end": max(s.end for s in spans), "notes": notes})
    return {
        "language": language,
        "summary": summarize(text, points),
        "quiz": quiz(text, quiz_count),
        "transcript": text,
        "segments": [asdict(s) for s in ordered],
        "chapters": chapters,
        "statistics": {"words": len(text.split()), "characters": len(text), "segments": len(ordered), "duration_seconds": max((s.end for s in ordered), default=None)},
        "method": "extractive",
    }


def to_srt(result: dict) -> str:
    return "".join(
        f"{i}\n{timecode(s['start'], ',')} --> {timecode(s['end'], ',')}\n{s['text']}\n\n"
        for i, s in enumerate(result["segments"], 1)
    )


def to_markdown(result: dict) -> str:
    lines = ["# Study notes", "", "## Summary", *["- " + s for s in result["summary"]], ""]
    if result["chapters"]:
        lines.extend(["## Chapters", ""])
        for c in result["chapters"]:
            lines.extend([f"### {timecode(c['start'])[:8]} – {timecode(c['end'])[:8]}", *["- " + x for x in c["notes"]], ""])
    if result["quiz"]:
        lines.extend(["## Review questions", "", *[f"{i}. {q['question']}" for i, q in enumerate(result["quiz"], 1)], "", "## Answer key", *[f"{i}. {q['answer']}" for i, q in enumerate(result["quiz"], 1)], ""])
    lines.extend(["## Transcript", "", result["transcript"], ""])
    return "\n".join(lines)
