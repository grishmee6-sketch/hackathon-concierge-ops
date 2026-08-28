import json
import os
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter
from typing import Dict, Any, Optional

from config import DEFAULT_HACKATHON_CONFIG, GEMINI_API_KEY, OPENAI_API_KEY
from database import get_connection, log_activity

router = APIRouter(prefix="/api/config", tags=["config"])

class ConfigUpdate(BaseModel):
    deadline: Optional[str] = None
    event_name: Optional[str] = None
    theme: Optional[str] = None
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

@router.get("")
def get_event_config():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value_json FROM settings WHERE key = 'event_config'")
    row = cursor.fetchone()
    conn.close()

    if row:
        cfg = json.loads(row["value_json"])
    else:
        cfg = DEFAULT_HACKATHON_CONFIG.copy()

    # Mask and indicate API status
    cfg["has_gemini_key"] = bool(os.getenv("GEMINI_API_KEY") or cfg.get("gemini_api_key"))
    cfg["has_openai_key"] = bool(os.getenv("OPENAI_API_KEY") or cfg.get("openai_api_key"))
    cfg["ai_mode"] = "Hybrid RAG (Local High-Precision Vector Engine + Optional Cloud Grounding)"
    cfg["server_time_utc"] = datetime.utcnow().isoformat() + "Z"

    return cfg

@router.post("")
def update_event_config(payload: ConfigUpdate):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value_json FROM settings WHERE key = 'event_config'")
    row = cursor.fetchone()

    current_cfg = json.loads(row["value_json"]) if row else DEFAULT_HACKATHON_CONFIG.copy()

    if payload.deadline:
        current_cfg["deadline"] = payload.deadline
    if payload.event_name:
        current_cfg["event_name"] = payload.event_name
    if payload.theme:
        current_cfg["theme"] = payload.theme
    if payload.gemini_api_key is not None:
        current_cfg["gemini_api_key"] = payload.gemini_api_key
        if payload.gemini_api_key:
            os.environ["GEMINI_API_KEY"] = payload.gemini_api_key
    if payload.openai_api_key is not None:
        current_cfg["openai_api_key"] = payload.openai_api_key
        if payload.openai_api_key:
            os.environ["OPENAI_API_KEY"] = payload.openai_api_key

    cursor.execute("""
        INSERT OR REPLACE INTO settings (key, value_json)
        VALUES ('event_config', ?)
    """, (json.dumps(current_cfg),))
    conn.commit()
    conn.close()

    log_activity("config_updated", "Event Configuration Updated", f"Countdown deadline or event settings updated.", {})

    return {"success": True, "message": "Event settings updated successfully.", "config": current_cfg}
