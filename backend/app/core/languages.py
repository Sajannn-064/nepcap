"""Language profiles. The pipeline never says `if lang == "ne"`; it reads the
profile instead. Adding a language later = adding one entry to LANGUAGES."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageProfile:
    code: str                    # "ne", "en"
    label: str                   # shown in the UI
    whisper_model: str           # model name, or a folder under backend/models/
    whisper_language: str        # forced language for Whisper
    use_gemini: bool             # run the audio-aware correction stage?
    prompt_file: str             # file in backend/prompts/ (used if use_gemini)
    font: str                    # font family name used when burning in captions
    word_timestamps: bool        # ask Whisper for real word timing?
    vad_min_silence_ms: int = 200
    vad_max_speech_s: float = 7.0
    max_words: int = 5           # most words on screen at once
    min_caption_s: float = 0.8   # shorter captions get merged


NEPALI = LanguageProfile(
    code="ne",
    label="Nepali",
    whisper_model="large_nepali_ct2",    # converted from Dragneel/whisper-large-v3-nepali-openslr
    whisper_language="ne",
    use_gemini=True,
    prompt_file="correct_ne.txt",
    font="Noto Sans Devanagari",
    word_timestamps=False,               # this model gave no usable word timing
)

# Placeholder values: English has NOT been tested yet.
ENGLISH = LanguageProfile(
    code="en",
    label="English",
    whisper_model="large-v3",
    whisper_language="en",
    use_gemini=False,
    prompt_file="correct_en.txt",
    font="Noto Sans",
    word_timestamps=True,
)

LANGUAGES = {p.code: p for p in (NEPALI, ENGLISH)}


def get_language(code: str) -> LanguageProfile:
    try:
        return LANGUAGES[code]
    except KeyError:
        raise ValueError(f"unknown language '{code}'; choose from {list(LANGUAGES)}")
