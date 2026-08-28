# 🌟 Autonomous Hackathon Concierge & Event Operations Agent

### 👥 Team Name: **Gem**
### 👥 Team Members:
- **Niharika Nayak** (Lead AI & RAG Systems Engineer)
- **S Grishmee** (Lead Matchmaking & Participant Intelligence Engineer)
- **Jagana Harika** (Lead Quality & Submission Evaluation Engineer)
- **Jigyansa Nayak** (Lead Event Operations & Organizer Analytics Engineer)

---

## 🚀 Overview

The **Autonomous Hackathon Concierge & Event Operations Agent** is an end-to-end full-stack AI platform designed to automate hackathon operations and provide 24/7 grounded assistance to participants and organizers.

### 🌟 Core Capabilities:
1. **Grounded RAG AI Concierge**: Ingests multi-page PDF rulebooks, schedules, and markdown guidelines. Uses vector cosine retrieval with exact page citations. Adheres strictly to a **zero-hallucination guardrail** (*"Sorry, I couldn't find this information in the available hackathon documents..."*).
2. **Intelligent Team Matcher**: Matches solo hackers and teams using a multi-factor compatibility scoring algorithm (evaluating skill synergy, role balance, and track alignment).
3. **Submission Health Telemetry**: Multi-factor scoring engine (0-100) that inspects repository links, video pitches, live demos, descriptions, and team readiness with actionable remediation warnings.
4. **Organizer Incident Board**: Real-time issue tracking with priority severity (`Critical`, `High`, `Medium`, `Low`) and categories (`Tech`, `Mentorship`, `Submission`, `Logistics`).
5. **Real-Time Organizer Analytics**: Interactive live charts for hacker role distributions, submission health tiers, and incident turnaround times.
6. **Live Countdown Synchronizer**: Synchronized countdown timer to code freeze and milestone checkpoints.
7. **Team Gem Showroom**: Dedicated presentation modules for the 4 team members with individual architecture notes and standalone CLI runners.

---

## 📁 Project Structure & 4-Member Presentation Packages

```
hackathon-concierge-ops/
├── backend/
│   ├── api/                     # REST API Routers
│   │   ├── documents.py         # Knowledge Base Ingestion & Chunks Inspector
│   │   ├── chat.py              # Grounded AI Concierge & Citations
│   │   ├── teams.py             # Matchmaking & Team Formation
│   │   ├── submissions.py       # Submission Health Diagnostics
│   │   ├── issues.py            # Organizer Incident Triage
│   │   ├── analytics.py         # Real-time Metrics & Charts
│   │   ├── config.py            # Event Settings & Countdown Target
│   │   └── members.py           # Team Gem Presentation Metadata
│   ├── static/                  # Premium AI SaaS Single-Page Frontend
│   │   ├── index.html           # Tailwind CSS + Lucide Icons + Modals
│   │   └── app.js               # Reactive Client Logic & Charts
│   ├── config.py                # System Configuration & Paths
│   ├── database.py              # SQLite Relational Store
│   ├── rag_engine.py            # PDF Chunker, Vector Engine & Hallucination Guard
│   ├── team_matcher.py          # Compatibility Scoring Algorithm
│   ├── submission_health.py     # 6-Dimensional Quality Rubric
│   ├── seed_data.py             # Pre-seeded Realistic Datasets
│   └── main.py                  # FastAPI Application Entrypoint
├── team_presentation/           # 🌟 4 Dedicated Member Presentation Folders
│   ├── 01_niharika_nayak_ai_rag_concierge/
│   │   ├── README.md            # RAG Architecture & Guardrail Guide
│   │   ├── demo_rag_engine.py   # Standalone RAG CLI Test
│   │   └── presentation_notes.md# Slide Deck Talking Points
│   ├── 02_s_grishmee_team_matcher/
│   │   ├── README.md            # Team Matching Matrix Guide
│   │   ├── demo_matcher.py      # Standalone Matcher CLI Test
│   │   └── presentation_notes.md# Slide Deck Talking Points
│   ├── 03_jagana_harika_submission_health/
│   │   ├── README.md            # Submission Health Rubric Guide
│   │   ├── demo_health_scorer.py# Standalone Scorer CLI Test
│   │   └── presentation_notes.md# Slide Deck Talking Points
│   └── 04_jigyansa_nayak_event_ops_analytics/
│       ├── README.md            # Event Ops & Telemetry Guide
│       ├── demo_ops_triage.py   # Standalone Ops & Analytics CLI Test
│       └── presentation_notes.md# Slide Deck Talking Points
├── tests/
│   └── test_all_modules.py      # Full Automated Unit & Integration Suite
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start & Run Instructions

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Run the Full-Stack Application
```bash
python backend/main.py
```
Open your browser at: **`http://localhost:8000`**

---

## 🧪 Running Automated Tests

Run the comprehensive test suite validating all 6 core sub-engines:
```bash
python tests/test_all_modules.py
```

### Run Standalone Member Demos:
```bash
# Niharika Nayak - AI RAG Concierge & Citations
python team_presentation/01_niharika_nayak_ai_rag_concierge/demo_rag_engine.py

# S Grishmee - Team Matching & Compatibility
python team_presentation/02_s_grishmee_team_matcher/demo_matcher.py

# Jagana Harika - Submission Health Scorer
python team_presentation/03_jagana_harika_submission_health/demo_health_scorer.py

# Jigyansa Nayak - Event Ops & Organizer Analytics
python team_presentation/04_jigyansa_nayak_event_ops_analytics/demo_ops_triage.py
```

---

## 🔒 Security & Environment Variables

| Variable | Description | Default / Fallback |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | Optional Google Gemini API key for cloud LLM answers. | Local high-precision Vector + Synthesizer engine runs 100% offline. |
| `OPENAI_API_KEY` | Optional OpenAI API key. | Optional fallback. |
| `HOST` | Server bind interface. | `0.0.0.0` |
| `PORT` | Server bind port. | `8000` |
