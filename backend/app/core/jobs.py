"""Jobs for the web app: a folder per job under data/jobs/<id>/ holding job.json (status),
the uploaded video, and every file the pipeline writes. No web-framework code in here,
so it can be tested on its own.

States:  queued -> running -> ready (editable) <-> rendering,  or  error."""

import json
import os
import re
import shutil
import threading
import time
import traceback
import uuid

from .errors import FfmpegError
from .languages import get_language
from .models import Caption, Word, load_captions
from .pipeline import run_pipeline
from .stages.correct import DEFAULT_MODEL
from .stages.render import build_ass, build_srt, burn_in, preview_frame, video_size
from .styles import get_style, style_from_dict

JOB_FILE = "job.json"
CAPTIONS_FILE = "captions.json"
STYLE_FILE = "style.json"
JOB_ID = re.compile(r"^[0-9a-f]{12}$")
ALLOWED_EXTENSIONS = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".mp3", ".wav", ".m4a")

# file kind -> file name inside the job folder ("video" is the uploaded file, named in job.json)
FILES = {
    "captions": CAPTIONS_FILE,
    "output": "output.mp4",
    "srt": "captions.srt",
    "ass": "captions.ass",
    "preview": "preview.png",
}

_META_LOCK = threading.Lock()   # one writer of job.json at a time
RUN_LOCK = threading.Lock()     # one heavy job (Whisper / FFmpeg) at a time
TAG = re.compile(r"^\[(\w+)\]\s*(.*)$")    # pipeline log lines look like "[draft] 3/29"


# ---------- storage ----------

def _write(path, job):
    tmp = os.path.join(path, JOB_FILE + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=2)
    os.replace(tmp, os.path.join(path, JOB_FILE))


def _read(path):
    with open(os.path.join(path, JOB_FILE), encoding="utf-8") as f:
        return json.load(f)


def job_dir(jobs_dir, job_id):
    """Folder of an existing job. KeyError if the id is malformed or unknown
    (the id check also stops path tricks like '../')."""
    if not JOB_ID.match(job_id):
        raise KeyError(job_id)
    path = os.path.join(jobs_dir, job_id)
    if not os.path.isfile(os.path.join(path, JOB_FILE)):
        raise KeyError(job_id)
    return path


def create_job(jobs_dir, name, lang, device, video_ext):
    job_id = uuid.uuid4().hex[:12]
    path = os.path.join(jobs_dir, job_id)
    os.makedirs(path)
    job = {
        "id": job_id, "name": name, "lang": lang, "device": device,
        "video_file": "video" + video_ext,
        "state": "queued", "stage": "", "message": "waiting to start",
        "error": "", "render_error": "", "warnings": [],
        "created": time.time(), "rendered_at": None,
    }
    _write(path, job)
    return job


def update_job(jobs_dir, job_id, warning=None, **changes):
    """Change fields of job.json (and optionally append one warning). Returns the new job."""
    path = job_dir(jobs_dir, job_id)
    with _META_LOCK:
        job = _read(path)
        job.update(changes)
        if warning and warning not in job["warnings"]:
            job["warnings"].append(warning)
        _write(path, job)
    return job


def file_path(jobs_dir, job_id, kind):
    path = job_dir(jobs_dir, job_id)
    if kind == "video":
        return os.path.join(path, _read(path)["video_file"])
    if kind not in FILES:
        raise KeyError(kind)
    return os.path.join(path, FILES[kind])


def describe(jobs_dir, job_id):
    """job.json plus which files exist right now."""
    path = job_dir(jobs_dir, job_id)
    job = _read(path)
    job["files"] = {kind: os.path.isfile(file_path(jobs_dir, job_id, kind)) for kind in ("video", *FILES)}
    return job


def list_jobs(jobs_dir):
    if not os.path.isdir(jobs_dir):
        return []
    found = []
    for entry in os.listdir(jobs_dir):       # folders made by the command line have no job.json: skipped
        if JOB_ID.match(entry) and os.path.isfile(os.path.join(jobs_dir, entry, JOB_FILE)):
            found.append(describe(jobs_dir, entry))
    return sorted(found, key=lambda j: j["created"], reverse=True)


def delete_job(jobs_dir, job_id):
    shutil.rmtree(job_dir(jobs_dir, job_id))


def mark_interrupted(jobs_dir):
    """Called at server start: a job still 'running' belongs to a server that died."""
    for job in list_jobs(jobs_dir):
        if job["state"] in ("queued", "running"):
            update_job(jobs_dir, job["id"], state="error", error="The server restarted while this job was running. Upload it again.")
        elif job["state"] == "rendering":
            update_job(jobs_dir, job["id"], state="ready", render_error="The server restarted during the render. Render again.")


# ---------- small helpers used by the API ----------

