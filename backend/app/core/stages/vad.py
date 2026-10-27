"""Stage 2: find where speech happens (VAD = voice activity detection).

The VAD returns ranges in SAMPLES. We convert them to seconds once, here,
so every later stage only deals with seconds."""

from faster_whisper.vad import VadOptions, get_speech_timestamps

from ..languages import LanguageProfile
from ..models import Piece
from .audio import SAMPLE_RATE


def samples_to_pieces(chunks, sample_rate: int = SAMPLE_RATE) -> list[Piece]:
    """[{'start': 480000, 'end': 560000}, ...] -> [Piece(30.0, 35.0), ...]"""
    return [
        Piece(start=round(c["start"] / sample_rate, 3),
              end=round(c["end"] / sample_rate, 3))
        for c in chunks
    ]


def find_pieces(audio, profile: LanguageProfile) -> list[Piece]:
    options = VadOptions(
        min_silence_duration_ms=profile.vad_min_silence_ms,
        max_speech_duration_s=profile.vad_max_speech_s,   # long speech gets cut at the quietest spot
    )
    chunks = get_speech_timestamps(audio, options)
    return samples_to_pieces(chunks)

