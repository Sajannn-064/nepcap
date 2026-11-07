"""Stage 4: Gemini listens to the audio, corrects the draft lines and tags the
speakers. The network call is isolated in `call_gemini`; everything else is plain
text handling that is easy to test."""

import os
import re
from dataclasses import replace

from ..errors import BadTaggedLines, QuotaExceeded
from ..languages import LanguageProfile
from ..models import SPEAKERS

# backend/prompts: three folders up from backend/app/core/stages
PROMPTS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "prompts"))

# Model names change often: check the model list in Google AI Studio and
# override with the GEMINI_MODEL environment variable if this one is gone.
DEFAULT_MODEL = "gemini-2.5-flash"

# "12| G| some text"  ->  number, one letter, text
LINE_RE = re.compile(r"^\s*(\d+)\s*\|\s*([A-Za-z])\s*\|\s*(.*?)\s*$")


def numbered_lines(pieces):
    return "\n".join(f"{i}| {p.text}" for i, p in enumerate(pieces, start=1))


def load_prompt(profile: LanguageProfile, prompts_dir=PROMPTS_DIR):
    with open(os.path.join(prompts_dir, profile.prompt_file), encoding="utf-8") as f:
        return f.read().rstrip()


def build_prompt(instructions, pieces):
    return instructions + "\n" + numbered_lines(pieces) + "\n"


def parse_tagged(text, expected_count):
    """Gemini's answer -> [(speaker, text), ...] in order.
    Lines that do not look like `number| speaker| text` (greetings, code fences,
    blank lines) are ignored; the numbers that remain must be exactly 1..expected_count."""
    found = {}
    for raw in text.splitlines():
        m = LINE_RE.match(raw)
        if m is None:
            continue
        number = int(m.group(1))
        speaker = m.group(2).upper()
        if speaker not in SPEAKERS:
            raise BadTaggedLines(f"line {number}: unknown speaker '{m.group(2)}'")
        if number in found:
            raise BadTaggedLines(f"line {number} appears twice")
        found[number] = (speaker, m.group(3))

    expected = set(range(1, expected_count + 1))
    if set(found) != expected:
        missing = sorted(expected - set(found))
        unexpected = sorted(set(found) - expected)
        raise BadTaggedLines(f"expected lines 1..{expected_count}; missing {missing}, unexpected {unexpected}")
    return [found[i] for i in range(1, expected_count + 1)]


def apply_tags(pieces, tagged):
    """New pieces with the corrected text and the speaker filled in."""
    if len(pieces) != len(tagged):
        raise ValueError("pieces and tagged lines must have the same length")
    return [replace(p, text=text, speaker=speaker) for p, (speaker, text) in zip(pieces, tagged)]


def correct_pieces(pieces, ask, instructions, retries=1):
    """`ask(prompt) -> reply text` is any function that talks to Gemini (or reads a
    file, or is a fake in tests). One retry with a reminder if the format is wrong."""
    if not pieces:
        return []
    prompt = build_prompt(instructions, pieces)
    last_error = None
    for _attempt in range(retries + 1):
        reply = ask(prompt)
        try:
            return apply_tags(pieces, parse_tagged(reply, len(pieces)))
        except BadTaggedLines as err:
            last_error = err
            prompt += (f"\nYour previous answer was rejected: {err}. Answer again, using exactly "
                       "the format number| speaker| text, one line per input line.")
    raise last_error


def call_gemini(audio_path, prompt, api_key, model=DEFAULT_MODEL, client=None):
    """Upload the audio, send the prompt, return Gemini's text. Not unit-tested against
    the real service (it needs a key and the network); `client` lets tests pass a fake."""
    if client is None:
        from google import genai            # imported here so tests need no network package
        client = genai.Client(api_key=api_key)
    try:
        audio_file = client.files.upload(file=audio_path)
        response = client.models.generate_content(
            model=model,
            contents=[prompt, audio_file],
            config={"temperature": 0},
        )
    except Exception as err:
        if "429" in str(err) or "RESOURCE_EXHAUSTED" in str(err):
            raise QuotaExceeded("Gemini free-tier limit reached; wait, or switch API key") from err
        raise
    return response.text or ""