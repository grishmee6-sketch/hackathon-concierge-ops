import sys
from pathlib import Path

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from submission_health import submission_health_evaluator
from database import init_db
from seed_data import seed_database

def run_health_demo():
    print("=" * 70)
    print(" [TEAM GEM] SUBMISSION HEALTH & EVALUATION ENGINE DEMONSTRATION")
    print(" Engineer: Jagana Harika")
    print("=" * 70)

    seed_database()

    # Test Case 1: Complete Submission (Team Gem)
    perfect_sub = {
        "project_title": "Autonomous Hackathon Concierge & Event Operations Agent",
        "tagline": "24/7 AI-powered event concierge with grounded RAG, team matchmaking, and real-time operations telemetry.",
        "description": "Autonomous Hackathon Concierge & Event Operations Agent is a production-grade full-stack operations and participant copilot. It features: 1) True RAG Knowledge System ingesting PDF rulebooks and schedules with page-level source citations and strict zero-hallucination guardrails; 2) Intelligent multi-factor team matchmaking algorithm pairing complementary skills and roles; 3) Automated submission health engine that analyzes completeness, repository integrity, and presentation readiness; 4) Real-time organizer issue management board with triage prioritization; and 5) Live event countdown and telemetry analytics.",
        "tech_stack": ["Python", "FastAPI", "React", "Tailwind CSS", "Vector Search", "SQLite", "PyPDF"],
        "track": "Autonomous AI Agents",
        "repo_url": "https://github.com/team-gem/hackathon-concierge-agent",
        "demo_url": "https://concierge.hackathon-gem.ai",
        "video_url": "https://youtube.com/watch?v=gem-concierge-demo",
        "submission_status": "submitted"
    }
    dummy_members = [{"name": "M1"}, {"name": "M2"}, {"name": "M3"}, {"name": "M4"}]

    res1 = submission_health_evaluator.evaluate(perfect_sub, dummy_members)
    print(f"\n[1] EVALUATION: Perfect Deliverable (Team Gem)")
    print(f"    Health Score: {res1['health_score']}/100 | Grade: {res1['health_grade']}")
    print(f"    Action Items Generated: {len(res1['action_items'])}")
    for k, v in res1['breakdown'].items():
        print(f"      - {k}: {v['score']}/{v['max']} ({'PASSED' if v['passed'] else 'NEEDS ATTENTION'})")

    # Test Case 2: Incomplete Submission Missing Repo & Demo Video
    flawed_sub = {
        "project_title": "Quick Draft Project",
        "tagline": "A cool tool",
        "description": "Just started building an app.",
        "tech_stack": ["Python"],
        "track": "Autonomous AI Agents",
        "repo_url": "", # Missing!
        "demo_url": "",
        "video_url": "", # Missing!
        "submission_status": "draft"
    }
    res2 = submission_health_evaluator.evaluate(flawed_sub, [{"name": "Solo"}])
    print("\n" + "=" * 70)
    print(f"[2] EVALUATION: High-Risk Draft Submission")
    print(f"    Health Score: {res2['health_score']}/100 | Grade: {res2['health_grade']}")
    print(f"    Action Items for Participant:")
    for item in res2['action_items']:
        print(f"      - [{item['severity'].upper()}] ({item['category']}): {item['message']}")

    print("\n[SUCCESS] Submission Health Scorer Demonstration Completed Successfully!")

if __name__ == "__main__":
    run_health_demo()
