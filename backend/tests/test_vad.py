import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.languages import get_language
from app.core.stages.audio import SAMPLE_RATE, duration_seconds, load_audio
from app.core.stages.vad import find_pieces, samples_to_pieces


def test_samples_to_pieces_converts_to_seconds():
    pieces = samples_to_pieces([{"start": 480000, "end": 560000}, {"start": 0, "end": 79360}])
    assert (pieces[0].start, pieces[0].end) == (30.0, 35.0)
    assert (pieces[1].start, pieces[1].end) == (0.0, 4.96)


def _write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes((samples * 32767).astype(np.int16).tobytes())


def test_load_audio_reads_a_wav(tmp_path):
    p = str(tmp_path / "silence.wav")
    _write_wav(p, np.zeros(SAMPLE_RATE * 2, dtype=np.float32))   # 2 seconds of silence
    audio = load_audio(p)
    assert abs(duration_seconds(audio) - 2.0) < 0.01


def test_silence_has_no_speech(tmp_path):
    p = str(tmp_path / "silence.wav")
    _write_wav(p, np.zeros(SAMPLE_RATE * 3, dtype=np.float32))
    assert find_pieces(load_audio(p), get_language("ne")) == []


def test_missing_file_gives_clear_error():
    try:
        load_audio("does_not_exist.mp4")
        assert False, "should have raised"
    except FileNotFoundError as e:
        assert "not found" in str(e)
