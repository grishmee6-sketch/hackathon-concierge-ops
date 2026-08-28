import uuid
import json
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional

from database import get_connection, log_activity
from team_matcher import team_matcher

router = APIRouter(prefix="/api/teams", tags=["teams"])

class ParticipantCreate(BaseModel):
    name: str
    email: str
    role: str
    skills: List[str]
    interests: List[str]
    bio: Optional[str] = ""
    experience_level: Optional[str] = "Intermediate"
    looking_for_team: Optional[bool] = True

class MatchQuery(BaseModel):
    participant_id: Optional[str] = None
    skills: Optional[List[str]] = []
    role: Optional[str] = None
    track: Optional[str] = None

class TeamCreate(BaseModel):
    name: str
    track: str
    project_title: str
    description: Optional[str] = ""
    required_skills: List[str]
    leader_id: Optional[str] = None
    event_id: Optional[str] = "event_ai_web3_2026"

class SendInviteRequest(BaseModel):
    team_id: str
    recipient_id: str
    sender_id: str

class RespondInviteRequest(BaseModel):
    participant_id: str
    action: str  # accept or decline

class RemoveMemberRequest(BaseModel):
    leader_id: str
    target_member_id: str


@router.get("/participants")
def list_participants(looking_for_team: Optional[bool] = None, role: Optional[str] = None):
    all_parts = team_matcher.get_all_participants()
    filtered = all_parts
    if looking_for_team is not None:
        filtered = [p for p in filtered if p["looking_for_team"] == looking_for_team]
    if role:
        filtered = [p for p in filtered if p["role"].lower() == role.lower()]
    return filtered

@router.post("/participants")
def create_participant(payload: ParticipantCreate):
    conn = get_connection()
    cursor = conn.cursor()
    
    part_id = f"part_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"
    avatar = f"https://api.dicebear.com/7.x/bottts/svg?seed={payload.name.replace(' ', '')}"

    cursor.execute("""
        INSERT INTO participants (id, name, email, role, skills_json, interests_json, bio, experience_level, team_id, looking_for_team, avatar_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
    """, (
        part_id, payload.name, payload.email, payload.role,
        json.dumps(payload.skills), json.dumps(payload.interests),
        payload.bio, payload.experience_level, 1 if payload.looking_for_team else 0,
        avatar, now_iso
    ))
    conn.commit()
    conn.close()

    log_activity("participant_registered", f"New Participant: {payload.name}", f"Registered as {payload.role} looking for a team.", {"part_id": part_id})

    return {"success": True, "participant_id": part_id, "message": "Participant profile created successfully."}

@router.post("/match")
def match_participants(payload: MatchQuery):
    if payload.participant_id:
        matches = team_matcher.match_for_participant(payload.participant_id)
    else:
        matches = team_matcher.search_matches_by_criteria(
            skills=payload.skills or [],
            role=payload.role,
            track=payload.track
        )
    return {"matches": matches, "total_found": len(matches)}

@router.get("")
def list_teams(event_id: Optional[str] = None):
    teams = team_matcher.get_all_teams()
    if event_id:
        teams = [t for t in teams if t.get("event_id") == event_id]
    return teams

@router.post("")
def create_team(payload: TeamCreate):
    conn = get_connection()
    cursor = conn.cursor()

    team_id = f"team_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"
    evt_id = payload.event_id or "event_ai_web3_2026"

    cursor.execute("""
        INSERT INTO teams (id, event_id, name, track, project_title, description, required_skills_json, leader_id, max_members, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 4, ?)
    """, (
        team_id, evt_id, payload.name, payload.track, payload.project_title,
        payload.description, json.dumps(payload.required_skills),
        payload.leader_id, now_iso
    ))

    # If leader_id provided, assign participant to team
    if payload.leader_id:
        cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (team_id, payload.leader_id))
        # Update event registration
        cursor.execute("UPDATE event_registrations SET team_id = ? WHERE event_id = ? AND user_id = ?", (team_id, evt_id, payload.leader_id))

    conn.commit()
    conn.close()

    log_activity("team_created", f"Team Formed: {payload.name}", f"Working on '{payload.project_title}' in track {payload.track}.", {"team_id": team_id, "event_id": evt_id})

    return {"success": True, "team_id": team_id, "message": f"Team '{payload.name}' formed successfully."}

