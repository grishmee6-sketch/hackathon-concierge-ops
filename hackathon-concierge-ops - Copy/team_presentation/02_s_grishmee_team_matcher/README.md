# Module 2: Team Matching & Participant Intelligence Engine
**Engineer:** S Grishmee  
**Team:** Gem  
**Project:** Autonomous Hackathon Concierge & Event Operations Agent

---

## 📌 Executive Summary & Problem Solved
Over 40% of hackathon registrants sign up solo and struggle to find balanced teammates before hacking begins. Random Discord networking often leads to unbalanced teams with 4 frontend devs and no backend/AI engineer, or skill mismatches.

S Grishmee engineered the **Multi-Factor Participant Compatibility & Matchmaking Engine**.

---

## 🏗️ Compatibility Scoring Architecture

The engine computes a weighted synergy score (0–100%) across four dimensions:

1. **Skill Complementarity & Overlap (40% Weight)**:  
   Evaluates both shared foundation skills (e.g. Git, Python) and complementary domain skills (e.g. PyTorch + React).
2. **Cross-Role Synergy Matrix (30% Weight)**:  
   Rewards high-impact pairings based on the role synergy matrix (e.g., AI/ML Engineer ↔ Full Stack Developer ↔ UI/UX Designer).
3. **Domain & Track Alignment (20% Weight)**:  
   Ensures participants share passion for the same thematic hackathon track (e.g. Autonomous AI Agents vs. Web3).
4. **Experience Level Balance (10% Weight)**:  
   Ensures balanced workload distribution across experience tiers.

---

## 🚀 How to Run Standalone Demonstration
To test Grishmee's module independently in the terminal:
```bash
python team_presentation/02_s_grishmee_team_matcher/demo_matcher.py
```
