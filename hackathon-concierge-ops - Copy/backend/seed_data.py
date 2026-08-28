import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from config import UPLOADS_DIR, DATA_DIR, DEFAULT_HACKATHON_CONFIG
from database import get_connection, init_db, log_activity
from rag_engine import rag_engine
from submission_health import submission_health_evaluator

def seed_database():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    now_iso = datetime.utcnow().isoformat() + "Z"

    # Check if database is already seeded
    cursor.execute("SELECT COUNT(*) as cnt FROM events")
    row = cursor.fetchone()
    if not row or row["cnt"] == 0:
        print("[SEED] Seeding Hackathon Events...")
        events = [
            {
                "id": "event_ai_web3_2026",
                "title": "Global AI & Web3 Innovators Hackathon 2026",
                "slug": "global-ai-web3-2026",
                "description": "Build autonomous AI agents, multi-agent workflows, and decentralized infrastructure with 24/7 grounded RAG copilot support.",
                "banner_url": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=1200&q=80",
                "start_date": "2026-08-25T00:00:00Z",
                "end_date": "2026-08-28T18:00:00Z",
                "prize_pool": "$150,000 USD",
                "tracks": ["Autonomous AI Agents", "Developer Tooling & Infra", "Web3 & DAOs", "Healthcare & Life Sciences", "Climate Tech"],
                "status": "active"
            },
            {
                "id": "event_autonomous_ai_2026",
                "title": "Autonomous Agentic AI Summit 2026",
                "slug": "agentic-ai-summit-2026",
                "description": "Architect self-healing autonomous agents, multi-modal reasoning tools, and real-time operational copilots.",
                "banner_url": "https://images.unsplash.com/photo-1620712943543-bcc4688e7485?w=1200&q=80",
                "start_date": "2026-09-15T09:00:00Z",
                "end_date": "2026-09-18T18:00:00Z",
                "prize_pool": "$75,000 USD",
                "tracks": ["Autonomous AI Agents", "Developer Tooling & Infra"],
                "status": "upcoming"
            },
            {
                "id": "event_defi_2026",
                "title": "DeFi & Smart Contracts Championship 2026",
                "slug": "defi-championship-2026",
                "description": "Create next-gen decentralized finance primitives, automated market makers, and zero-knowledge privacy layers.",
                "banner_url": "https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=1200&q=80",
                "start_date": "2026-10-01T09:00:00Z",
                "end_date": "2026-10-04T18:00:00Z",
                "prize_pool": "$100,000 USD",
                "tracks": ["Web3 & DAOs"],
                "status": "upcoming"
            }
        ]

        for evt in events:
            cursor.execute("""
                INSERT INTO events (id, title, slug, description, banner_url, start_date, end_date, prize_pool, tracks_json, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                evt["id"], evt["title"], evt["slug"], evt["description"], evt["banner_url"],
                evt["start_date"], evt["end_date"], evt["prize_pool"], json.dumps(evt["tracks"]),
                evt["status"], now_iso
            ))
        conn.commit()

    # Check if database is already seeded with participants
    cursor.execute("SELECT COUNT(*) as cnt FROM participants")
    row = cursor.fetchone()
    if row and row["cnt"] > 0:
        print("[SEED] Database participants already populated. Skipping duplicate seed.")
        conn.close()
        return

    print("[SEED] Seeding Hackathon Participants...")

    participants = [
        {
            "id": "part_01",
            "name": "Niharika Nayak",
            "email": "niharika@hackathon-gem.ai",
            "role": "AI/ML Engineer",
            "skills": ["Python", "PyTorch", "RAG", "FastAPI", "LangChain", "Vector DBs", "LLM Fine-tuning"],
            "interests": ["Autonomous AI Agents", "Developer Tooling & Infra"],
            "bio": "AI Researcher specializing in grounded retrieval-augmented generation and autonomous agent orchestration.",
            "experience_level": "Expert",
            "team_id": "team_gem",
            "looking_for_team": 0,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Niharika"
        },
        {
            "id": "part_02",
            "name": "S Grishmee",
            "email": "grishmee@hackathon-gem.ai",
            "role": "Full Stack Developer",
            "skills": ["React", "TypeScript", "Tailwind CSS", "Python", "Data Science", "PostgreSQL"],
            "interests": ["Autonomous AI Agents", "Healthcare & Life Sciences"],
            "bio": "Full-stack builder passionate about matchmaking algorithms, interactive visualizations, and user-centric web apps.",
            "experience_level": "Advanced",
            "team_id": "team_gem",
            "looking_for_team": 0,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Grishmee"
        },
        {
            "id": "part_03",
            "name": "Jagana Harika",
            "email": "harika@hackathon-gem.ai",
            "role": "Backend Developer",
            "skills": ["Python", "FastAPI", "Docker", "Redis", "System Design", "CI/CD", "Automated QA"],
            "interests": ["Developer Tooling & Infra", "Climate Tech & Smart Cities"],
            "bio": "Cloud and backend engineer focused on automated evaluation pipelines, code health telemetry, and microservices.",
            "experience_level": "Advanced",
            "team_id": "team_gem",
            "looking_for_team": 0,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Harika"
        },
        {
            "id": "part_04",
            "name": "Jigyansa Nayak",
            "email": "jigyansa@hackathon-gem.ai",
            "role": "UI/UX Designer",
            "skills": ["Figma", "UI/UX Architecture", "React", "Event Operations", "Data Analytics", "Design Systems"],
            "interests": ["Autonomous AI Agents", "Decentralized Systems & Web3"],
            "bio": "Product and operations designer crafting high-polish command centers, telemetry dashboards, and smooth developer journeys.",
            "experience_level": "Expert",
            "team_id": "team_gem",
            "looking_for_team": 0,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Jigyansa"
        },
        {
            "id": "part_05",
            "name": "Alex Rivera",
            "email": "alex.r@solocode.io",
            "role": "AI/ML Engineer",
            "skills": ["Python", "TensorFlow", "Transformers", "Computer Vision", "CUDA"],
            "interests": ["Healthcare & Life Sciences", "Autonomous AI Agents"],
            "bio": "ML engineer building multimodal diagnostic copilots for clinical trial automation.",
            "experience_level": "Advanced",
            "team_id": None,
            "looking_for_team": 1,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Alex"
        },
        {
            "id": "part_06",
            "name": "Elena Rostova",
            "email": "elena.rostova@devnet.org",
            "role": "Frontend Developer",
            "skills": ["React", "Next.js", "Three.js", "Tailwind CSS", "GraphQL"],
            "interests": ["Developer Tooling & Infra", "Climate Tech & Smart Cities"],
            "bio": "Creative frontend developer crafting immersive web graphics and rapid interactive dashboards.",
            "experience_level": "Intermediate",
            "team_id": None,
            "looking_for_team": 1,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Elena"
        },
        {
            "id": "part_07",
            "name": "Marcus Vance",
            "email": "marcus.v@blockwave.co",
            "role": "Blockchain Developer",
            "skills": ["Solidity", "Rust", "EVM", "Web3.js", "Smart Contracts", "Security Auditing"],
            "interests": ["Decentralized Systems & Web3"],
            "bio": "Smart contract architect exploring decentralized autonomous agent coordination and escrow protocols.",
            "experience_level": "Expert",
            "team_id": "team_crypto_agent",
            "looking_for_team": 0,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Marcus"
        },
        {
            "id": "part_08",
            "name": "Sophia Chen",
            "email": "sophia.chen@climatepulse.org",
            "role": "Product Manager",
            "skills": ["Product Strategy", "Agile", "User Research", "Python", "SQL", "Roadmapping"],
            "interests": ["Climate Tech & Smart Cities", "Autonomous AI Agents"],
            "bio": "Technical PM passionate about carbon accounting telemetry and smart grid optimization.",
            "experience_level": "Intermediate",
            "team_id": None,
            "looking_for_team": 1,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Sophia"
        },
        {
            "id": "part_09",
            "name": "David Kim",
            "email": "david.k@sysops.tech",
            "role": "Backend Developer",
            "skills": ["Go", "Kubernetes", "gRPC", "PostgreSQL", "Kafka", "Prometheus"],
            "interests": ["Developer Tooling & Infra"],
            "bio": "Distributed systems engineer building resilient streaming backends and agent monitoring pipelines.",
            "experience_level": "Advanced",
            "team_id": None,
            "looking_for_team": 1,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=David"
        },
        {
            "id": "part_10",
            "name": "Priya Sharma",
            "email": "priya.s@designai.in",
            "role": "UI/UX Designer",
            "skills": ["Figma", "Design Systems", "Prototyping", "User Testing", "Tailwind CSS"],
            "interests": ["Autonomous AI Agents", "Healthcare & Life Sciences"],
            "bio": "Product designer crafting accessible conversational AI experiences and mobile-first portals.",
            "experience_level": "Intermediate",
            "team_id": None,
            "looking_for_team": 1,
            "avatar_url": "https://api.dicebear.com/7.x/bottts/svg?seed=Priya"
        }
    ]

    from api.auth import hash_password
    default_pwd_hash = hash_password("hackathon2026")

    for p in participants:
        cursor.execute("""
            INSERT INTO participants (id, name, email, password_hash, role, skills_json, interests_json, bio, experience_level, team_id, looking_for_team, avatar_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p["id"], p["name"], p["email"], default_pwd_hash, p["role"],
            json.dumps(p["skills"]), json.dumps(p["interests"]),
            p["bio"], p["experience_level"], p["team_id"],
            p["looking_for_team"], p["avatar_url"], now_iso
        ))


    print("[SEED] Seeding Hackathon Teams...")
    teams = [
        {
            "id": "team_gem",
            "name": "Team Gem",
            "track": "Autonomous AI Agents",
            "project_title": "Autonomous Hackathon Concierge & Event Operations Agent",
            "description": "An end-to-end intelligent agentic operations center that assists participants with 24/7 grounded RAG intelligence, matchmaking, automated submission telemetry, and organizer issue triage.",
            "required_skills": ["Python", "FastAPI", "React", "RAG", "UI/UX"],
            "leader_id": "part_01",
            "max_members": 4
        },
        {
            "id": "team_crypto_agent",
            "name": "CipherGuardians",
            "track": "Decentralized Systems & Web3",
            "project_title": "Autonomous Smart-Contract Bounty Dispatcher",
            "description": "An autonomous AI escrow agent that evaluates code pull requests and dispatches on-chain bounty payouts automatically.",
            "required_skills": ["Solidity", "Rust", "Web3.js", "Python"],
            "leader_id": "part_07",
            "max_members": 4
        }
    ]

    for t in teams:
        cursor.execute("""
            INSERT INTO teams (id, name, track, project_title, description, required_skills_json, leader_id, max_members, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            t["id"], t["name"], t["track"], t["project_title"],
            t["description"], json.dumps(t["required_skills"]),
            t["leader_id"], t["max_members"], now_iso
        ))

    print("[SEED] Seeding Submissions...")
    submissions = [
        {
            "id": "sub_01",
            "team_id": "team_gem",
            "project_title": "Autonomous Hackathon Concierge & Event Operations Agent",
            "tagline": "24/7 AI-powered event concierge with grounded RAG, team matchmaking, and real-time operations telemetry.",
            "description": "Autonomous Hackathon Concierge & Event Operations Agent is a production-grade full-stack operations and participant copilot. It features: 1) True RAG Knowledge System ingesting PDF rulebooks and schedules with page-level source citations and strict zero-hallucination guardrails; 2) Intelligent multi-factor team matchmaking algorithm pairing complementary skills and roles; 3) Automated submission health engine that analyzes completeness, repository integrity, and presentation readiness; 4) Real-time organizer issue management board with triage prioritization; and 5) Live event countdown and telemetry analytics.",
            "tech_stack": ["Python", "FastAPI", "React", "Tailwind CSS", "Vector Search", "SQLite", "PyPDF"],
            "track": "Autonomous AI Agents",
            "repo_url": "https://github.com/team-gem/hackathon-concierge-agent",
            "demo_url": "https://concierge.hackathon-gem.ai",
            "video_url": "https://youtube.com/watch?v=gem-concierge-demo",
            "submission_status": "submitted",
            "submitted_at": now_iso,
            "updated_at": now_iso
        },
        {
            "id": "sub_02",
            "team_id": "team_crypto_agent",
            "project_title": "Autonomous Smart-Contract Bounty Dispatcher",
            "tagline": "Automating Web3 bounty validation through autonomous agents.",
            "description": "An autonomous AI escrow agent that reviews GitHub pull requests against smart contract formal verification specifications and triggers Ethereum transaction payouts.",
            "tech_stack": ["Solidity", "Rust", "Python"],
            "track": "Decentralized Systems & Web3",
            "repo_url": "https://github.com/cipherguardians/bounty-agent",
            "demo_url": "https://bounty-agent.dev",
            "video_url": "",  # Missing video -> tests health scorer
            "submission_status": "under_review",
            "submitted_at": now_iso,
            "updated_at": now_iso
        },
        {
            "id": "sub_03",
            "team_id": "team_solo_draft",
            "project_title": "EcoPulse Smart Meter Agent",
            "tagline": "AI energy balancing for neighborhood microgrids.",
            "description": "A draft concept for smart meter telemetry and solar power optimization.",
            "tech_stack": ["Python"],
            "track": "Climate Tech & Smart Cities",
            "repo_url": "",  # Missing repo -> tests health scorer
            "demo_url": "",
            "video_url": "",
            "submission_status": "draft",
            "submitted_at": None,
            "updated_at": now_iso
        }
    ]

    for s in submissions:
        cursor.execute("""
            INSERT INTO submissions (id, team_id, project_title, tagline, description, tech_stack_json, track, repo_url, demo_url, video_url, submission_status, submitted_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            s["id"], s["team_id"], s["project_title"], s["tagline"],
            s["description"], json.dumps(s["tech_stack"]), s["track"],
            s["repo_url"], s["demo_url"], s["video_url"], s["submission_status"],
            s["submitted_at"], s["updated_at"]
        ))

    print("[SEED] Seeding Organizer Issues...")
    issues = [
        {
            "id": "iss_01",
            "title": "Main Stage Projector HDMI Cable Flashing",
            "description": "The HDMI cable at Main Stage podium 2 is losing signal intermittently during mentor office hours.",
            "category": "Logistics",
            "priority": "High",
            "status": "In Progress",
            "reported_by": "Mentor Sarah",
            "team_name": "Stage AV Ops",
            "resolution_notes": "AV team dispatched with fresh 4K braided HDMI replacements."
        },
        {
            "id": "iss_02",
            "title": "Need Mentor in Track: Autonomous AI Agents (FastAPI/LangChain)",
            "description": "Team NeuralSync is looking for guidance on optimizing asynchronous vector retrieval concurrency.",
            "category": "Mentorship",
            "priority": "Medium",
            "status": "Open",
            "reported_by": "Alex Rivera",
            "team_name": "NeuralSync",
            "resolution_notes": None
        },
        {
            "id": "iss_03",
            "title": "Submission Video Link Access Permissions Check",
            "description": "Participant wants to verify if Google Drive private links are allowed or if YouTube/Loom is required.",
            "category": "Submission",
            "priority": "Low",
            "status": "Resolved",
            "reported_by": "Marcus Vance",
            "team_name": "CipherGuardians",
            "resolution_notes": "Advised team to set video access to 'Anyone with the link can view' or use unlisted YouTube/Loom."
        },
        {
            "id": "iss_04",
            "title": "Wi-Fi 5GHz Bandwidth Optimization for Hackers Lab B",
            "description": "Latency spikes detected in Lab B during large Docker container pulls.",
            "category": "Tech",
            "priority": "Critical",
            "status": "Resolved",
            "reported_by": "Jigyansa Nayak",
            "team_name": "Event Ops",
            "resolution_notes": "Network switch VLAN load balancing enabled; throughput stable at 1.2 Gbps."
        }
    ]

    for iss in issues:
        cursor.execute("""
            INSERT INTO issues (id, title, description, category, priority, status, reported_by, team_name, resolution_notes, resolved_at, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            iss["id"], iss["title"], iss["description"], iss["category"],
            iss["priority"], iss["status"], iss["reported_by"],
            iss["team_name"], iss["resolution_notes"],
            now_iso if iss["status"] == "Resolved" else None,
            now_iso, now_iso
        ))

    # Activity Log
    cursor.execute("""
        INSERT INTO activity_feed (type, title, description, meta_json, created_at)
        VALUES ('event_start', 'Hackathon Operations Activated', 'Global AI & Web3 Innovators Hackathon 2026 operations and concierge agent initialized.', '{}', ?)
    """, (now_iso,))

    conn.commit()
    conn.close()

    # Run health checks on seeded submissions
    for s in submissions:
        try:
            submission_health_evaluator.evaluate_and_update_db(s["id"])
        except Exception as e:
            print(f"[SEED] Error evaluating {s['id']}: {e}")

    # Seed Sample Hackathon Knowledge Base Documents
    seed_knowledge_base()

def seed_knowledge_base():
    """Generates official Hackathon Rulebook and Schedule documents and ingests into RAG."""
    print("[SEED] Creating and indexing official Hackathon Knowledge Base documents...")

    # Document 1: Official Rulebook & Guidelines
    rulebook_path = UPLOADS_DIR / "Official_Hackathon_Rulebook_2026.txt"
    rulebook_content = """GLOBAL AI & WEB3 INNOVATORS HACKATHON 2026
OFFICIAL RULES, ELIGIBILITY & GUIDELINES

1. HACKATHON OVERVIEW & THEME
The Global AI & Web3 Innovators Hackathon 2026 is organized by Team Gem. The central theme is "Autonomous Agents for Real-World Impact". Participants build working full-stack applications, intelligent agentic workflows, and decentralized infrastructure.

2. TEAM RULES & ELIGIBILITY
- Team Size: Teams must consist of a minimum of 1 participant and a maximum of 4 participants. No team may exceed 4 members under any circumstance.
- Eligibility: Open to university students, professional developers, researchers, and designers worldwide. Participants must be at least 18 years old.
- Cross-Team Participation: An individual can only be registered with one single team. Dual-team membership is strictly prohibited.
- Code Originality: All project code must be written during the hackathon period (August 25-28, 2026). Pre-existing public open-source libraries, APIs, and frameworks may be used, but core application logic must be authored during the event.

3. SUBMISSION REQUIREMENTS & DEADLINE
- Submission Deadline: Friday, August 28, 2026, at 18:00 UTC (6:00 PM UTC). Late submissions will NOT be accepted.
- Mandatory Submission Components:
  1. Project Title and concise Elevator Pitch.
  2. Public Open-Source Repository URL (GitHub, GitLab, or Bitbucket) with an active README and setup instructions.
  3. Live Hosted Application Demo URL or accessible staging environment.
  4. Video Demonstration URL (2-3 minute Loom or YouTube walkthrough showcasing agentic capabilities).
  5. Team member list with assigned technical roles.
  6. Selection of one primary hackathon track.

4. TRACKS & THEMATIC FOCUS
- Track 1: Autonomous AI Agents (Multi-agent orchestration, tool use, memory, autonomous copilots).
- Track 2: Developer Tooling & Infra (Developer productivity, CI/CD telemetry, testing agents).
- Track 3: Decentralized Systems & Web3 (Smart contract automation, autonomous DAOs, crypto agent escrows).
- Track 4: Healthcare & Life Sciences (Clinical decision support, biomedical research copilots).
- Track 5: Climate Tech & Smart Cities (Energy microgrids, smart mobility, carbon tracking).

5. JUDGING CRITERIA (100 TOTAL POINTS)
- Impact & Practical Value (30 Points): Does the solution address a significant real-world challenge? Is it viable and genuinely useful?
- Technical Complexity & Architecture (30 Points): Quality of system architecture, robust backend engineering, effective API integrations, and code cleanliness.
- Agent Autonomy & Intelligence (25 Points): Degree of real decision-making, grounded knowledge retrieval, self-correction, or autonomous execution.
- User Experience & Polish (15 Points): Responsive design, smooth intuitive UI, clear feedback states, and overall visual polish.

6. PRIZES & AWARDS
- 1st Place (Grand Champion): $10,000 USD Cash + Fast-Track Entry into the Gem Global Accelerator.
- 2nd Place: $5,000 USD Cash + $10,000 Cloud Compute Credits.
- 3rd Place: $2,500 USD Cash + 6 Months Dedicated Technical Mentorship.
- Best Agentic UX Special Award: $1,500 USD Cash.

7. VENUE, CODE OF CONDUCT & LOGISTICS
- Main Wi-Fi SSID: Hackathon-5G-HighSpeed | Password: AgenticHack2026!
- Organizer Help Desk: Available 24/7 in Discord #organizer-help and live concierge portal.
- Mentor Office Hours: Daily from 10:00 to 12:00 UTC and 16:00 to 18:00 UTC in Mentorship Lab 4.
- Code of Conduct: Respectful, harassment-free environment for everyone regardless of gender, race, or background. Violations result in immediate disqualification.
"""
    with open(rulebook_path, "w", encoding="utf-8") as f:
        f.write(rulebook_content)

    # Document 2: Event Schedule & Milestones
    schedule_path = UPLOADS_DIR / "Hackathon_Master_Schedule_and_Milestones.txt"
    schedule_content = """GLOBAL AI & WEB3 INNOVATORS HACKATHON 2026
MASTER EVENT SCHEDULE & TIMELINE

DAY 1: AUGUST 25, 2026 (KICKOFF & TEAM MATCHING)
- 09:00 UTC: Opening Ceremony & Welcome Keynote by Team Gem.
- 10:30 UTC: Team Formation Mixer & Autonomous Matchmaking System Opens.
- 12:00 UTC: Hacking Officially Begins!
- 15:00 UTC: Workshop: Building High-Precision RAG Agents with Grounded Guardrails.
- 18:00 UTC: Dinner & Evening Mentor Check-In.

DAY 2: AUGUST 26, 2026 (BUILDING & MID-POINT MILESTONE)
- 08:30 UTC: Morning Breakfast & Daily Standup.
- 11:00 UTC: Workshop: Multi-Vector Submission Health Telemetry & Automated QA.
- 14:00 UTC: Mid-Point Project Check-In (Optional feedback session with judges).
- 17:00 UTC: Mentorship Office Hours - System Architecture Review.
- 23:00 UTC: Midnight Snack & Gaming Break.

DAY 3: AUGUST 27, 2026 (DEEP SPRINT & POLISH)
- 09:00 UTC: Day 3 Standup & Submission Portal Dry-Run.
- 14:00 UTC: Workshop: Polishing Pitch Videos and Live Demo Deployments.
- 20:00 UTC: Code Quality & Health Score Validation Window.

DAY 4: AUGUST 28, 2026 (SUBMISSION, DEMOS & AWARDS)
- 12:00 UTC: Final Submission Warning (6 hours remaining).
- 17:00 UTC: Final Countdown - 1 Hour to Code Freeze!
- 18:00 UTC: CODE FREEZE & PROJECT SUBMISSION DEADLINE. No edits permitted after this time.
- 19:00 UTC: Top 10 Finalist Live Pitch Presentations (Main Stage & YouTube Stream).
- 21:00 UTC: Judges Deliberation.
- 21:45 UTC: Closing & Awards Ceremony. Announcement of $19,000+ in Total Prizes!
"""
    with open(schedule_path, "w", encoding="utf-8") as f:
        f.write(schedule_content)

    # Index both documents in RAG system
    doc1_size = rulebook_path.stat().st_size
    rag_engine.process_and_index_document("doc_rulebook_01", rulebook_path, "Official_Hackathon_Rulebook_2026.txt", "txt", doc1_size)

    doc2_size = schedule_path.stat().st_size
    rag_engine.process_and_index_document("doc_schedule_01", schedule_path, "Hackathon_Master_Schedule_and_Milestones.txt", "txt", doc2_size)

    print("[SEED] Knowledge Base Seeded and Indexed successfully!")

if __name__ == "__main__":
    seed_database()
