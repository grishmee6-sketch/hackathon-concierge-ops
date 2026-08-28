import sys
import os
import json
import unittest
from pathlib import Path

# Ensure UTF-8 output encoding on Windows terminals
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Set path to backend
BASE_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from database import init_db, get_connection
from seed_data import seed_database
from rag_engine import rag_engine, FALLBACK_RESPONSE
from team_matcher import team_matcher
from submission_health import submission_health_evaluator
from api.analytics import get_analytics

class TestHackathonConciergeOps(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        print("\n" + "=" * 60)
        print("[TEST SUITE] AUTONOMOUS HACKATHON CONCIERGE & OPS AGENT")
        print("=" * 60)
        init_db()
        seed_database()

    def test_01_database_and_seed_integrity(self):
        """Verify participants, teams, submissions, and issues are seeded properly."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as cnt FROM participants")
        part_cnt = cursor.fetchone()["cnt"]
        self.assertGreaterEqual(part_cnt, 10, "Participants should have at least 10 seeded records")

        cursor.execute("SELECT COUNT(*) as cnt FROM teams")
        team_cnt = cursor.fetchone()["cnt"]
        self.assertGreaterEqual(team_cnt, 2, "Teams should have at least 2 seeded records")

        cursor.execute("SELECT COUNT(*) as cnt FROM documents WHERE status = 'completed'")
        doc_cnt = cursor.fetchone()["cnt"]
        self.assertGreaterEqual(doc_cnt, 2, "Official rulebook and schedule should be indexed")

        cursor.execute("SELECT COUNT(*) as cnt FROM chunks")
        chunk_cnt = cursor.fetchone()["cnt"]
        self.assertGreaterEqual(chunk_cnt, 5, "Vector store should contain indexed chunks")

        conn.close()
        print("  [PASS] Database & Seed Data Integrity Verified")

    def test_02_rag_in_document_queries_with_citations(self):
        """Test RAG retrieval for questions contained in official documents."""
        # Query 1: Max team size
        q1 = "What is the maximum team size allowed?"
        chunks1 = rag_engine.retrieve_relevant_chunks(q1)
        self.assertGreater(len(chunks1), 0, "Should retrieve chunks for team size question")
        res1 = rag_engine.generate_grounded_response(q1, chunks1)
        self.assertTrue(res1["is_grounded"], "Response should be marked grounded")
        self.assertGreater(len(res1["sources"]), 0, "Response must include source citations")
        self.assertIn("Official_Hackathon_Rulebook_2026.txt", res1["sources"][0]["filename"])
        self.assertIn("4", res1["answer"], "Answer must specify 4 participants")

        # Query 2: Judging criteria
        q2 = "What are the judging criteria and point weights?"
        chunks2 = rag_engine.retrieve_relevant_chunks(q2)
        self.assertGreater(len(chunks2), 0, "Should retrieve chunks for judging criteria")
        res2 = rag_engine.generate_grounded_response(q2, chunks2)
        self.assertTrue(res2["is_grounded"])
        self.assertTrue("30" in res2["answer"] or "Points" in res2["answer"] or "Impact" in res2["answer"])

        print("  [PASS] RAG In-Document Queries with Citations Verified")

    def test_03_strict_anti_hallucination_guardrail(self):
        """Test that out-of-document queries strictly return the fallback notice without guessing."""
        q_hallucinate = "Can we use extraterrestrial quantum teleportation to hack from the Moon?"
        chunks = rag_engine.retrieve_relevant_chunks(q_hallucinate)
        res = rag_engine.generate_grounded_response(q_hallucinate, chunks)
        
        self.assertFalse(res["is_grounded"], "Must not be grounded")
        self.assertEqual(res["sources"], [], "No sources should be attached to hallucination test")
        self.assertEqual(res["answer"], FALLBACK_RESPONSE, "Must strictly equal the exact fallback message")
        
        print("  [PASS] Strict Anti-Hallucination Guardrail Verified")

    def test_04_team_matching_algorithm(self):
        """Test compatibility scoring and matchmaking rankings."""
        participants = team_matcher.get_all_participants()
        self.assertGreater(len(participants), 1)

        # Match for Alex Rivera (AI/ML Engineer)
        matches = team_matcher.match_for_participant("part_05", limit=3)
        self.assertGreater(len(matches), 0, "Should find candidate matches")
        
        top_match = matches[0]
        self.assertIn("compatibility_score", top_match)
        self.assertGreater(top_match["compatibility_score"], 0)
        self.assertLessEqual(top_match["compatibility_score"], 100)
        self.assertIn("match_reasons", top_match)
        self.assertGreater(len(top_match["match_reasons"]), 0)

        print("  [PASS] Team Matching Algorithm & Compatibility Scoring Verified")

    def test_05_submission_health_evaluation(self):
        """Test 6-dimensional submission quality evaluator."""
        # Complete Submission (Team Gem)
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
        res_perfect = submission_health_evaluator.evaluate(perfect_sub, [{"name": "M1"}, {"name": "M2"}])
        self.assertGreaterEqual(res_perfect["health_score"], 90)
        self.assertEqual(res_perfect["health_grade"], "Excellent")

        # Flawed Submission (Missing Repo and Demo)
        flawed_sub = {
            "project_title": "Draft Idea",
            "tagline": "Short",
            "description": "Just a small test.",
            "tech_stack": ["Python"],
            "track": "Autonomous AI Agents",
            "repo_url": "",
            "demo_url": "",
            "video_url": ""
        }
        res_flawed = submission_health_evaluator.evaluate(flawed_sub, [])
        self.assertLess(res_flawed["health_score"], 60)
        self.assertIn(res_flawed["health_grade"], ["Needs Attention", "Critical"])
        self.assertGreater(len(res_flawed["action_items"]), 0)

        print("  [PASS] Submission Health Evaluator Verified")

    def test_06_organizer_analytics_aggregation(self):
        """Test real-time calculation of organizer metrics and charts."""
        analytics = get_analytics()
        ov = analytics["overview"]

        self.assertGreater(ov["total_participants"], 0)
        self.assertGreater(ov["total_teams"], 0)
        self.assertGreater(ov["total_submissions"], 0)
        self.assertGreater(ov["total_documents"], 0)
        self.assertGreater(ov["total_chunks"], 0)
        self.assertIn("role_distribution", analytics["charts"])
        self.assertIn("health_distribution", analytics["charts"])

        print("  [PASS] Organizer Analytics Aggregation Verified")

if __name__ == "__main__":
    unittest.main()
