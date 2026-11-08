"""Endpoints for the editor: captions + style (one 'project'), style templates, preview frame."""

import json
import os
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator

from .. import config
from ..core import jobs
from ..core.errors import FfmpegError
from ..core.languages import get_language
from ..core.styles import ANIMATIONS, POSITIONS, get_style, list_styles, style_from_dict, style_to_dict
from .jobs import fonts_dir, get_job

router = APIRouter(prefix="/api")


class WordIn(BaseModel):
    text: str
    speaker: Literal["H", "G", "V"] = "G"
    start: float | None = None
    end: float | None = None


class CaptionIn(BaseModel):
    start: float = Field(ge=0)
    end: float = Field(ge=0)
    words: list[WordIn]

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end <= self.start:
            raise ValueError("a caption must end after it starts")
        return self


class ProjectIn(BaseModel):
    captions: list[CaptionIn]
    style: dict


class PreviewIn(BaseModel):
    at: float = Field(ge=0)
    style: dict
    captions: list[CaptionIn] | None = None       # unsaved edits; if missing the saved captions are used


def check_style(data):
    try:
        return style_from_dict(data)
    except (ValueError, TypeError) as err:
        raise HTTPException(422, f"bad style: {err}")


@router.get("/styles")
def styles():
    return {
        "templates": {name: style_to_dict(get_style(name)) for name in list_styles()},
        "positions": list(POSITIONS),
        "animations": list(ANIMATIONS),
    }


@router.get("/jobs/{job_id}/project")
def get_project(job_id: str):
    job = get_job(job_id)
    if not job["files"]["captions"]:
        raise HTTPException(409, "the captions are not built yet")
    path = jobs.job_dir(config.JOBS_DIR, job_id)
    with open(os.path.join(path, jobs.CAPTIONS_FILE), encoding="utf-8") as f:
        captions = json.load(f)
    return {
        "captions": captions,
        "style": style_to_dict(jobs.load_style(path)),
        "font": get_language(job["lang"]).font,
    }


@router.put("/jobs/{job_id}/project")
def put_project(job_id: str, body: ProjectIn):
    job = get_job(job_id)
    if job["state"] not in ("ready", "rendering"):
        raise HTTPException(409, "the job is not editable right now")
    style = check_style(body.style)
    path = jobs.job_dir(config.JOBS_DIR, job_id)
    jobs.save_project(path, [c.model_dump() for c in body.captions], style_to_dict(style))
    return {"saved": True}


@router.post("/jobs/{job_id}/preview")
def preview(job_id: str, body: PreviewIn):
    job = get_job(job_id)
    style = check_style(body.style)
    if body.captions is not None:
        captions = jobs.captions_from_dicts([c.model_dump() for c in body.captions])
    else:
        if not job["files"]["captions"]:
            raise HTTPException(409, "the captions are not built yet")
        from ..core.models import load_captions
        captions = load_captions(os.path.join(jobs.job_dir(config.JOBS_DIR, job_id), jobs.CAPTIONS_FILE))
    try:
        png = jobs.make_preview(config.JOBS_DIR, job_id, captions, style, body.at, fonts_dir())
    except FfmpegError as err:
        raise HTTPException(501, str(err))
    if png is None:
        raise HTTPException(422, "no video frame at that time")
    return FileResponse(png, media_type="image/png", headers={"Cache-Control": "no-store"})