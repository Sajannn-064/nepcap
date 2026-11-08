"""The web server.   Run from backend/:   uvicorn app.main:app --reload --reload-dir app --port 8000"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config
from .api import jobs as jobs_api
from .api import project as project_api
from .api import settings as settings_api
from .core import jobs


@asynccontextmanager
async def lifespan(_app):
    os.makedirs(config.JOBS_DIR, exist_ok=True)
    jobs.mark_interrupted(config.JOBS_DIR)
    yield


app = FastAPI(title="NepCap", lifespan=lifespan)

# During development the React page runs on :5173 and talks to this server on :8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs_api.router)
app.include_router(project_api.router)
app.include_router(settings_api.router)

# After `npm run build` the finished page is served from here too (one command for the friend's laptop)
if os.path.isdir(config.FRONTEND_DIST):
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")