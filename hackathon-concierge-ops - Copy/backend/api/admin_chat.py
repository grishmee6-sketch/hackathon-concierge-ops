import json
import re
import uuid
import sqlite3
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from database import get_connection, log_activity
from seed_data import seed_database
from submission_health import SubmissionHealthEvaluator
from config import OPENAI_API_KEY, GEMINI_API_KEY

router = APIRouter(prefix="/api/admin/chat", tags=["admin_chat"])

# Safe client initialization
openai_client = None
if OPENAI_API_KEY:
    try:
        from openai import OpenAI
        openai_client = OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        print(f"[ADMIN CHAT] Could not initialize OpenAI client: {e}")

class AdminChatRequest(BaseModel):
    query: str

class AdminChatResponse(BaseModel):
    answer: str
    action_taken: Optional[str] = None

# Tool Definitions
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_database",
            "description": "Execute a read-only SQL SELECT query on the SQLite database to answer questions about teams, events, members, submissions, and issues.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "The SQLite SELECT query to run."
                    }
                },
                "required": ["sql"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_hackathon",
            "description": "Create a new hackathon event.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "The title of the hackathon"},
                    "description": {"type": "string", "description": "Tagline / overview description"},
                    "prize_pool": {"type": "string", "description": "Total prize pool (e.g. '$100,000 USD')"},
                    "status": {"type": "string", "enum": ["active", "upcoming", "completed"]},
                    "start_date": {"type": "string", "description": "ISO format or YYYY-MM-DD HH:MM:SS"},
                    "end_date": {"type": "string", "description": "ISO format or YYYY-MM-DD HH:MM:SS"},
                    "tracks": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Array of track names"
                    },
                    "banner_url": {"type": "string", "description": "Banner image URL (optional)"}
                },
                "required": ["title", "description", "prize_pool", "status", "start_date", "end_date", "tracks"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_hackathon",
            "description": "Update properties of an existing hackathon event.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "The ID of the hackathon to update"},
                    "title": {"type": "string", "description": "New title"},
                    "description": {"type": "string", "description": "New description"},
                    "prize_pool": {"type": "string", "description": "New prize pool"},
                    "status": {"type": "string", "enum": ["active", "upcoming", "completed"]}
                },
                "required": ["id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_hackathon",
            "description": "Remove/delete an existing hackathon event.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "description": "The ID of the hackathon to remove"}
                },
                "required": ["id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "assign_marks",
            "description": "Give marks / assign score and feedback to a team for a particular event.",
            "parameters": {
                "type": "object",
                "properties": {
                    "event_id": {"type": "string", "description": "The ID of the event (optional if team ID is provided)"},
                    "team_id": {"type": "string", "description": "The ID or name of the team to evaluate"},
                    "score": {"type": "number", "description": "Judge score out of 100"},
                    "feedback": {"type": "string", "description": "Feedback or evaluation notes"}
                },
                "required": ["team_id", "score", "feedback"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_submission_status",
            "description": "Update the submission status of a team's project (submitted, approved, rejected, under_review, flagged).",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_id": {"type": "string", "description": "The ID or name of the team"},
                    "status": {"type": "string", "enum": ["submitted", "approved", "rejected", "under_review", "flagged"], "description": "New submission status"}
                },
                "required": ["team_id", "status"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_issue_status",
            "description": "Update an incident/support ticket status, priority, or resolution notes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_id": {"type": "string", "description": "The issue ID (number or string)"},
                    "status": {"type": "string", "enum": ["open", "in_progress", "resolved", "closed"], "description": "New issue status"},
                    "priority": {"type": "string", "enum": ["Critical", "High", "Medium", "Low"], "description": "New priority tier"},
                    "notes": {"type": "string", "description": "Resolution notes or details"}
                },
                "required": ["issue_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_member_to_team",
            "description": "Add a participant member to a team roster.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_id": {"type": "string", "description": "The ID of the team"},
                    "participant_id": {"type": "string", "description": "The ID of the participant to add"}
                },
                "required": ["team_id", "participant_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "remove_member_from_team",
            "description": "Remove a member from a team roster.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_id": {"type": "string", "description": "The ID of the team"},
                    "participant_id": {"type": "string", "description": "The ID of the participant to remove"}
                },
                "required": ["team_id", "participant_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "remove_team_from_event",
            "description": "Disband and delete a team from the hackathon.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_id": {"type": "string", "description": "The ID or name of the team to disband"}
                },
                "required": ["team_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "seed_database_data",
            "description": "Re-seed or reset system database with demo data.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "recalculate_submission_health",
            "description": "Run diagnostic submission health scoring across all submissions.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

def execute_sql_read(sql: str) -> str:
    sql_stripped = sql.strip().upper()
    if not sql_stripped.startswith("SELECT"):
        return "Error: Only SELECT queries are permitted for safety reasons."

    # 1. Alias 'hackathons' table to 'events'
    sql_rewritten = re.sub(r'\bFROM\s+hackathons\b', 'FROM events', sql, flags=re.IGNORECASE)
    sql_rewritten = re.sub(r'\bJOIN\s+hackathons\b', 'JOIN events', sql_rewritten, flags=re.IGNORECASE)

    # 2. Alias 'team_name' in teams table queries to 'name'
    sql_rewritten = re.sub(r'\bteams\.team_name\b', 'teams.name', sql_rewritten, flags=re.IGNORECASE)
    sql_rewritten = re.sub(r'\bWHERE\s+team_name\s*=', 'WHERE name =', sql_rewritten, flags=re.IGNORECASE)
    sql_rewritten = re.sub(r'\bWHERE\s+team_name\s+LIKE\b', 'WHERE name LIKE', sql_rewritten, flags=re.IGNORECASE)

    # 3. Handle flexible name matching for queries like WHERE name = 'Gem' -> WHERE (name = 'Gem' OR name LIKE '%Gem%')
    sql_rewritten = re.sub(r"WHERE\s+([a-zA-Z0-9_\.]*name)\s*=\s*'([a-zA-Z0-9_\-]+)'", r"WHERE (\1 = '\2' OR \1 LIKE '%\2%')", sql_rewritten, flags=re.IGNORECASE)

    # 4. Handle 'leader_name' queries on teams table
    if "leader_name" in sql_rewritten.lower() and "participants" not in sql_rewritten.lower():
        sql_rewritten = re.sub(
            r'SELECT\s+.*leader_name.*\s+FROM\s+teams\s+WHERE\s+([a-zA-Z0-9_\.]+)\s*(=|LIKE)\s*(.+)',
            r"SELECT t.name AS team_name, p.name AS leader_name, p.role AS leader_role, p.email FROM teams t LEFT JOIN participants p ON t.leader_id = p.id WHERE (t.\1 \2 \3 OR t.name LIKE \3)",
            sql_rewritten,
            flags=re.IGNORECASE
        )


    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(sql_rewritten)
        rows = cursor.fetchall()
        result = [dict(r) for r in rows]
        conn.close()
        return json.dumps(result, indent=2)
    except Exception as e:
        return f"Error executing SQL: {e}"


def execute_admin_action(func_name: str, args: dict) -> tuple[str, Optional[str]]:
    """
    Central unified tool runner for admin actions.
    Returns (tool_output_string, action_taken_summary).
    """
    try:
        if func_name == "query_database":
            sql = args.get("sql", "")
            output = execute_sql_read(sql)
            return output, f"Queried Database: {sql}"

        elif func_name == "create_hackathon":
            h_id = f"event_{uuid.uuid4().hex[:8]}"
            slug = h_id
            title = args.get("title", "New Hackathon")
            description = args.get("description", "Hackathon event overview.")
            prize_pool = args.get("prize_pool", "$10,000 USD")
            status = args.get("status", "active")
            start_date = args.get("start_date", datetime.utcnow().isoformat() + "Z")
            end_date = args.get("end_date", datetime.utcnow().isoformat() + "Z")
            tracks = args.get("tracks") or ["AI & Machine Learning", "Web3", "Open Innovation"]
            banner = args.get("banner_url") or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80"
            
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO events (id, title, slug, description, banner_url, start_date, end_date, prize_pool, tracks_json, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (h_id, title, slug, description, banner, start_date, end_date, prize_pool, json.dumps(tracks), status, datetime.utcnow().isoformat() + "Z"))
            conn.commit()
            conn.close()

            log_activity("event_created", f"Event Created: {title}", f"Created event {h_id} via Admin Chatbot.", {"event_id": h_id})
            return f"Successfully created hackathon event '{title}' with ID '{h_id}'.", f"Created Hackathon: {title} ({h_id})"

        elif func_name == "update_hackathon":
            h_id = args.get("id")
            conn = get_connection()
            cursor = conn.cursor()
            updates = []
            params = []
            if "title" in args and args["title"]:
                updates.append("title = ?")
                params.append(args["title"])
            if "description" in args and args["description"]:
                updates.append("description = ?")
                params.append(args["description"])
            if "prize_pool" in args and args["prize_pool"]:
                updates.append("prize_pool = ?")
                params.append(args["prize_pool"])
            if "status" in args and args["status"]:
                updates.append("status = ?")
                params.append(args["status"])

            if not updates:
                conn.close()
                return "No parameters provided to update.", None

            params.append(h_id)
            cursor.execute(f"UPDATE events SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            conn.close()

            log_activity("event_updated", "Event Updated", f"Updated event {h_id} via Admin Chatbot.", {"event_id": h_id})
            return f"Successfully updated hackathon event '{h_id}'.", f"Updated Event: {h_id}"

        elif func_name == "delete_hackathon":
            h_id = args.get("id")
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE id = ?", (h_id,))
            cursor.execute("DELETE FROM event_registrations WHERE event_id = ?", (h_id,))
            conn.commit()
            conn.close()

            log_activity("event_deleted", "Event Deleted", f"Deleted event {h_id} via Admin Chatbot.", {"event_id": h_id})
            return f"Successfully deleted hackathon event '{h_id}'.", f"Deleted Event: {h_id}"

        elif func_name == "assign_marks":
            team_id_raw = str(args.get("team_id", "")).strip()
            score = float(args.get("score", 0))
            feedback = args.get("feedback", "Good effort.")
            event_id = args.get("event_id")

            conn = get_connection()
            cursor = conn.cursor()

            # Find matching team by ID or Name
            cursor.execute("SELECT id, event_id, name FROM teams WHERE id = ? OR name LIKE ?", (team_id_raw, f"%{team_id_raw}%"))
            t_row = cursor.fetchone()
            if not t_row:
                conn.close()
                return f"Could not find team matching '{team_id_raw}'. Please check the team ID/name.", None

            real_team_id = t_row["id"]
            real_event_id = event_id or t_row["event_id"]
            team_name = t_row["name"]

            cursor.execute("UPDATE teams SET judge_score = ?, judge_feedback = ? WHERE id = ?", (score, feedback, real_team_id))
            cursor.execute("UPDATE submissions SET judge_score = ?, judge_feedback = ? WHERE team_id = ?", (score, feedback, real_team_id))
            conn.commit()
            conn.close()

            log_activity("team_scored", "Team Judge Score Updated", f"Awarded {score} pts to {team_name} ({real_team_id}) via Admin Chatbot.", {"team_id": real_team_id, "score": score})
            return f"Successfully assigned score of {score}/100 and feedback to team '{team_name}' ({real_team_id}).", f"Assigned Marks: {team_name} ({score}/100)"

        elif func_name == "update_submission_status":
            team_id_raw = str(args.get("team_id", "")).strip()
            status = args.get("status", "submitted")

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT id, team_id, project_title FROM submissions WHERE team_id = ? OR team_id IN (SELECT id FROM teams WHERE name LIKE ?)", (team_id_raw, f"%{team_id_raw}%"))
            sub_row = cursor.fetchone()
            if not sub_row:
                conn.close()
                return f"No submission found for team '{team_id_raw}'.", None

            sub_id = sub_row["id"]
            proj_title = sub_row["project_title"]
            cursor.execute("UPDATE submissions SET submission_status = ?, updated_at = ? WHERE id = ?", (status, datetime.utcnow().isoformat() + "Z", sub_id))
            conn.commit()
            conn.close()

            log_activity("submission_updated", "Submission Status Updated", f"Updated status to {status} for {proj_title}.", {"submission_id": sub_id, "status": status})
            return f"Updated submission '{proj_title}' status to '{status}'.", f"Updated Submission: {proj_title} -> {status}"

        elif func_name == "update_issue_status":
            issue_id_raw = str(args.get("issue_id", "")).strip()
            status = args.get("status")
            priority = args.get("priority")
            notes = args.get("notes")

            formatted_id = f"iss_{int(issue_id_raw):02d}" if issue_id_raw.isdigit() else issue_id_raw

            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT id, title, status, priority FROM issues WHERE id = ? OR id = ? OR id LIKE ? OR title LIKE ?", 
                (issue_id_raw, formatted_id, f"%{issue_id_raw}%", f"%{issue_id_raw}%")
            )
            issue_row = cursor.fetchone()
            if not issue_row:
                conn.close()
                return f"Issue ticket #{issue_id_raw} not found.", None

            real_issue_id = issue_row["id"]
            issue_title = issue_row["title"]

            updates = []
            params = []
            if status:
                updates.append("status = ?")
                params.append(status)
            if priority:
                updates.append("priority = ?")
                params.append(priority)
            if notes:
                updates.append("resolution_notes = ?")
                params.append(notes)

            if not updates:
                conn.close()
                return f"Issue #{real_issue_id} found, but no status/priority updates were specified.", None

            params.append(real_issue_id)
            cursor.execute(f"UPDATE issues SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            conn.close()

            log_activity("issue_updated", "Issue Updated", f"Updated issue #{real_issue_id} ({issue_title}).", {"issue_id": real_issue_id})
            return f"Successfully updated issue #{real_issue_id} ('{issue_title}').", f"Updated Issue #{real_issue_id}: {status or priority or 'notes'}"


        elif func_name == "add_member_to_team":
            team_id = args.get("team_id")
            part_id = args.get("participant_id")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (team_id, part_id))
            conn.commit()
            conn.close()

            log_activity("team_member_added", "Member Added", f"Added {part_id} to team {team_id}.", {"team_id": team_id, "part_id": part_id})
            return f"Successfully added participant '{part_id}' to team '{team_id}'.", f"Added Member {part_id} to Team {team_id}"

        elif func_name == "remove_member_from_team":
            team_id = args.get("team_id")
            part_id = args.get("participant_id")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE participants SET team_id = NULL, looking_for_team = 1 WHERE id = ? AND team_id = ?", (part_id, team_id))
            conn.commit()
            conn.close()

            log_activity("team_member_removed", "Member Removed", f"Removed {part_id} from team {team_id}.", {"team_id": team_id, "part_id": part_id})
            return f"Successfully removed participant '{part_id}' from team '{team_id}'.", f"Removed Member {part_id} from Team {team_id}"

        elif func_name == "remove_team_from_event":
            team_id_raw = str(args.get("team_id", "")).strip()

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, name FROM teams WHERE id = ? OR name LIKE ?", (team_id_raw, f"%{team_id_raw}%"))
            t_row = cursor.fetchone()
            if not t_row:
                conn.close()
                return f"Team '{team_id_raw}' not found.", None

            team_id = t_row["id"]
            team_name = t_row["name"]

            cursor.execute("UPDATE participants SET team_id = NULL, looking_for_team = 1 WHERE team_id = ?", (team_id,))
            cursor.execute("DELETE FROM teams WHERE id = ?", (team_id,))
            cursor.execute("DELETE FROM submissions WHERE team_id = ?", (team_id,))
            cursor.execute("DELETE FROM team_invitations WHERE team_id = ?", (team_id,))
            conn.commit()
            conn.close()

            log_activity("team_disbanded", "Team Disbanded", f"Disbanded team {team_name} ({team_id}).", {"team_id": team_id})
            return f"Successfully disbanded team '{team_name}' ({team_id}).", f"Disbanded Team: {team_name}"

        elif func_name == "seed_database_data":
            seed_database()
            return "Successfully re-seeded system database with fresh realistic datasets.", "Seeded Database Data"

        elif func_name == "recalculate_submission_health":
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM submissions")
            sub_rows = cursor.fetchall()
            conn.close()

            updated_count = 0
            for r in sub_rows:
                sub_id = r["id"]
                SubmissionHealthEvaluator.evaluate_and_update_db(sub_id)
                updated_count += 1

            return f"Recalculated submission health for {updated_count} submissions.", f"Recalculated Health for {updated_count} Submissions"


        else:
            return f"Unknown tool name '{func_name}'.", None

    except Exception as e:
        print(f"[ADMIN TOOL ERROR] {e}")
        return f"Error executing action {func_name}: {e}", None

def fallback_offline_intent_engine(query_str: str) -> AdminChatResponse:
    """
    Robust rule-based intent execution engine for offline / no-LLM execution.
    Recognizes admin directives and performs tool calls directly.
    """
    q = query_str.strip().lower()

    # 1. Assign Score / Marks
    # Examples: "give team gem 95 marks", "assign 90 score to team gem with feedback great job"
    score_match = re.search(r'(?:give|assign|award|set)\s+(?:team\s+)?([a-zA-Z0-9_\-\s]+?)\s+(?:score|marks|points)?\s*(\d{1,3})\s*(?:marks|points|score)?(?:\s+(?:with|and)?\s*feedback\s+(.+))?', q)
    if not score_match:
        score_match = re.search(r'(?:score|marks|award)\s+(\d{1,3})\s+(?:to|for)\s+(?:team\s+)?([a-zA-Z0-9_\-\s]+?)(?:\s+(?:with|and)?\s*feedback\s+(.+))?$', q)

    if score_match:
        groups = score_match.groups()
        if len(groups) == 3 and groups[0].isdigit():
            score_val = float(groups[0])
            team_str = groups[1].strip()
            fb = groups[2] or "Evaluated by Admin"
        else:
            team_str = groups[0].strip()
            score_val = float(groups[1])
            fb = groups[2] if len(groups) > 2 and groups[2] else "Evaluated by Admin"

        tool_out, action = execute_admin_action("assign_marks", {
            "team_id": team_str,
            "score": score_val,
            "feedback": fb
        })
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 2. Resolve / Update Issue
    # Examples: "resolve issue 1 with notes fixed wifi", "set issue 2 priority to critical", "close issue 3"
    issue_match = re.search(r'(?:resolve|close|update|fix)\s+issue\s*#?(\d+|\w+)(?:\s+with\s+notes?\s+(.+))?', q)
    if issue_match:
        issue_id = issue_match.group(1)
        notes = issue_match.group(2) or "Resolved by Admin via Copilot"
        tool_out, action = execute_admin_action("update_issue_status", {
            "issue_id": issue_id,
            "status": "resolved",
            "notes": notes
        })
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    priority_match = re.search(r'(?:set|change)\s+issue\s*#?(\d+|\w+)\s+priority\s+(?:to\s+)?(critical|high|medium|low)', q)
    if priority_match:
        issue_id = priority_match.group(1)
        prio = priority_match.group(2).capitalize()
        tool_out, action = execute_admin_action("update_issue_status", {
            "issue_id": issue_id,
            "priority": prio
        })
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 3. Submission Status Update
    # Examples: "approve submission team_gem", "reject submission for team alpha", "flag submission team beta"
    sub_status_match = re.search(r'(approve|reject|flag|review)\s+(?:submission|project)?\s*(?:for|team)?\s*([a-zA-Z0-9_\-\s]+)', q)
    if sub_status_match:
        action_word = sub_status_match.group(1)
        team_str = sub_status_match.group(2).strip()
        status_map = {"approve": "approved", "reject": "rejected", "flag": "flagged", "review": "under_review"}
        new_status = status_map.get(action_word, "approved")
        tool_out, action = execute_admin_action("update_submission_status", {
            "team_id": team_str,
            "status": new_status
        })
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 4. Disband / Delete Team
    # Examples: "disband team team_1", "delete team team_gem"
    disband_match = re.search(r'(?:disband|delete|remove)\s+team\s+([a-zA-Z0-9_\-\s]+)', q)
    if disband_match:
        team_str = disband_match.group(1).strip()
        tool_out, action = execute_admin_action("remove_team_from_event", {"team_id": team_str})
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 5. Database Reset / Seed
    if "reseed" in q or "seed data" in q or "reset database" in q:
        tool_out, action = execute_admin_action("seed_database_data", {})
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 6. Recalculate Health
    if "recalculate health" in q or "rescore health" in q or "eval health" in q:
        tool_out, action = execute_admin_action("recalculate_submission_health", {})
        return AdminChatResponse(answer=f"⚡ **Admin Action Complete**\n\n{tool_out}", action_taken=action)

    # 7. Team Leader & Member Queries
    # Examples: "who is leading team gem", "who is the leader of team gem", "who is in team gem"
    leader_match = re.search(r'(?:who\s+is\s+(?:leading|the\s+leader\s+of|in)|leader\s+of)\s+(?:team\s+)?([a-zA-Z0-9_\-\s]+)', q)
    if leader_match:
        team_str = leader_match.group(1).strip()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, leader_id FROM teams WHERE id = ? OR id = ? OR name LIKE ? OR name LIKE ?", 
            (team_str, f"team_{team_str}", f"%{team_str}%", f"Team {team_str}")
        )
        t_row = cursor.fetchone()

        if t_row:
            team_id = t_row["id"]
            team_name = t_row["name"]
            leader_id = t_row["leader_id"]

            cursor.execute("SELECT id, name, role, email FROM participants WHERE team_id = ? OR id = ?", (team_id, leader_id))
            members = [dict(r) for r in cursor.fetchall()]
            conn.close()

            leader_info = next((m for m in members if m["id"] == leader_id or "Lead" in m.get("role", "")), members[0] if members else None)
            leader_name = leader_info["name"] if leader_info else "Unknown"
            leader_role = leader_info["role"] if leader_info else "Team Lead"

            members_list_str = "\n".join([f"- **{m['name']}** ({m['role']})" for m in members])
            ans = f"👑 **Team Leader of {team_name}**: **{leader_name}** ({leader_role})\n\n👥 **Team Members**:\n{members_list_str}"
            return AdminChatResponse(answer=ans, action_taken=f"Queried Team Roster: {team_name}")
        conn.close()


    # 8. Query Database / Counts
    # Examples: "how many teams", "list issues", "show submissions", "count hackathons"
    if "how many teams" in q or "count teams" in q or "total teams" in q:
        tool_out, action = execute_admin_action("query_database", {"sql": "SELECT COUNT(*) as total_teams FROM teams;"})
        return AdminChatResponse(answer=f"📊 **Database Query Result**\n```json\n{tool_out}\n```", action_taken=action)

    if "list issues" in q or "open issues" in q or "show issues" in q:
        tool_out, action = execute_admin_action("query_database", {"sql": "SELECT id, title, category, priority, status FROM issues ORDER BY created_at DESC LIMIT 10;"})
        return AdminChatResponse(answer=f"📋 **Recent Issues & Incidents**\n```json\n{tool_out}\n```", action_taken=action)

    if "show submissions" in q or "list submissions" in q or "health scores" in q:
        tool_out, action = execute_admin_action("query_database", {"sql": "SELECT id, project_title, team_id, submission_status, health_score, judge_score FROM submissions ORDER BY health_score DESC LIMIT 10;"})
        return AdminChatResponse(answer=f"🚀 **Submissions Overview**\n```json\n{tool_out}\n```", action_taken=action)

    if "list hackathons" in q or "show events" in q:
        tool_out, action = execute_admin_action("query_database", {"sql": "SELECT id, title, status, prize_pool, start_date, end_date FROM events;"})
        return AdminChatResponse(answer=f"🏆 **Hackathon Events**\n```json\n{tool_out}\n```", action_taken=action)

    # 8. Default System Status Overview
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM teams")
    teams_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM submissions")
    subs_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM issues WHERE status != 'resolved'")
    open_issues_cnt = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM events")
    events_cnt = cursor.fetchone()[0]
    conn.close()

    default_msg = f"""🤖 **Organizer Admin Copilot Ready**

I can execute administrative operations across your hackathons, teams, scores, and issues.

**Current Operations Telemetry:**
- 🏆 **Active Hackathons:** {events_cnt}
- 👥 **Total Teams:** {teams_cnt}
- 🚀 **Project Submissions:** {subs_cnt}
- ⚠️ **Open Incidents/Issues:** {open_issues_cnt}

**Try asking or instructing me to:**
- `Assign 95 score and feedback 'Great work' to Team Gem`
- `Resolve issue 1 with notes 'Wi-Fi fixed'`
- `Approve submission for Team Gem`
- `Set issue 2 priority to Critical`
- `Show count of registered teams`
- `Disband team team_1`
- `Recalculate submission health`
"""
    return AdminChatResponse(answer=default_msg, action_taken=None)

@router.post("", response_model=AdminChatResponse)
def admin_agent_chat(payload: AdminChatRequest):
    query_str = payload.query.strip()
    if not query_str:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    system_prompt = """You are an agentic admin chatbot for a Hackathon Management System.
You have the power to execute database queries and edit/modify hackathons, teams, members, scores, issues, and submissions.

Database Table Schemas:
1. `events`: id, title, slug, description, banner_url, start_date, end_date, prize_pool, tracks_json, status, created_at. (Note: Table name is `events`, NOT `hackathons`).
2. `teams`: id, event_id, name, track, project_title, description, required_skills_json, leader_id, max_members, judge_score, judge_feedback, created_at. (Note: Team name column is `name`, NOT `team_name`. Team leader column is `leader_id`).
3. `participants`: id, name, email, role, skills_json, interests_json, bio, experience_level, team_id, looking_for_team, avatar_url, created_at.
4. `submissions`: id, event_id, team_id, project_title, tagline, description, tech_stack_json, track, repo_url, demo_url, video_url, submission_status, health_score, health_grade, judge_score, judge_feedback.
5. `issues`: id, title, description, category, priority, status, reported_by, team_name, resolution_notes, created_at.

To find team leader details:
JOIN `participants` ON `teams.leader_id = participants.id`.

Available Tools:
1. `query_database`: Run read-only SELECT queries on SQLite DB.
2. `create_hackathon`: Create a new event.
3. `update_hackathon`: Update event title, prize pool, dates, or status.
4. `delete_hackathon`: Remove event.
5. `assign_marks`: Score a team (out of 100) and provide feedback notes.
6. `update_submission_status`: Set project status (submitted, approved, rejected, under_review, flagged).
7. `update_issue_status`: Update issue ticket status (open, in_progress, resolved, closed), priority (Critical, High, Medium, Low), or resolution notes.
8. `add_member_to_team` / `remove_member_from_team`.
9. `remove_team_from_event`: Disband team.
10. `seed_database_data`: Reset/re-seed database with demo data.
11. `recalculate_submission_health`: Re-run diagnostic health scores.

When the user asks to perform an admin action, call the corresponding tool. After tool execution, summarize the result nicely with markdown."""


    # 1. Try Gemini API if key exists
    if GEMINI_API_KEY:
        try:
            import google.generativeai as genai
            genai.configure(api_key=GEMINI_API_KEY)
            model = genai.GenerativeModel('gemini-1.5-flash')
            res = model.generate_content(f"{system_prompt}\n\nUser request: {query_str}")
            if res.text:
                # Run offline engine check if user prompt contains direct action words to execute tool
                offline_res = fallback_offline_intent_engine(query_str)
                if offline_res.action_taken:
                    return offline_res
                return AdminChatResponse(answer=res.text, action_taken=None)
        except Exception as e:
            print(f"[GEMINI ADAPTER FAIL] {e}")

    # 2. Try OpenAI API if key exists
    if openai_client:
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query_str}
            ]
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto"
            )

            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls

            if tool_calls:
                messages.append(response_message)
                action_taken = None
                for tool_call in tool_calls:
                    func_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)
                    tool_output, act = execute_admin_action(func_name, args)
                    if act:
                        action_taken = act

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": func_name,
                        "content": tool_output
                    })

                second_response = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages
                )
                answer = second_response.choices[0].message.content
                return AdminChatResponse(answer=answer, action_taken=action_taken)
            else:
                return AdminChatResponse(answer=response_message.content, action_taken=None)
        except Exception as e:
            print(f"[OPENAI ADAPTER FAIL] {e}")

    # 3. Zero-Key / Offline Deterministic Intent Engine Fallback
    return fallback_offline_intent_engine(query_str)
