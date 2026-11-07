"""Stage 1: decode the audio track of a video (or an audio file) into samples,
and cut pieces out of it by time."""

import os
import wave

import numpy as np
from faster_whisper.audio import decode_audio

SAMPLE_RATE = 16000   # Whisper and the VAD both expect 16,000 samples per second


def load_audio(path: str):
    """Return the audio as a float array (one number per sample, mono, 16 kHz)."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"input file not found: {path}")
    audio = decode_audio(path, sampling_rate=SAMPLE_RATE)
    if len(audio) == 0:
        raise ValueError(f"no audio could be read from: {path}")
    return audio


def duration_seconds(audio) -> float:
    return len(audio) / SAMPLE_RATE


def seconds_to_sample(seconds):
    """
    Notee:  4.96 s -> sample number 79360. Rounds (does not truncate): 2.01 * 16000
    is 32159.999999999996 in floating point and must give 32160."""
    if seconds < 0:
        raise ValueError("seconds must not be negative")
    return round(seconds * SAMPLE_RATE)


def slice_audio(audio, start, end):
    """The samples between `start` and `end` (seconds). An `end` past the end of
    the audio is clamped; anything that leaves no samples is an error."""
    if start < 0:
        raise ValueError("start must not be negative")
    if end <= start:
        raise ValueError("end must be after start")
    first = seconds_to_sample(start)
    last = min(seconds_to_sample(end), len(audio))
    if first >= last:
        raise ValueError("slice would be empty")
    return audio[first:last]


def piece_audio(audio, piece):
    return slice_audio(audio, piece.start, piece.end)


def save_wav(audio, path: str) -> None:
    """Write mono 16-bit WAV, so the audio can be uploaded to Gemini."""
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(pcm.tobytes())