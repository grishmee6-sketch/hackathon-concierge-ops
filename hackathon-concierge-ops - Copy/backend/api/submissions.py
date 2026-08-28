import uuid
import json
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any, Optional

from database import get_connection, log_activity
from submission_health import submission_health_evaluator

router = APIRouter(prefix="/api/submissions", tags=["submissions"])

class SubmissionCreateOrUpdate(BaseModel):
    team_id: str
    event_id: Optional[str] = "event_ai_web3_2026"
    project_title: str
    tagline: Optional[str] = ""
    description: Optional[str] = ""
    tech_stack: List[str] = []
    track: str
    repo_url: Optional[str] = ""
    demo_url: Optional[str] = ""
    video_url: Optional[str] = ""
    submission_status: Optional[str] = "draft"

@router.get("")
def list_submissions(event_id: Optional[str] = None):
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT s.*, t.name as team_name, e.title as event_title, e.banner_url as event_banner, e.prize_pool as event_prize_pool, e.status as event_status
        FROM submissions s
        LEFT JOIN teams t ON s.team_id = t.id
        LEFT JOIN events e ON s.event_id = e.id
    """
    params = []
    if event_id:
        query += " WHERE s.event_id = ?"
        params.append(event_id)
    query += " ORDER BY s.health_score DESC"

    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        sub_dict = dict(r)
        sub_dict["tech_stack"] = json.loads(r["tech_stack_json"]) if r["tech_stack_json"] else []
        sub_dict["health_breakdown"] = json.loads(r["health_breakdown_json"]) if r["health_breakdown_json"] else {}
        sub_dict["action_items"] = json.loads(r["action_items_json"]) if r["action_items_json"] else []
        results.append(sub_dict)
    return results

@router.get("/{sub_id}")
def get_submission(sub_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, t.name as team_name, e.title as event_title, e.banner_url as event_banner, e.prize_pool as event_prize_pool, e.status as event_status
        FROM submissions s
        LEFT JOIN teams t ON s.team_id = t.id
        LEFT JOIN events e ON s.event_id = e.id
        WHERE s.id = ?
    """, (sub_id,))
    row = cursor.fetchone()
    
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Submission not found.")

    sub_dict = dict(row)
    sub_dict["tech_stack"] = json.loads(row["tech_stack_json"]) if row["tech_stack_json"] else []
    sub_dict["health_breakdown"] = json.loads(row["health_breakdown_json"]) if row["health_breakdown_json"] else {}
    sub_dict["action_items"] = json.loads(row["action_items_json"]) if row["action_items_json"] else []

    # Get team members
    cursor.execute("SELECT * FROM participants WHERE team_id = ?", (sub_dict["team_id"],))
    members = [dict(m) for m in cursor.fetchall()]
    sub_dict["team_members"] = members
    conn.close()

    return sub_dict

@router.post("")
def save_submission(payload: SubmissionCreateOrUpdate):
    conn = get_connection()
    cursor = conn.cursor()

    evt_id = payload.event_id or "event_ai_web3_2026"

    # Check if submission for this team & event already exists
    cursor.execute("SELECT id FROM submissions WHERE team_id = ? AND event_id = ?", (payload.team_id, evt_id))
    existing = cursor.fetchone()
    now_iso = datetime.utcnow().isoformat() + "Z"

    if existing:
        sub_id = existing["id"]
        cursor.execute("""
            UPDATE submissions
            SET project_title = ?, tagline = ?, description = ?, tech_stack_json = ?, track = ?,
                repo_url = ?, demo_url = ?, video_url = ?, submission_status = ?, updated_at = ?, event_id = ?
            WHERE id = ?
        """, (
            payload.project_title, payload.tagline, payload.description,
            json.dumps(payload.tech_stack), payload.track, payload.repo_url,
            payload.demo_url, payload.video_url, payload.submission_status,
            now_iso, evt_id, sub_id
        ))
    else:
        sub_id = f"sub_{uuid.uuid4().hex[:8]}"
        cursor.execute("""
            INSERT INTO submissions (id, event_id, team_id, project_title, tagline, description, tech_stack_json, track, repo_url, demo_url, video_url, submission_status, submitted_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            sub_id, evt_id, payload.team_id, payload.project_title, payload.tagline,
            payload.description, json.dumps(payload.tech_stack), payload.track,
            payload.repo_url, payload.demo_url, payload.video_url,
            payload.submission_status, now_iso if payload.submission_status == "submitted" else None,
            now_iso
        ))


    conn.commit()
    conn.close()

    # Evaluate health score immediately
    health_result = submission_health_evaluator.evaluate_and_update_db(sub_id)

    log_activity(
        "submission_updated",
        f"Submission Saved: {payload.project_title}",
        f"Health Score: {health_result['health_score']}/100 ({health_result['health_grade']})",
        {"sub_id": sub_id, "score": health_result["health_score"]}
    )

    return {
        "success": True,
        "submission_id": sub_id,
        "health": health_result
    }

@router.post("/{sub_id}/evaluate")
def evaluate_submission(sub_id: str):
    result = submission_health_evaluator.evaluate_and_update_db(sub_id)
    return result
