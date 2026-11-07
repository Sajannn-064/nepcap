"""Stage 3: rough text for every speech piece, from the Nepali Whisper model."""

import os
from dataclasses import replace

from faster_whisper import WhisperModel

from ..languages import LanguageProfile
from ..models import Piece
from .audio import piece_audio

# backend/models: three folders up from backend/app/core/stages
MODELS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "models"))


def compute_type_for(device):
    """Number format the model should use on this device."""
    if device == "cuda":
        return "float16"
    if device == "cpu":
        return "int8"
    raise ValueError(f"unknown device: {device}")


def resolve_model_path(name, models_dir=MODELS_DIR):
    """A converted model lives in backend/models/<name>; anything else is a name
    that faster-whisper downloads (like "large-v3")."""
    local = os.path.join(models_dir, name)
    return local if os.path.isdir(local) else name


def load_model(profile: LanguageProfile, device="cpu"):
    return WhisperModel(
        resolve_model_path(profile.whisper_model),
        device=device,
        compute_type=compute_type_for(device),   # evaluated first: a bad device fails before loading
    )


def join_segments(segments):
    """Whisper returns a lazy, one-shot stream of segments: loop over it once."""
    parts = [s.text.strip() for s in segments]
    return " ".join(p for p in parts if p)


def transcribe_piece(model, audio, piece, profile, beam_size=5):
    clip = piece_audio(audio, piece)
    segments, _info = model.transcribe(
        clip,
        language=profile.whisper_language,
        vad_filter=False,                   # the VAD already ran
        condition_on_previous_text=False,   # pieces are independent
        beam_size=beam_size,
    )
    return join_segments(segments)


def draft_pieces(model, audio, pieces, profile, beam_size=5, on_progress=None):
    """A NEW list of NEW pieces with `text` filled in. The input is not touched."""
    out = []
    for i, piece in enumerate(pieces, start=1):
        text = transcribe_piece(model, audio, piece, profile, beam_size)
        out.append(replace(piece, text=text))
        if on_progress is not None:
            on_progress(i, len(pieces))
    return out