"""The data contract. Every pipeline stage reads and writes these types,
never loose dictionaries (think: the structs shared by all your C++ modules)."""

import json
from dataclasses import dataclass, field, asdict
from typing import Optional

# Speaker codes used everywhere (Gemini output, captions, colours in the renderer)
HOST = "H"
GUEST = "G"
VOICEOVER = "V"
SPEAKERS = (HOST, GUEST, VOICEOVER)


@dataclass
class Piece:
    """One stretch of speech found by VAD. Times are in seconds."""
    start: float
    end: float
    text: str = ""          # draft text, later the corrected text
    speaker: str = GUEST    # H / G / V, filled in by the correction stage


@dataclass
class Word:
    text: str
    speaker: str = GUEST
    # Real timing, only if a model gave it (e.g. English Whisper).
    # None means "estimate it from letter counts".
    start: Optional[float] = None
    end: Optional[float] = None


@dataclass
class Caption:
    """One caption as it appears on screen."""
    start: float
    end: float
    words: list[Word] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def speaker(self) -> str:
        return self.words[0].speaker if self.words else GUEST


# ---- saving / loading (each stage caches its output as JSON) ----

def save_json(items, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([asdict(i) for i in items], f, ensure_ascii=False, indent=2)


def load_pieces(path: str) -> list[Piece]:
    with open(path, encoding="utf-8") as f:
        return [Piece(**d) for d in json.load(f)]


def load_captions(path: str) -> list[Caption]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return [Caption(c["start"], c["end"], [Word(**w) for w in c["words"]]) for c in raw]