import sys
import json
from pathlib import Path

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from database import init_db, get_connection
from seed_data import seed_database
from api.analytics import get_analytics

def run_ops_demo():
    print("=" * 70)
    print(" [TEAM GEM] EVENT OPERATIONS & LIVE ANALYTICS DEMONSTRATION")
    print(" Engineer: Jigyansa Nayak")
    print("=" * 70)

    seed_database()

    # 1. Fetch Real Analytics
    analytics_data = get_analytics()
    overview = analytics_data["overview"]

    print("\n[1] REAL-TIME HACKATHON TELEMETRY:")
    print(f"    - Total Registered Participants: {overview['total_participants']} ({overview['looking_for_team_count']} looking for team)")
    print(f"    - Active Teams Formed: {overview['total_teams']}")
    print(f"    - Submissions Tracked: {overview['total_submissions']} (Completed: {overview['completed_submissions']}, Pending: {overview['pending_submissions']})")
    print(f"    - Mean Submission Health Score: {overview['avg_health_score']}/100")
    print(f"    - Knowledge Base Documents Indexed: {overview['total_documents']} ({overview['total_chunks']} total vector chunks)")
    print(f"    - Organizer Issues: {overview['total_issues']} (Open: {overview['open_issues']}, In Progress: {overview['in_progress_issues']}, Resolved: {overview['resolved_issues']})")

    # 2. Live Issues Priority Triage
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM issues ORDER BY CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END")
    issues = [dict(r) for r in cursor.fetchall()]
    conn.close()

    print("\n" + "=" * 70)
    print(f"[2] ORGANIZER ISSUE TRIAGE BOARD ({len(issues)} Issues Active):")
    for iss in issues:
        print(f"    [{iss['priority'].upper()}] ({iss['category']}) - {iss['title']}")
        print(f"       Status: {iss['status']} | Reported By: {iss['reported_by']} ({iss['team_name']})")
        if iss['resolution_notes']:
            print(f"       Resolution Note: {iss['resolution_notes']}")

    # 3. Recent Event Audit Log
    print("\n" + "=" * 70)
    print("[3] RECENT EVENT ACTIVITY LOG STREAM:")
    for act in analytics_data["activity_feed"][:4]:
        print(f"    [{act['created_at'][:19]}] - {act['title']}: {act['description']}")

    print("\n[SUCCESS] Event Operations & Analytics Demonstration Completed Successfully!")

if __name__ == "__main__":
    run_ops_demo()