@router.post("/{team_id}/leave")
def leave_team(team_id: str, participant_id: str = Query(...)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE participants SET team_id = NULL, looking_for_team = 1 WHERE id = ? AND team_id = ?", (participant_id, team_id))
    conn.commit()
    conn.close()

    log_activity("team_left", f"Member Left Team", f"Participant {participant_id} left team {team_id}.", {"team_id": team_id, "part_id": participant_id})
    return {"success": True, "message": "Successfully left the team."}

@router.post("/{team_id}/remove-member")
def remove_team_member(team_id: str, payload: RemoveMemberRequest):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
    team = cursor.fetchone()
    if not team:
        conn.close()
        raise HTTPException(status_code=404, detail="Team not found.")

    if team["leader_id"] != payload.leader_id:
        conn.close()
        raise HTTPException(status_code=403, detail="Only the Team Leader can remove members.")

    if payload.target_member_id == team["leader_id"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Team Leader cannot remove themselves. Disband the team instead.")

    cursor.execute("UPDATE participants SET team_id = NULL, looking_for_team = 1 WHERE id = ? AND team_id = ?", (payload.target_member_id, team_id))
    conn.commit()
    conn.close()

    log_activity("team_member_removed", "Member Removed", f"Team leader removed member {payload.target_member_id} from {team['name']}.", {"team_id": team_id, "target": payload.target_member_id})
    return {"success": True, "message": "Member removed from team successfully."}

@router.post("/{team_id}/add-member")
def add_member_to_team(team_id: str, participant_id: str = Query(...)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
    team = cursor.fetchone()
    if not team:
        conn.close()
        raise HTTPException(status_code=404, detail="Team not found.")

    cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (team_id, participant_id))
    conn.commit()
    conn.close()

    log_activity("team_member_added", "Member Added to Team", f"Participant {participant_id} added to team {team['name']}.", {"team_id": team_id, "part_id": participant_id})
    return {"success": True, "message": "Participant added to team successfully."}



@router.delete("/{team_id}")
def delete_team(team_id: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE participants SET team_id = NULL, looking_for_team = 1 WHERE team_id = ?", (team_id,))
    cursor.execute("DELETE FROM teams WHERE id = ?", (team_id,))
    cursor.execute("DELETE FROM team_invitations WHERE team_id = ?", (team_id,))
    conn.commit()
    conn.close()

    log_activity("team_disbanded", f"Team Disbanded", f"Team {team_id} disbanded.", {"team_id": team_id})
    return {"success": True, "message": "Team disbanded successfully."}


@router.post("/{team_id}/join")
def join_team(team_id: str, participant_id: str = Query(...)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
    team = cursor.fetchone()
    if not team:
        conn.close()
        raise HTTPException(status_code=404, detail="Team not found.")

    # Check capacity
    cursor.execute("SELECT COUNT(*) as cnt FROM participants WHERE team_id = ?", (team_id,))
    count_row = cursor.fetchone()
    if count_row["cnt"] >= team["max_members"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Team is already full (max 4 members).")

    cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (team_id, participant_id))
    conn.commit()
    conn.close()

    log_activity("team_joined", f"Member Joined Team", f"Participant {participant_id} joined {team['name']}.", {"team_id": team_id, "part_id": participant_id})

    return {"success": True, "message": f"Successfully joined {team['name']}!"}

# Team Invitation System Routes

@router.post("/invitations/send")
def send_team_invite(payload: SendInviteRequest):
    conn = get_connection()
    cursor = conn.cursor()

    # Get team details
    cursor.execute("SELECT * FROM teams WHERE id = ?", (payload.team_id,))
    team = cursor.fetchone()
    if not team:
        conn.close()
        raise HTTPException(status_code=404, detail="Team not found.")

    # Get sender details
    cursor.execute("SELECT * FROM participants WHERE id = ?", (payload.sender_id,))
    sender = cursor.fetchone()

    # Get recipient details
    cursor.execute("SELECT * FROM participants WHERE id = ?", (payload.recipient_id,))
    recipient = cursor.fetchone()
    if not recipient:
        conn.close()
        raise HTTPException(status_code=404, detail="Recipient participant not found.")

    # Check existing pending invite
    cursor.execute("SELECT id FROM team_invitations WHERE team_id = ? AND recipient_id = ? AND status = 'pending'", (payload.team_id, payload.recipient_id))
    if cursor.fetchone():
        conn.close()
        return {"success": True, "message": f"Invitation is already pending for {recipient['name']}."}

    invite_id = f"inv_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"

    cursor.execute("""
        INSERT INTO team_invitations (id, team_id, team_name, sender_id, sender_name, recipient_id, recipient_email, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
    """, (
        invite_id,
        payload.team_id,
        team["name"],
        payload.sender_id,
        sender["name"] if sender else "Team Leader",
        payload.recipient_id,
        recipient["email"],
        now_iso
    ))
    conn.commit()
    conn.close()

    log_activity("team_invite_sent", f"Team Invitation Sent", f"{sender['name'] if sender else 'Leader'} invited {recipient['name']} to join '{team['name']}'.", {"invite_id": invite_id})

    return {"success": True, "invite_id": invite_id, "message": f"Invitation sent to {recipient['name']}!"}

@router.get("/invitations/my")
def get_my_invitations(participant_id: str = Query(...)):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM team_invitations WHERE recipient_id = ? AND status = 'pending' ORDER BY created_at DESC", (participant_id,))
    rows = cursor.fetchall()
    conn.close()

    invites = [dict(r) for r in rows]
    return {"invitations": invites, "count": len(invites)}

@router.post("/invitations/{invite_id}/respond")
def respond_to_invite(invite_id: str, payload: RespondInviteRequest):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM team_invitations WHERE id = ?", (invite_id,))
    invite = cursor.fetchone()
    if not invite:
        conn.close()
        raise HTTPException(status_code=404, detail="Invitation not found.")

    action = payload.action.lower()
    if action == "accept":
        # Check team capacity
        cursor.execute("SELECT COUNT(*) as cnt FROM participants WHERE team_id = ?", (invite["team_id"],))
        cnt_row = cursor.fetchone()
        cursor.execute("SELECT max_members FROM teams WHERE id = ?", (invite["team_id"],))
        team_row = cursor.fetchone()
        
        max_m = team_row["max_members"] if team_row else 4
        if cnt_row["cnt"] >= max_m:
            conn.close()
            raise HTTPException(status_code=400, detail="Team is already full (max 4 members).")

        cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (invite["team_id"], payload.participant_id))
        cursor.execute("UPDATE team_invitations SET status = 'accepted' WHERE id = ?", (invite_id,))
        conn.commit()
        conn.close()

        log_activity("team_invite_accepted", "Team Invitation Accepted", f"Participant joined team '{invite['team_name']}'.", {"invite_id": invite_id})
        return {"success": True, "message": f"Accepted invitation! You are now part of team '{invite['team_name']}'."}
    else:
        cursor.execute("UPDATE team_invitations SET status = 'declined' WHERE id = ?", (invite_id,))
        conn.commit()
        conn.close()
        return {"success": True, "message": f"Declined invitation to '{invite['team_name']}'."}

@router.get("/invite-link/{team_id}")
def get_team_invite_link(team_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM teams WHERE id = ?", (team_id,))
    team = cursor.fetchone()
    conn.close()

    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")

    invite_url = f"http://localhost:8000/?invite_team={team_id}"
    return {
        "team_id": team_id,
        "team_name": team["name"],
        "invite_url": invite_url
    }

