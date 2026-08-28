import uuid
import json
import time
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Header
from typing import List, Dict, Any, Optional

from database import get_connection, log_activity
from rag_engine import rag_engine, TOP_K_CHUNKS
from api.auth import get_participant_from_token
from submission_health import submission_health_evaluator
from config import OPENAI_API_KEY

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Safe client initialization
openai_client = None
if OPENAI_API_KEY:
    try:
        from openai import OpenAI
        openai_client = OpenAI(api_key=OPENAI_API_KEY)
    except Exception as e:
        print(f"[CHAT AGENT] Could not initialize OpenAI client: {e}")

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    is_grounded: bool
    latency_ms: float
    created_at: str
    action_taken: Optional[str] = None

PARTICIPANT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "register_team",
            "description": "Register a team for a hackathon event. Requires the user to be logged in.",
            "parameters": {
                "type": "object",
                "properties": {
                    "team_name": {"type": "string", "description": "The name of the team to form"},
                    "track": {"type": "string", "description": "The track they are entering (e.g. 'Autonomous AI Agents', 'Developer Tooling & Infra', 'Web3 & DAOs', 'Healthcare & Life Sciences', 'Climate Tech')"},
                    "project_title": {"type": "string", "description": "Title of the project"},
                    "required_skills": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of skills required for joining members (e.g. ['React', 'Python'])"
                    },
                    "description": {"type": "string", "description": "Optional team/project description"},
                    "event_id": {"type": "string", "description": "Event ID, default is 'event_ai_web3_2026'"}
                },
                "required": ["team_name", "track", "project_title", "required_skills"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_grammar_mistakes",
            "description": "Retrieve the current team's project submission and analyze its title, tagline, and description for grammatical errors, spelling mistakes, or clarity issues.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "submit_project_submission",
            "description": "Formally submit the current team's project submission for judging. Requires the user to be logged in.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

def execute_participant_action(func_name: str, args: dict, participant: Optional[Dict[str, Any]], query_str: str) -> tuple[str, Optional[str], List[Dict[str, Any]], bool]:
    """
    Executes participant actions based on the tool called.
    Returns a tuple of (tool_output_string, action_taken_summary, sources, is_grounded).
    """
    now_iso = datetime.utcnow().isoformat() + "Z"

    if not participant:
        return "Error: You must be logged in to perform this action. Please log in using the participant interface at the top right.", None, [], False

    user_id = participant["id"]

    if func_name == "register_team":
        team_name = args.get("team_name", "").strip()
        track = args.get("track", "").strip()
        project_title = args.get("project_title", "").strip()
        required_skills = args.get("required_skills") or []
        description = args.get("description", "").strip()
        event_id = args.get("event_id", "event_ai_web3_2026").strip()

        if not team_name or not track or not project_title:
            return "Error: Missing required fields (team name, track, or project title). Please provide them.", None, [], False

        conn = get_connection()
        cursor = conn.cursor()

        # Check if participant already has a team
        cursor.execute("SELECT team_id FROM participants WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if row and row["team_id"]:
            conn.close()
            return f"Error: You are already in a team (Team ID: {row['team_id']}). You must leave your current team before registering a new one.", None, [], False

        # Check if event exists
        cursor.execute("SELECT id, title FROM events WHERE id = ?", (event_id,))
        evt = cursor.fetchone()
        if not evt:
            # Fallback: check by slug/title
            cursor.execute("SELECT id, title FROM events WHERE slug = ? OR title LIKE ?", (event_id, f"%{event_id}%"))
            evt = cursor.fetchone()
            if not evt:
                conn.close()
                return f"Error: Event '{event_id}' not found.", None, [], False
        
        event_id = evt["id"]
        event_title = evt["title"]

        # Register participant for event if not registered
        cursor.execute("SELECT * FROM event_registrations WHERE event_id = ? AND user_id = ?", (event_id, user_id))
        if not cursor.fetchone():
            reg_id = f"reg_{uuid.uuid4().hex[:8]}"
            cursor.execute("""
                INSERT INTO event_registrations (id, event_id, user_id, team_id, registered_at)
                VALUES (?, ?, ?, NULL, ?)
            """, (reg_id, event_id, user_id, now_iso))

        # Create team
        team_id = f"team_{uuid.uuid4().hex[:8]}"
        cursor.execute("""
            INSERT INTO teams (id, event_id, name, track, project_title, description, required_skills_json, leader_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            team_id, event_id, team_name, track, project_title,
            description, json.dumps(required_skills), user_id, now_iso
        ))

        # Update participant & event registration
        cursor.execute("UPDATE participants SET team_id = ?, looking_for_team = 0 WHERE id = ?", (team_id, user_id))
        cursor.execute("UPDATE event_registrations SET team_id = ? WHERE event_id = ? AND user_id = ?", (team_id, event_id, user_id))

        conn.commit()
        conn.close()

        log_activity("team_created", f"Team Formed: {team_name}", f"Working on '{project_title}' in track {track}.", {"team_id": team_id, "event_id": event_id})
        return f"Success! Formed team **{team_name}** for **{event_title}** working on **{project_title}** under track **{track}**.", f"Registered team '{team_name}'", [], True

    elif func_name == "check_grammar_mistakes":
        conn = get_connection()
        cursor = conn.cursor()

        # Get participant team_id
        cursor.execute("SELECT team_id FROM participants WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row or not row["team_id"]:
            conn.close()
            return "Error: You do not have a team yet. Please register or join a team first.", None, [], False

        team_id = row["team_id"]

        # Get submission
        cursor.execute("SELECT id, project_title, tagline, description FROM submissions WHERE team_id = ?", (team_id,))
        sub = cursor.fetchone()
        conn.close()

        if not sub:
            return "Error: No project submission draft found for your team. Please create a submission in the 'Submissions' tab first.", None, [], False

        title = sub["project_title"]
        tagline = sub["tagline"] or ""
        description = sub["description"] or ""

        # Run LLM review prompt
        grammar_prompt = f"""
        Review the following hackathon project submission details for spelling, grammatical mistakes, structural clarity, and professionalism. List the mistakes you find (if any) and suggest improvements/corrections in a constructive manner using markdown formatting.

        Project Title: {title}
        Tagline: {tagline}
        Description: {description}
        """

        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful copyeditor and writing coach for hackathon submissions."},
                    {"role": "user", "content": grammar_prompt}
                ]
            )
            feedback = response.choices[0].message.content
            return feedback, "Checked submission grammar", [], True
        except Exception as e:
            return f"Error executing grammar check: {e}", None, [], False

    elif func_name == "submit_project_submission":
        conn = get_connection()
        cursor = conn.cursor()

        # Get participant team_id
        cursor.execute("SELECT team_id FROM participants WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row or not row["team_id"]:
            conn.close()
            return "Error: You do not have a team yet. Please register or join a team first.", None, [], False

        team_id = row["team_id"]

        # Get submission
        cursor.execute("SELECT id, project_title, submission_status FROM submissions WHERE team_id = ?", (team_id,))
        sub = cursor.fetchone()

        if not sub:
            conn.close()
            return "Error: No project submission draft found for your team. Please create a submission in the 'Submissions' tab first.", None, [], False

        sub_id = sub["id"]
        title = sub["project_title"]

        if sub["submission_status"] == "submitted":
            conn.close()
            return f"Your project submission '**{title}**' is already submitted!", "Submitted project", [], True

        # Update submission
        cursor.execute("""
            UPDATE submissions
            SET submission_status = 'submitted', submitted_at = ?, updated_at = ?
            WHERE id = ?
        """, (now_iso, now_iso, sub_id))
        conn.commit()
        conn.close()

        # Evaluate health score immediately
        health_result = submission_health_evaluator.evaluate_and_update_db(sub_id)

        log_activity(
            "submission_updated",
            f"Submission Submitted: {title}",
            f"Project formally submitted. Health Score: {health_result['health_score']}/100 ({health_result['health_grade']})",
            {"sub_id": sub_id, "score": health_result["health_score"]}
        )

        return f"Success! Project '**{title}**' has been formally submitted. Diagnostic Health Score: {health_result['health_score']}/100 ({health_result['health_grade']}).", "Submitted project", [], True

    return "Error: Invalid tool call.", None, [], False

@router.post("", response_model=ChatResponse)
def query_ai_concierge(payload: ChatRequest, authorization: Optional[str] = Header(None)):
    query_str = (payload.query or "").strip()
    if not query_str:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    start_time = time.time()
    now_iso = datetime.utcnow().isoformat() + "Z"
    log_id = f"chat_{uuid.uuid4().hex[:10]}"

    # Retrieve current participant from Authorization header
    participant = None
    if authorization:
        try:
            token = authorization.replace("Bearer ", "").strip()
            participant = get_participant_from_token(token)
        except Exception as e:
            print(f"[CHAT AGENT AUTH ERROR] {e}")

    # Try agent tool calling with OpenAI
    if openai_client:
        try:
            SYSTEM_PROMPT = """You are the Hackathon Concierge AI Assistant.
Your primary role is to act as an agent that performs actions for the user:
- If the user asks to register their team or says they want to register for the hackathon/event, you MUST call the `register_team` tool. Do NOT answer with instructions; invoke the tool.
- If the user asks to check spelling/grammar, find grammatical mistakes, or review their submission, you MUST call the `check_grammar_mistakes` tool.
- If the user asks to submit their project, deliverable, or submission, you MUST call the `submit_project_submission` tool.

Rule for Registration:
- The required parameters for `register_team` are: `team_name`, `track`, `project_title`, and `required_skills`.
- If the user's prompt lacks any of these fields, ask them for the missing details.
- If they provide all details, call `register_team` immediately.

If the user query is a general question (e.g. asking about rules, Wi-Fi, schedules, venue, or details not related to the above actions), do NOT call any tool. Simply reply with exactly the phrase: "RAG_FALLBACK"
"""
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": query_str}
            ]
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=PARTICIPANT_TOOLS,
                tool_choice="auto"
            )

            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls

            # Check if LLM indicates fallback or has no tool calls
            is_fallback = (not tool_calls) or ("RAG_FALLBACK" in (response_message.content or ""))

            if not is_fallback:
                answer_text = ""
                action_taken = None
                sources = []
                is_grounded = False

                for tool_call in tool_calls:
                    func_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                    answer_text, action_taken, sources, is_grounded = execute_participant_action(
                        func_name, args, participant, query_str
                    )

                latency_ms = round((time.time() - start_time) * 1000, 2)

                # Save Chat Log
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO chat_logs (id, query, response, sources_json, matched_chunks_count, latency_ms, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    log_id,
                    query_str,
                    answer_text,
                    json.dumps(sources),
                    len(sources),
                    latency_ms,
                    now_iso
                ))
                conn.commit()
                conn.close()

                return {
                    "query": query_str,
                    "answer": answer_text,
                    "sources": sources,
                    "is_grounded": is_grounded,
                    "latency_ms": latency_ms,
                    "created_at": now_iso,
                    "action_taken": action_taken
                }
        except Exception as e:
            print(f"[CHAT AGENT OpenAI FAIL] {e}")

    # Fallback to standard RAG
    relevant_chunks = rag_engine.retrieve_relevant_chunks(query_str, top_k=TOP_K_CHUNKS)
    gen_result = rag_engine.generate_grounded_response(query_str, relevant_chunks)
    latency_ms = round((time.time() - start_time) * 1000, 2)

    # Save Chat Log
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_logs (id, query, response, sources_json, matched_chunks_count, latency_ms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        log_id,
        query_str,
        gen_result["answer"],
        json.dumps(gen_result["sources"]),
        len(relevant_chunks),
        gen_result.get("latency_ms", latency_ms),
        now_iso
    ))
    conn.commit()
    conn.close()

    return {
        "query": query_str,
        "answer": gen_result["answer"],
        "sources": gen_result["sources"],
        "is_grounded": gen_result["is_grounded"],
        "latency_ms": gen_result.get("latency_ms", latency_ms),
        "created_at": now_iso,
        "action_taken": None
    }

@router.get("/history")
def get_chat_history(limit: int = 20):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM chat_logs ORDER BY created_at DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "query": r["query"],
            "response": r["response"],
            "sources": json.loads(r["sources_json"]) if r["sources_json"] else [],
            "matched_chunks_count": r["matched_chunks_count"],
            "latency_ms": r["latency_ms"],
            "created_at": r["created_at"]
        })
    return results

@router.delete("/history")
def clear_chat_history():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_logs")
    conn.commit()
    conn.close()
    return {"success": True, "message": "Chat history cleared."}
