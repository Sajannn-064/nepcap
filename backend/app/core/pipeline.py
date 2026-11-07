"""Runs the stagessi in order. Every stage saves its result in the job folder and i
skipped next time if that file alreadyyy exists (like a build systemm)."""

import os
import time

from .errors import BadTaggedLines, PipelineError, QuotaExceeded
from .languages import LanguageProfile
from .models import load_captions, load_pieces, save_json
from .stages.audio import load_audio, save_wav
from .stages.captions import build_captions
from .stages.correct import DEFAULT_MODEL, call_gemini, correct_pieces, load_prompt
from .stages.draft import draft_pieces, load_model
from .stages.render import build_ass, build_srt, burn_in, preview_frame, video_size
from .stages.vad import find_pieces

STAGES = ("vad", "draft", "correct", "captions", "render")

FILES = {
    "pieces": "pieces.json",
    "draft": "draft.json",
    "corrected": "corrected.json",
    "captions": "captions.json",
    "ass": "captions.ass",
    "srt": "captions.srt",
    "video": "output.mp4",
    "preview": "preview.png",
}


def run_pipeline(video, job_dir, profile: LanguageProfile, device="cpu", beam_size=5,
                 tags_file=None, api_key=None, gemini_model=DEFAULT_MODEL,
                 stop_after="render", burn=True, log=print,
                 load_model_fn=load_model, ask_fn=None, fonts_dir=None,
                 style=None, preview_at=None):
    """Returns a dict with the path of every file the job folder holds."""
    if stop_after not in STAGES:
        raise ValueError(f"stop_after must be one of {STAGES}")
    os.makedirs(job_dir, exist_ok=True)
    paths = {key: os.path.join(job_dir, name) for key, name in FILES.items()}
    memo = {}

    def get_audio():
        if "audio" not in memo:
            memo["audio"] = load_audio(video)
        return memo["audio"]

    def cached(stage, key, load, compute):
        if os.path.isfile(paths[key]):
            log(f"[{stage}] using cached {FILES[key]}")
            return load(paths[key])
        start = time.time()
        result = compute()
        save_json(result, paths[key])
        log(f"[{stage}] done in {time.time() - start:.1f}s")
        return result

    # 1+2. audio -> speech pieces
    pieces = cached("vad", "pieces", load_pieces, lambda: find_pieces(get_audio(), profile))
    log(f"[vad] {len(pieces)} pieces")
    if stop_after == "vad":
        return paths

    # 3. draft text
    def compute_draft():
        if not pieces:
            return []                       # nothing to transcribe: don't even load the model
        model = load_model_fn(profile, device)
        return draft_pieces(model, get_audio(), pieces, profile, beam_size,
                            on_progress=lambda done, total: log(f"[draft] {done}/{total}"))

    draft = cached("draft", "draft", load_pieces, compute_draft)
    if len(draft) != len(pieces):
        raise PipelineError(
            f"{FILES['draft']} has {len(draft)} pieces but the speech detector found {len(pieces)}: "
            f"it was made from a different video or different VAD settings. Delete it and run again.")
    if stop_after == "draft":
        return paths

    # 4. Gemini correction + speaker tags (falls back to the draft text, and is then NOT cached)
    if os.path.isfile(paths["corrected"]):
        log(f"[correct] using cached {FILES['corrected']}")
        corrected = load_pieces(paths["corrected"])
    else:
        corrected = draft
        ask = None
        if not profile.use_gemini:
            log("[correct] this language does not use Gemini: using the draft text")
        elif tags_file:
            def ask(_prompt):
                with open(tags_file, encoding="utf-8") as f:
                    return f.read()
        elif ask_fn is not None:
            ask = ask_fn
        elif api_key:
            wav = os.path.join(job_dir, "audio.wav")
            save_wav(get_audio(), wav)
            def ask(prompt):
                return call_gemini(wav, prompt, api_key, gemini_model)
        else:
            log("[correct] no --tags file and no GEMINI_API_KEY: using the draft text")

        if ask is not None:
            try:
                corrected = correct_pieces(draft, ask, load_prompt(profile))
                save_json(corrected, paths["corrected"])
                log("[correct] done")
            except (BadTaggedLines, QuotaExceeded) as err:
                log(f"[correct] WARNING: {err}. Using the draft text instead.")
    if stop_after == "correct":
        return paths

    # 5. captions
    captions = cached("captions", "captions", load_captions, lambda: build_captions(corrected, profile))
    log(f"[captions] {len(captions)} captions")
    if stop_after == "captions":
        return paths

    # 6. render
    width, height = video_size(video)
    with open(paths["ass"], "w", encoding="utf-8") as f:
        f.write(build_ass(captions, width, height, profile.font, style))
    with open(paths["srt"], "w", encoding="utf-8") as f:
        f.write(build_srt(captions))
    log(f"[render] wrote {FILES['ass']} and {FILES['srt']}")
    if preview_at is not None:      # one frame with the captions on it, to check the look quickly
        preview_frame(video, paths["ass"], preview_at, paths["preview"], fonts_dir=fonts_dir)
        log(f"[render] wrote {FILES['preview']}")
    if burn:
        burn_in(video, paths["ass"], paths["video"], fonts_dir=fonts_dir)
        log(f"[render] wrote {FILES['video']}")
    return paths