import uuid
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, Field

from database import get_connection, log_activity
from api.auth import get_participant_from_token, verify_organizer_token, ORGANIZER_PASSCODE

router = APIRouter(prefix="/api/events", tags=["Events & Hackathons"])


class EventCreateRequest(BaseModel):
    title: str
    description: str
    banner_url: Optional[str] = None
    start_date: str
    end_date: str
    prize_pool: str
    tracks: List[str]
    status: Optional[str] = "active"
    passcode: str

class EventRegisterRequest(BaseModel):
    user_id: str

@router.get("")
def list_events():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events ORDER BY created_at DESC")
    rows = cursor.fetchall()
    
    events = []
    for r in rows:
        event_id = r["id"]
        # Registration count
        cursor.execute("SELECT COUNT(*) as cnt FROM event_registrations WHERE event_id = ?", (event_id,))
        reg_cnt = cursor.fetchone()["cnt"]
        # Teams count
        cursor.execute("SELECT COUNT(*) as cnt FROM teams WHERE event_id = ?", (event_id,))
        team_cnt = cursor.fetchone()["cnt"]
        
        events.append({
            "id": r["id"],
            "title": r["title"],
            "slug": r["slug"],
            "description": r["description"],
            "banner_url": r["banner_url"] or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80",
            "start_date": r["start_date"],
            "end_date": r["end_date"],
            "prize_pool": r["prize_pool"],
            "tracks": json.loads(r["tracks_json"]),
            "status": r["status"],
            "created_at": r["created_at"],
            "registered_count": reg_cnt,
            "teams_count": team_cnt
        })
    conn.close()
    return events

@router.get("/{event_id}")
def get_event(event_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events WHERE id = ? OR slug = ?", (event_id, event_id))
    r = cursor.fetchone()
    if not r:
        conn.close()
        raise HTTPException(status_code=404, detail="Event not found")
    
    cursor.execute("SELECT COUNT(*) as cnt FROM event_registrations WHERE event_id = ?", (r["id"],))
    reg_cnt = cursor.fetchone()["cnt"]
    cursor.execute("SELECT COUNT(*) as cnt FROM teams WHERE event_id = ?", (r["id"],))
    team_cnt = cursor.fetchone()["cnt"]
    
    event_data = {
        "id": r["id"],
        "title": r["title"],
        "slug": r["slug"],
        "description": r["description"],
        "banner_url": r["banner_url"] or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80",
        "start_date": r["start_date"],
        "end_date": r["end_date"],
        "prize_pool": r["prize_pool"],
        "tracks": json.loads(r["tracks_json"]),
        "status": r["status"],
        "created_at": r["created_at"],
        "registered_count": reg_cnt,
        "teams_count": team_cnt
    }
    conn.close()
    return event_data

@router.post("")
def create_event(req: EventCreateRequest):
    # Verify passcode
    if req.passcode != "gem2026":
        raise HTTPException(status_code=401, detail="Invalid organizer passcode")
    
    event_id = f"event_{uuid.uuid4().hex[:8]}"
    slug = req.title.lower().replace(" ", "-").replace("&", "and")
    now_iso = datetime.utcnow().isoformat() + "Z"
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO events (id, title, slug, description, banner_url, start_date, end_date, prize_pool, tracks_json, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        event_id, req.title, slug, req.description, req.banner_url,
        req.start_date, req.end_date, req.prize_pool, json.dumps(req.tracks),
        req.status or "active", now_iso
    ))
    conn.commit()
    conn.close()
    
    log_activity("event_created", f"New Event: {req.title}", f"Created hackathon event with prize pool {req.prize_pool}", {"event_id": event_id})
    return {"success": True, "message": f"Hackathon '{req.title}' created successfully!", "event_id": event_id}

@router.post("/{event_id}/register")
def register_for_event(event_id: str, req: EventRegisterRequest):
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check event
    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    evt = cursor.fetchone()
    if not evt:
        conn.close()
        raise HTTPException(status_code=404, detail="Event not found")
        
    # Check participant
    cursor.execute("SELECT * FROM participants WHERE id = ?", (req.user_id,))
    part = cursor.fetchone()
    if not part:
        conn.close()
        raise HTTPException(status_code=404, detail="Participant profile not found")
        
    # Check existing registration
    cursor.execute("SELECT * FROM event_registrations WHERE event_id = ? AND user_id = ?", (event_id, req.user_id))
    existing = cursor.fetchone()
    if existing:
        conn.close()
        return {"success": True, "message": f"Already registered for {evt['title']}", "already_registered": True}
        
    reg_id = f"reg_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"
    cursor.execute("""
        INSERT INTO event_registrations (id, event_id, user_id, registered_at)
        VALUES (?, ?, ?, ?)
    """, (reg_id, event_id, req.user_id, now_iso))
    conn.commit()
    conn.close()
    
    log_activity("event_registered", f"{part['name']} registered for {evt['title']}", f"User {part['name']} joined event {evt['title']}", {"event_id": event_id, "user_id": req.user_id})
    return {"success": True, "message": f"Successfully registered for {evt['title']}! 🎉"}

