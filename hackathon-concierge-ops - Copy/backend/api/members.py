from fastapi import APIRouter

router = APIRouter(prefix="/api/members", tags=["members"])

TEAM_MEMBERS = [
    {
        "id": "niharika_nayak",
        "name": "Niharika Nayak",
        "role_title": "Lead AI & RAG Systems Engineer",
        "avatar": "https://api.dicebear.com/7.x/bottts/svg?seed=Niharika",
        "presentation_folder": "team_presentation/01_niharika_nayak_ai_rag_concierge/",
        "demo_command": "python team_presentation/01_niharika_nayak_ai_rag_concierge/demo_rag_engine.py",
        "key_responsibilities": [
            "End-to-end RAG document ingestion pipeline for multi-page PDFs, TXT, and Markdown",
            "Page-accurate text extraction, semantic chunking with overlap & metadata tracking",
            "Cosine similarity vector search engine with keyword boosting",
            "Strict anti-hallucination verification guardrail and citation referencing"
        ],
        "presentation_highlight": "Engineered the core 24/7 AI Concierge and strict citation retrieval engine ensuring zero false rule claims.",
        "tech_stack": ["FastAPI", "PyPDF", "Vector Search", "Cosine Similarity", "TF-IDF", "Gemini API"]
    },
    {
        "id": "s_grishmee",
        "name": "S Grishmee",
        "role_title": "Lead Matchmaking & Participant Intelligence Engineer",
        "avatar": "https://api.dicebear.com/7.x/bottts/svg?seed=Grishmee",
        "presentation_folder": "team_presentation/02_s_grishmee_team_matcher/",
        "demo_command": "python team_presentation/02_s_grishmee_team_matcher/demo_matcher.py",
        "key_responsibilities": [
            "Multi-factor participant compatibility scoring algorithm (0-100%)",
            "Cross-role synergy matrix (e.g. pairing Frontend with Backend/AI engineers)",
            "Dynamic skill overlap and complementary strength calculation",
            "Personalized teammate recommendation and team formation flow"
        ],
        "presentation_highlight": "Built the intelligent matchmaking algorithm that connects solo hackers into balanced high-performing teams.",
        "tech_stack": ["Python", "Jaccard & Cosine Metrics", "JSON Schemas", "Skill Matrix Analytics"]
    },
    {
        "id": "jagana_harika",
        "name": "Jagana Harika",
        "role_title": "Lead Quality & Submission Evaluation Engineer",
        "avatar": "https://api.dicebear.com/7.x/bottts/svg?seed=Harika",
        "presentation_folder": "team_presentation/03_jagana_harika_submission_health/",
        "demo_command": "python team_presentation/03_jagana_harika_submission_health/demo_health_scorer.py",
        "key_responsibilities": [
            "Multi-vector submission health scoring algorithm (0-100 points)",
            "Automated repository URL validation (GitHub/GitLab format & accessibility)",
            "Video pitch & live demo presence verifier",
            "Actionable warning generation to prevent disqualification before deadline"
        ],
        "presentation_highlight": "Created the submission telemetry engine that guides participants to 100% judging-ready deliverables.",
        "tech_stack": ["FastAPI", "Regex Validation", "Quality Scoring Rules", "Telemetry Analytics"]
    },
    {
        "id": "jigyansa_nayak",
        "name": "Jigyansa Nayak",
        "role_title": "Lead Event Operations & Organizer Analytics Engineer",
        "avatar": "https://api.dicebear.com/7.x/bottts/svg?seed=Jigyansa",
        "presentation_folder": "team_presentation/04_jigyansa_nayak_event_ops_analytics/",
        "demo_command": "python team_presentation/04_jigyansa_nayak_event_ops_analytics/demo_ops_triage.py",
        "key_responsibilities": [
            "Real-time organizer issue management board with priority & status triage",
            "Dynamic live countdown timer and milestone tracking engine",
            "Comprehensive real-time event analytics dashboard & KPI aggregator",
            "Audit trail and activity feed event logger"
        ],
        "presentation_highlight": "Designed the mission-critical event operations center and organizer analytics dashboard.",
        "tech_stack": ["FastAPI", "SQLite Aggregations", "Event Triage Flow", "Real-time Metrics"]
    }
]

@router.get("")
def get_team_members():
    return {
        "team_name": "Gem",
        "project_name": "Autonomous Hackathon Concierge & Event Operations Agent",
        "members": TEAM_MEMBERS
    }
