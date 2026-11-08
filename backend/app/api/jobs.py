"""Endpoints for jobs: upload, status, files, render, delete."""

import os
import re
import shutil

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from .. import config
from ..core import jobs, keystore
from ..core.languages import LANGUAGES

router = APIRouter(prefix="/api")


def get_job(job_id):
    """The job as a dict, or a 404."""
    try:
        return jobs.describe(config.JOBS_DIR, job_id)
    except KeyError:
        raise HTTPException(404, "job not found")


def fonts_dir():
    return config.FONTS_DIR if os.path.isdir(config.FONTS_DIR) else None


@router.get("/languages")
def languages():
    return [{"code": p.code, "label": p.label, "uses_gemini": p.use_gemini} for p in LANGUAGES.values()]


@router.get("/jobs")
def list_jobs():
    return jobs.list_jobs(config.JOBS_DIR)


@router.post("/jobs", status_code=201)
def create_job(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    lang: str = Form("ne"),
    device: str = Form("cpu"),
    draft: UploadFile | None = File(None),     # optional: a draft.json made elsewhere (e.g. Colab)
    tags: UploadFile | None = File(None),      # optional: Gemini's tagged lines pasted from AI Studio
):
    if lang not in LANGUAGES:
        raise HTTPException(422, f"unknown language '{lang}'")
    if device not in ("cpu", "cuda"):
        raise HTTPException(422, "device must be cpu or cuda")
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in jobs.ALLOWED_EXTENSIONS:
        raise HTTPException(422, f"unsupported file type '{ext}'; use one of {', '.join(jobs.ALLOWED_EXTENSIONS)}")

    # read the optional files first, so a bad one rejects the request before anything is stored
    draft_pieces = None
    if draft is not None and draft.filename:
        try:
            draft_pieces = jobs.normalize_draft(draft.file.read())
        except ValueError as err:
            raise HTTPException(422, str(err))
    tags_text = None
    if tags is not None and tags.filename:
        tags_text = jobs.number_tag_lines(tags.file.read().decode("utf-8-sig", errors="replace"))

    name = re.sub(r"\s+", " ", os.path.splitext(os.path.basename(file.filename))[0]).strip()[:80] or "video"
    job = jobs.create_job(config.JOBS_DIR, name, lang, device, ext)
    path = jobs.job_dir(config.JOBS_DIR, job["id"])
    with open(os.path.join(path, job["video_file"]), "wb") as out:
        shutil.copyfileobj(file.file, out)
    if draft_pieces is not None:
        import json
        with open(os.path.join(path, "draft.json"), "w", encoding="utf-8") as f:
            json.dump(draft_pieces, f, ensure_ascii=False, indent=2)
    if tags_text is not None:
        with open(os.path.join(path, "tags.txt"), "w", encoding="utf-8") as f:
            f.write(tags_text)

    background.add_task(
        jobs.run_job, config.JOBS_DIR, job["id"],
        keystore.get_api_key(config.KEYS_FILE), keystore.get_model(config.KEYS_FILE), fonts_dir())
    return jobs.describe(config.JOBS_DIR, job["id"])


@router.get("/jobs/{job_id}")
def job_status(job_id: str):
    return get_job(job_id)


@router.delete("/jobs/{job_id}", status_code=204)
def delete_job(job_id: str):
    job = get_job(job_id)
    if job["state"] in ("queued", "running", "rendering"):
        raise HTTPException(409, "this job is still working; wait until it finishes")
    jobs.delete_job(config.JOBS_DIR, job_id)


@router.post("/jobs/{job_id}/render", status_code=202)
def render(job_id: str, background: BackgroundTasks):
    job = get_job(job_id)
    if job["state"] != "ready" or not job["files"]["captions"]:
        raise HTTPException(409, "the job must be ready (captions built) before rendering")
    jobs.update_job(config.JOBS_DIR, job_id, state="rendering", message="waiting to render", render_error="")
    background.add_task(jobs.run_render, config.JOBS_DIR, job_id, fonts_dir())
    return get_job(job_id)


DOWNLOAD_NAMES = {"output": "{name}-captioned.mp4", "srt": "{name}.srt", "ass": "{name}.ass"}


@router.get("/jobs/{job_id}/files/{kind}")
def get_file(job_id: str, kind: str, download: bool = False):
    job = get_job(job_id)
    try:
        path = jobs.file_path(config.JOBS_DIR, job_id, kind)
    except KeyError:
        raise HTTPException(404, "unknown file kind")
    if not os.path.isfile(path):
        raise HTTPException(404, f"{kind} does not exist (yet)")
    filename = DOWNLOAD_NAMES[kind].format(name=job["name"]) if download and kind in DOWNLOAD_NAMES else None
    return FileResponse(path, filename=filename)      # Starlette serves Range requests, so the video can seek