def number_tag_lines(text):
    """Gemini's reply copied out of the AI Studio chat loses its line numbers ('H| text').
    If no line has a number but every line has a speaker, number the non-empty lines 1, 2, 3..."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if lines and all(re.match(r"^\s*\d+\s*\|", ln) for ln in lines):
        return "\n".join(lines) + "\n"
    if lines and all(re.match(r"^\s*[A-Za-z]\s*\|", ln) for ln in lines):
        return "\n".join(f"{i}| {ln.strip()}" for i, ln in enumerate(lines, start=1)) + "\n"
    return text


def normalize_draft(raw):
    """Bytes of an uploaded draft.json -> list of piece dicts. ValueError if it is not one."""
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("the draft file is not valid JSON")
    if not isinstance(data, list) or not all(isinstance(d, dict) and {"start", "end", "text"} <= d.keys() for d in data):
        raise ValueError("the draft file must be a list of {start, end, text} objects")
    return [{"start": float(d["start"]), "end": float(d["end"]), "text": str(d["text"]), "speaker": d.get("speaker", "G")}
            for d in data]


def load_style(path):
    style_path = os.path.join(path, STYLE_FILE)
    if os.path.isfile(style_path):
        with open(style_path, encoding="utf-8") as f:
            return style_from_dict(json.load(f))
    return get_style("classic")


def captions_from_dicts(items):
    return [Caption(c["start"], c["end"], [Word(**w) for w in c["words"]]) for c in items]


def save_project(path, captions, style):
    """Write the edited captions and the style (plain dicts) next to the other job files."""
    for name, data in ((CAPTIONS_FILE, captions), (STYLE_FILE, style)):
        tmp = os.path.join(path, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, os.path.join(path, name))


def _explain(err):
    text = str(err) or type(err).__name__
    if "Invalid model size" in text:
        text += " (the converted Nepali model folder was not found in backend/models/)"
    if isinstance(err, (FileNotFoundError, ValueError)) or err.__class__.__module__.startswith("app."):
        return text
    return f"{type(err).__name__}: {text}"


# ---------- background work ----------

def run_job(jobs_dir, job_id, api_key=None, gemini_model=DEFAULT_MODEL, fonts_dir=None):
    """Runs the pipeline up to the captions, so the person can edit them. Meant for a background thread."""
    path = job_dir(jobs_dir, job_id)
    job = _read(path)

    def log(line):
        match = TAG.match(line)
        changes = {"stage": match.group(1), "message": match.group(2)} if match else {"message": line}
        warning = line.split("WARNING:", 1)[1].strip() if "WARNING:" in line else None
        update_job(jobs_dir, job_id, warning=warning, **changes)

    tags = os.path.join(path, "tags.txt")
    with RUN_LOCK:
        update_job(jobs_dir, job_id, state="running", stage="vad", message="starting")
        try:
            run_pipeline(
                os.path.join(path, job["video_file"]), path, get_language(job["lang"]),
                device=job["device"], beam_size=1 if job["device"] == "cpu" else 5,
                tags_file=tags if os.path.isfile(tags) else None,
                api_key=api_key, gemini_model=gemini_model,
                stop_after="captions", log=log, fonts_dir=fonts_dir)
        except Exception as err:                       # any failure ends in a readable 'error' state
            traceback.print_exc()
            update_job(jobs_dir, job_id, state="error", error=_explain(err))
        else:
            update_job(jobs_dir, job_id, state="ready", stage="captions", message="ready to edit")


def write_subtitles(path, job, fonts_dir=None, burn=True):
    """Build captions.ass / captions.srt from the saved captions and style; burn them in if asked."""
    video = os.path.join(path, job["video_file"])
    captions = load_captions(os.path.join(path, CAPTIONS_FILE))
    style = load_style(path)
    width, height = video_size(video)
    font = get_language(job["lang"]).font
    with open(os.path.join(path, FILES["ass"]), "w", encoding="utf-8") as f:
        f.write(build_ass(captions, width, height, font, style))
    with open(os.path.join(path, FILES["srt"]), "w", encoding="utf-8") as f:
        f.write(build_srt(captions))
    if burn:
        burn_in(video, os.path.join(path, FILES["ass"]), os.path.join(path, FILES["output"]), fonts_dir=fonts_dir)


def run_render(jobs_dir, job_id, fonts_dir=None):
    """Re-renders from the saved captions + style. A failed render (e.g. no libass) does not
    break the job: the person goes back to 'ready' with a message and can still download the .srt/.ass."""
    path = job_dir(jobs_dir, job_id)
    job = _read(path)
    with RUN_LOCK:
        update_job(jobs_dir, job_id, state="rendering", message="rendering the video", render_error="")
        error = ""
        try:
            write_subtitles(path, job, fonts_dir)
        except Exception as err:
            if not isinstance(err, FfmpegError):
                traceback.print_exc()
            error = _explain(err)
        update_job(jobs_dir, job_id, state="ready", message="ready to edit", render_error=error,
                   rendered_at=None if error else time.time())


def make_preview(jobs_dir, job_id, captions, style, at, fonts_dir=None):
    """One frame with the given (possibly unsaved) captions and style. Returns the PNG path or None."""
    path = job_dir(jobs_dir, job_id)
    job = _read(path)
    video = os.path.join(path, job["video_file"])
    width, height = video_size(video)
    ass_path = os.path.join(path, "preview.ass")
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(build_ass(captions, width, height, get_language(job["lang"]).font, style))
    png = os.path.join(path, FILES["preview"])
    if os.path.isfile(png):
        os.remove(png)
    preview_frame(video, ass_path, at, png, fonts_dir=fonts_dir)
    return png if os.path.isfile(png) else None