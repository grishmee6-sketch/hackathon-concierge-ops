import uuid
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional

from database import get_connection, log_activity

router = APIRouter(prefix="/api/issues", tags=["issues"])

class IssueCreate(BaseModel):
    title: str
    description: str
    category: str  # Tech, Mentorship, Team, Submission, Logistics, Rules
    priority: str  # Critical, High, Medium, Low
    reported_by: str
    team_name: Optional[str] = ""

class IssueUpdate(BaseModel):
    status: Optional[str] = None  # Open, In Progress, Resolved
    priority: Optional[str] = None
    category: Optional[str] = None
    resolution_notes: Optional[str] = None

@router.get("")
def list_issues(status: Optional[str] = None, priority: Optional[str] = None, category: Optional[str] = None):
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM issues WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, created_at DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("")
def create_issue(payload: IssueCreate):
    conn = get_connection()
    cursor = conn.cursor()

    issue_id = f"iss_{uuid.uuid4().hex[:8]}"
    now_iso = datetime.utcnow().isoformat() + "Z"

    cursor.execute("""
        INSERT INTO issues (id, title, description, category, priority, status, reported_by, team_name, resolution_notes, resolved_at, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 'Open', ?, ?, NULL, NULL, ?, ?)
    """, (
        issue_id, payload.title, payload.description, payload.category,
        payload.priority, payload.reported_by, payload.team_name,
        now_iso, now_iso
    ))
    conn.commit()
    conn.close()

    log_activity("issue_opened", f"New Issue: {payload.title}", f"Priority: {payload.priority} | Category: {payload.category} | Reported by {payload.reported_by}", {"issue_id": issue_id})

    return {"success": True, "issue_id": issue_id, "message": "Issue logged successfully."}

@router.patch("/{issue_id}")
def update_issue(issue_id: str, payload: IssueUpdate):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM issues WHERE id = ?", (issue_id,))
    issue = cursor.fetchone()
    if not issue:
        conn.close()
        raise HTTPException(status_code=404, detail="Issue not found.")

    now_iso = datetime.utcnow().isoformat() + "Z"
    new_status = payload.status if payload.status is not None else issue["status"]
    new_priority = payload.priority if payload.priority is not None else issue["priority"]
    new_category = payload.category if payload.category is not None else issue["category"]
    new_notes = payload.resolution_notes if payload.resolution_notes is not None else issue["resolution_notes"]
    
    resolved_at = now_iso if new_status == "Resolved" and issue["status"] != "Resolved" else issue["resolved_at"]

    cursor.execute("""
        UPDATE issues
        SET status = ?, priority = ?, category = ?, resolution_notes = ?, resolved_at = ?, updated_at = ?
        WHERE id = ?
    """, (new_status, new_priority, new_category, new_notes, resolved_at, now_iso, issue_id))
    conn.commit()
    conn.close()

    if new_status == "Resolved" and issue["status"] != "Resolved":
        log_activity("issue_resolved", f"Issue Resolved: {issue['title']}", f"Resolved notes: {new_notes or 'Marked resolved by organizer'}", {"issue_id": issue_id})

    return {"success": True, "message": f"Issue {issue_id} updated."}

@router.delete("/{issue_id}")
def delete_issue(issue_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM issues WHERE id = ?", (issue_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": f"Issue {issue_id} deleted."}
