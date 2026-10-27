"""Stage 1: decode the audio track of a video (or an audio file) into samples."""

import os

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

def seconds_to_samples(seconds: float) -> int:
    if (seconds <0):
        raise ValueError(f"seconds must be non-negative, got {seconds}")
    return round(seconds * SAMPLE_RATE)

def slice_audio(audio,start,end):
    """Return a slice of the audio array, from start to end seconds."""
    if (start<0 or end<0):
        raise ValueError(f"start and end must be non-negative, got {start} and {end}")
    if (start>=end):
        raise ValueError(f"start must be less than end, got {start} and {end}")
    start_sample = seconds_to_samples(start)
    end_sample = seconds_to_samples(end)
    # audio_word = audio.split()
    last_sample = min(end_sample, len(audio))
    return audio[start_sample:last_sample]

def piece_audio(audio, piece):
    """Return a slice of the audio array, from piece.start to piece.end seconds."""
    return slice_audio(audio, piece.start, piece.end)