@router.get("/{event_id}/my-status")
def my_event_status(event_id: str, user_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM event_registrations WHERE event_id = ? AND user_id = ?", (event_id, user_id))
    reg = cursor.fetchone()
    
    cursor.execute("SELECT * FROM teams WHERE event_id = ? AND (leader_id = ? OR id IN (SELECT team_id FROM participants WHERE id = ?))", (event_id, user_id, user_id))
    team = cursor.fetchone()
    
    conn.close()
    return {
        "is_registered": bool(reg),
        "team": dict(team) if team else None
    }

@router.get("/user/my-registrations")
def my_registered_events(user_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT e.*, er.registered_at, er.team_id as reg_team_id
        FROM event_registrations er
        JOIN events e ON er.event_id = e.id
        WHERE er.user_id = ?
        ORDER BY er.registered_at DESC
    """, (user_id,))
    rows = cursor.fetchall()
    
    results = []
    for r in rows:
        evt_id = r["id"]
        # Check team for this event
        cursor.execute("SELECT * FROM teams WHERE event_id = ? AND (leader_id = ? OR id IN (SELECT team_id FROM participants WHERE id = ?))", (evt_id, user_id, user_id))
        team = cursor.fetchone()
        
        # Check submission for team/user
        sub = None
        if team:
            cursor.execute("SELECT * FROM submissions WHERE event_id = ? AND team_id = ?", (evt_id, team["id"]))
            sub = cursor.fetchone()
            
        results.append({
            "id": r["id"],
            "title": r["title"],
            "slug": r["slug"],
            "description": r["description"],
            "banner_url": r["banner_url"] or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80",
            "start_date": r["start_date"],
            "end_date": r["end_date"],
            "prize_pool": r["prize_pool"],
            "tracks": json.loads(r["tracks_json"]),
            "status": r["status"],
            "registered_at": r["registered_at"],
            "team": dict(team) if team else None,
            "submission": dict(sub) if sub else None
        })
    conn.close()
    return results

class EventUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    prize_pool: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    tracks: Optional[List[str]] = None
    banner_url: Optional[str] = None
    passcode: Optional[str] = "gem2026"

@router.get("/{event_id}/details")
def get_event_details_admin(event_id: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    evt = cursor.fetchone()
    if not evt:
        conn.close()
        raise HTTPException(status_code=404, detail="Event not found")

    evt_dict = dict(evt)
    evt_dict["tracks"] = json.loads(evt["tracks_json"]) if evt["tracks_json"] else []

    # 1. Fetch registered teams with member rosters
    cursor.execute("SELECT * FROM teams WHERE event_id = ?", (event_id,))
    teams_rows = cursor.fetchall()
    teams = []
    for t in teams_rows:
        t_dict = dict(t)
        cursor.execute("SELECT id, name, email, role, avatar_url, looking_for_team FROM participants WHERE team_id = ?", (t["id"],))
        members = [dict(m) for m in cursor.fetchall()]
        t_dict["members"] = members
        teams.append(t_dict)

    # 2. Fetch submissions for this event
    cursor.execute("""
        SELECT s.*, t.name as team_name
        FROM submissions s
        LEFT JOIN teams t ON s.team_id = t.id
        WHERE s.event_id = ?
        ORDER BY s.health_score DESC
    """, (event_id,))
    sub_rows = cursor.fetchall()
    submissions = []
    for s in sub_rows:
        s_dict = dict(s)
        s_dict["tech_stack"] = json.loads(s["tech_stack_json"]) if s["tech_stack_json"] else []
        s_dict["health_breakdown"] = json.loads(s["health_breakdown_json"]) if s["health_breakdown_json"] else {}
        s_dict["action_items"] = json.loads(s["action_items_json"]) if s["action_items_json"] else []
        submissions.append(s_dict)

    conn.close()
    return {
        "event": evt_dict,
        "teams": teams,
        "submissions": submissions,
        "team_count": len(teams),
        "submission_count": len(submissions)
    }

@router.put("/{event_id}")
def update_event(event_id: str, req: EventUpdateRequest):
    if req.passcode != ORGANIZER_PASSCODE:
        raise HTTPException(status_code=401, detail="Invalid organizer passcode")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
    evt = cursor.fetchone()
    if not evt:
        conn.close()
        raise HTTPException(status_code=404, detail="Event not found")

    title = req.title if req.title is not None else evt["title"]
    description = req.description if req.description is not None else evt["description"]
    prize_pool = req.prize_pool if req.prize_pool is not None else evt["prize_pool"]
    status = req.status if req.status is not None else evt["status"]
    start_date = req.start_date if req.start_date is not None else evt["start_date"]
    end_date = req.end_date if req.end_date is not None else evt["end_date"]
    banner_url = req.banner_url if req.banner_url is not None else evt["banner_url"]
    tracks_json = json.dumps(req.tracks) if req.tracks is not None else evt["tracks_json"]

    cursor.execute("""
        UPDATE events
        SET title = ?, description = ?, prize_pool = ?, status = ?, start_date = ?, end_date = ?, banner_url = ?, tracks_json = ?
        WHERE id = ?
    """, (title, description, prize_pool, status, start_date, end_date, banner_url, tracks_json, event_id))
    conn.commit()
    conn.close()

    log_activity("event_updated", f"Event Updated: {title}", f"Organizer updated hackathon event {event_id}.", {"event_id": event_id})
    return {"success": True, "message": f"Event '{title}' updated successfully!"}

@router.delete("/{event_id}")
def delete_event(event_id: str, passcode: str = "gem2026"):
    if passcode != ORGANIZER_PASSCODE:
        raise HTTPException(status_code=401, detail="Invalid organizer passcode")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
    cursor.execute("DELETE FROM event_registrations WHERE event_id = ?", (event_id,))
    conn.commit()
    conn.close()

    log_activity("event_deleted", f"Event Deleted", f"Organizer deleted event {event_id}.", {"event_id": event_id})
    return {"success": True, "message": "Event deleted successfully."}

class ScoreTeamRequest(BaseModel):
    team_id: str
    score: float
    feedback: Optional[str] = ""
    passcode: str = "gem2026"

@router.post("/{event_id}/score-team")
def score_team_in_event(event_id: str, req: ScoreTeamRequest):
    if req.passcode != ORGANIZER_PASSCODE:
        raise HTTPException(status_code=401, detail="Invalid organizer passcode")

    conn = get_connection()
    cursor = conn.cursor()

    # Update team score
    cursor.execute("UPDATE teams SET judge_score = ?, judge_feedback = ? WHERE id = ? AND event_id = ?", (req.score, req.feedback, req.team_id, event_id))
    # Update submission judge score if exists
    cursor.execute("UPDATE submissions SET judge_score = ?, judge_feedback = ? WHERE team_id = ? AND event_id = ?", (req.score, req.feedback, req.team_id, event_id))
    
    conn.commit()
    conn.close()

    log_activity("team_scored", "Team Judge Score Updated", f"Admin awarded {req.score} points to team {req.team_id} for event {event_id}.", {"event_id": event_id, "team_id": req.team_id, "score": req.score})
    return {"success": True, "message": f"Assigned score of {req.score} to team successfully!"}

@router.get("/{event_id}/leaderboard")
def get_event_leaderboard(event_id: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT t.*, s.project_title as sub_project_title, s.health_score, s.health_grade, s.repo_url, s.demo_url
        FROM teams t
        LEFT JOIN submissions s ON t.id = s.team_id AND s.event_id = ?
        WHERE t.event_id = ?
        ORDER BY (COALESCE(t.judge_score, 0) * 0.7 + COALESCE(s.health_score, 0) * 0.3) DESC, t.judge_score DESC
    """, (event_id, event_id))
    rows = cursor.fetchall()

    leaderboard = []
    rank = 1
    for r in rows:
        t_dict = dict(r)
        # Calculate combined total score
        j_score = float(r["judge_score"] or 0)
        h_score = float(r["health_score"] or 0)
        total_score = round(j_score * 0.7 + h_score * 0.3, 1)

        # Get team members
        cursor.execute("SELECT id, name, role, avatar_url FROM participants WHERE team_id = ?", (r["id"],))
        members = [dict(m) for m in cursor.fetchall()]

        t_dict["rank"] = rank
        t_dict["total_score"] = total_score
        t_dict["judge_score"] = j_score
        t_dict["health_score"] = h_score
        t_dict["members"] = members
        leaderboard.append(t_dict)
        rank += 1

    conn.close()
    return leaderboard

@router.post("/{event_id}/add-team")
def add_team_to_event(event_id: str, team_id: str, passcode: str = "gem2026"):
    if passcode != ORGANIZER_PASSCODE:
        raise HTTPException(status_code=401, detail="Invalid organizer passcode")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE teams SET event_id = ? WHERE id = ?", (event_id, team_id))
    cursor.execute("UPDATE submissions SET event_id = ? WHERE team_id = ?", (event_id, team_id))
    conn.commit()
    conn.close()

    log_activity("team_added_to_event", "Team Added to Event", f"Admin assigned team {team_id} to event {event_id}.", {"event_id": event_id, "team_id": team_id})
    return {"success": True, "message": "Team added to event successfully."}



