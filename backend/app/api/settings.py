"""Endpoints for the Gemini API key and model name. The key is stored on the server only;
the browser only ever sees a masked version."""
 
import re
 
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
 
from .. import config
from ..core import keystore
 
router = APIRouter(prefix="/api")
 
 
class SettingsIn(BaseModel):
    api_key: str | None = None      # empty / missing = leave the saved key alone
    model: str | None = None
 
 
def summary():
    key = keystore.get_api_key(config.KEYS_FILE)
    return {
        "has_key": bool(key),
        "masked": keystore.mask(key),
        "source": keystore.key_source(config.KEYS_FILE),   # saved / environment / none
        "model": keystore.get_model(config.KEYS_FILE),
    }
 
 
@router.get("/settings")
def get_settings():
    return summary()
 
 
@router.put("/settings")
def put_settings(body: SettingsIn):
    settings = keystore.load_settings(config.KEYS_FILE)
    if body.api_key and body.api_key.strip():
        settings["api_key"] = body.api_key.strip()
    if body.model is not None and body.model.strip():
        if not re.fullmatch(r"[\w.\-]+", body.model.strip()):
            raise HTTPException(422, "model names contain only letters, digits, dots, dashes and underscores")
        settings["model"] = body.model.strip()
    keystore.save_settings(config.KEYS_FILE, settings)
    return summary()
 
 
@router.delete("/settings/key")
def delete_key():
    settings = keystore.load_settings(config.KEYS_FILE)
    settings.pop("api_key", None)
    keystore.save_settings(config.KEYS_FILE, settings)
    return summary()
 