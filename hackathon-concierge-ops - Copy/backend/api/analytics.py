import json
from fastapi import APIRouter
from database import get_connection

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("")
def get_analytics():
    conn = get_connection()
    cursor = conn.cursor()

    # Participants
    cursor.execute("SELECT COUNT(*) as total, SUM(CASE WHEN looking_for_team = 1 THEN 1 ELSE 0 END) as looking_team FROM participants")
    part_row = cursor.fetchone()
    total_participants = part_row["total"] if part_row else 0
    looking_team_count = part_row["looking_team"] if part_row and part_row["looking_team"] else 0

    # Role Distribution
    cursor.execute("SELECT role, COUNT(*) as cnt FROM participants GROUP BY role")
    role_distribution = [{"role": r["role"], "count": r["cnt"]} for r in cursor.fetchall()]

    # Teams
    cursor.execute("SELECT COUNT(*) as total FROM teams")
    teams_row = cursor.fetchone()
    total_teams = teams_row["total"] if teams_row else 0

    # Submissions
    cursor.execute("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN submission_status = 'submitted' THEN 1 ELSE 0 END) as completed,
            SUM(CASE WHEN submission_status != 'submitted' THEN 1 ELSE 0 END) as pending,
            AVG(health_score) as avg_health
        FROM submissions
    """)
    sub_row = cursor.fetchone()
    total_submissions = sub_row["total"] if sub_row else 0
    completed_submissions = sub_row["completed"] if sub_row and sub_row["completed"] else 0
    pending_submissions = sub_row["pending"] if sub_row and sub_row["pending"] else 0
    avg_health_score = round(sub_row["avg_health"], 1) if sub_row and sub_row["avg_health"] else 0.0

    # Health Grade Distribution
    cursor.execute("SELECT health_grade, COUNT(*) as cnt FROM submissions GROUP BY health_grade")
    health_distribution = [{"grade": r["health_grade"], "count": r["cnt"]} for r in cursor.fetchall()]

    # Issues
    cursor.execute("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END) as open_count,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) as in_progress_count,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END) as resolved_count
        FROM issues
    """)
    iss_row = cursor.fetchone()
    total_issues = iss_row["total"] if iss_row else 0
    open_issues = iss_row["open_count"] if iss_row and iss_row["open_count"] else 0
    in_progress_issues = iss_row["in_progress_count"] if iss_row and iss_row["in_progress_count"] else 0
    resolved_issues = iss_row["resolved_count"] if iss_row and iss_row["resolved_count"] else 0

    # Issues by Category
    cursor.execute("SELECT category, COUNT(*) as cnt FROM issues GROUP BY category")
    issues_by_category = [{"category": r["category"], "count": r["cnt"]} for r in cursor.fetchall()]

    # Issues by Priority
    cursor.execute("SELECT priority, COUNT(*) as cnt FROM issues GROUP BY priority")
    issues_by_priority = [{"priority": r["priority"], "count": r["cnt"]} for r in cursor.fetchall()]

    # Knowledge Base
    cursor.execute("SELECT COUNT(*) as doc_cnt, SUM(total_chunks) as chunk_cnt, SUM(total_pages) as page_cnt FROM documents WHERE status = 'completed'")
    doc_row = cursor.fetchone()
    total_documents = doc_row["doc_cnt"] if doc_row else 0
    total_chunks = doc_row["chunk_cnt"] if doc_row and doc_row["chunk_cnt"] else 0
    total_pages = doc_row["page_cnt"] if doc_row and doc_row["page_cnt"] else 0

    # Chatbot Questions
    cursor.execute("SELECT COUNT(*) as total_queries, AVG(latency_ms) as avg_latency FROM chat_logs")
    chat_row = cursor.fetchone()
    total_queries = chat_row["total_queries"] if chat_row else 0
    avg_chat_latency = round(chat_row["avg_latency"], 1) if chat_row and chat_row["avg_latency"] else 0.0

    # Recent Activity Feed
    cursor.execute("SELECT * FROM activity_feed ORDER BY created_at DESC LIMIT 12")
    activities = []
    for r in cursor.fetchall():
        activities.append({
            "id": r["id"],
            "type": r["type"],
            "title": r["title"],
            "description": r["description"],
            "meta": json.loads(r["meta_json"]) if r["meta_json"] else {},
            "created_at": r["created_at"]
        })

    conn.close()

    return {
        "overview": {
            "total_participants": total_participants,
            "looking_for_team_count": looking_team_count,
            "total_teams": total_teams,
            "total_submissions": total_submissions,
            "completed_submissions": completed_submissions,
            "pending_submissions": pending_submissions,
            "avg_health_score": avg_health_score,
            "total_issues": total_issues,
            "open_issues": open_issues,
            "in_progress_issues": in_progress_issues,
            "resolved_issues": resolved_issues,
            "total_documents": total_documents,
            "total_chunks": total_chunks,
            "total_pages": total_pages,
            "total_queries": total_queries,
            "avg_chat_latency_ms": avg_chat_latency
        },
        "charts": {
            "role_distribution": role_distribution,
            "health_distribution": health_distribution,
            "issues_by_category": issues_by_category,
            "issues_by_priority": issues_by_priority
        },
        "activity_feed": activities
    }
