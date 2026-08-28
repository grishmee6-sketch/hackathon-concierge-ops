# Module 3: Submission Health & Quality Evaluation Engine
**Engineer:** Jagana Harika  
**Team:** Gem  
**Project:** Autonomous Hackathon Concierge & Event Operations Agent

---

## 📌 Executive Summary & Problem Solved
At the final hour of every hackathon, dozens of teams submit incomplete projects—forgetting public GitHub repository permissions, omitting live demo links, or submitting a 1-sentence description. This leads to disqualification and judge frustration.

Jagana Harika engineered the **Multi-Factor Submission Health & Quality Scoring Engine**.

---

## 🏗️ 6-Dimensional Health Scoring Rubric (100 Max Points)

| Dimension | Max Pts | Validation Rules |
| :--- | :---: | :--- |
| **Title & Elevator Pitch** | 15 | Minimum 3 chars title (+5), punchy >= 15 chars tagline (+10) |
| **Description Depth** | 25 | In-depth architecture & problem statement (>250 chars = 25 pts) |
| **Repository Link** | 20 | Valid public GitHub / GitLab / Bitbucket repository URL regex |
| **Demo & Video Pitch** | 15 | Live URL (+8) & Video walkthrough link (YouTube/Loom) (+7) |
| **Team Readiness** | 15 | Multi-member team validation & role distribution |
| **Track & Tech Stack** | 10 | Primary track selected (+5), >= 2 tech stack tags (+5) |

### Health Tiers:
- **90–100**: *Excellent* (Ready for Judging)
- **75–89**: *Good* (Minor improvements advised)
- **50–74**: *Needs Attention* (Missing demo, repo, or description)
- **< 50**: *Critical* (High risk of disqualification)

---

## 🚀 How to Run Standalone Demonstration
To test Harika's module independently in the terminal:
```bash
python team_presentation/03_jagana_harika_submission_health/demo_health_scorer.py
```
