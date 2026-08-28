import re
import json
from typing import Dict, Any, List
from database import get_connection

class SubmissionHealthEvaluator:
    """Multi-Vector Submission Completeness & Quality Scoring Engine."""

    VALID_REPO_REGEX = r'^(https?:\/\/)?(www\.)?(github\.com|gitlab\.com|bitbucket\.org)\/[a-zA-Z0-9_\-\.]+\/[a-zA-Z0-9_\-\.]+'
    VALID_URL_REGEX = r'^(https?:\/\/)[^\s/$.?#].[^\s]*$'

    @classmethod
    def evaluate(cls, submission: Dict[str, Any], team_members: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evaluates a submission against judging readiness criteria.
        Returns score (0-100), health grade, checklist breakdown, and actionable warnings.
        """
        score = 0
        breakdown = {}
        action_items = []

        # 1. Project Title & Tagline (15 pts)
        title = (submission.get("project_title") or "").strip()
        tagline = (submission.get("tagline") or "").strip()
        title_score = 0
        if len(title) >= 3:
            title_score += 5
        else:
            action_items.append({
                "severity": "high",
                "category": "Metadata",
                "message": "Project title is missing or too short."
            })

        if len(tagline) >= 15:
            title_score += 10
        elif len(tagline) > 0:
            title_score += 5
            action_items.append({
                "severity": "low",
                "category": "Metadata",
                "message": "Tagline is very brief. Expand it to a punchy 1-sentence value proposition."
            })
        else:
            action_items.append({
                "severity": "medium",
                "category": "Metadata",
                "message": "Missing elevator pitch / tagline for your project."
            })

        score += title_score
        breakdown["title_and_tagline"] = {"score": title_score, "max": 15, "passed": title_score >= 12}

        # 2. Detailed Description & Architecture (25 pts)
        desc = (submission.get("description") or "").strip()
        desc_score = 0
        if len(desc) >= 250:
            desc_score = 25
        elif len(desc) >= 100:
            desc_score = 15
            action_items.append({
                "severity": "medium",
                "category": "Content",
                "message": f"Description is {len(desc)} characters. Expand to >250 characters describing problem, architecture, and impact."
            })
        elif len(desc) > 0:
            desc_score = 8
            action_items.append({
                "severity": "high",
                "category": "Content",
                "message": "Description is too short to give judges a clear understanding of the project."
            })
        else:
            action_items.append({
                "severity": "critical",
                "category": "Content",
                "message": "Project description is completely empty."
            })

        score += desc_score
        breakdown["description_depth"] = {"score": desc_score, "max": 25, "passed": desc_score >= 20}

        # 3. Repository & Source Code (20 pts)
        repo_url = (submission.get("repo_url") or "").strip()
        repo_score = 0
        if repo_url and re.match(cls.VALID_REPO_REGEX, repo_url, re.IGNORECASE):
            repo_score = 20
        elif repo_url and re.match(cls.VALID_URL_REGEX, repo_url, re.IGNORECASE):
            repo_score = 12
            action_items.append({
                "severity": "low",
                "category": "Code",
                "message": "Repository link is valid, but consider using standard GitHub/GitLab public links for judges."
            })
        else:
            action_items.append({
                "severity": "critical",
                "category": "Code",
                "message": "Missing or invalid open-source repository link (GitHub/GitLab). Required for code judging."
            })

        score += repo_score
        breakdown["repository_link"] = {"score": repo_score, "max": 20, "passed": repo_score >= 15}

        # 4. Live Demo & Video Presentation (15 pts)
        demo_url = (submission.get("demo_url") or "").strip()
        video_url = (submission.get("video_url") or "").strip()
        demo_score = 0

        if demo_url and re.match(cls.VALID_URL_REGEX, demo_url, re.IGNORECASE):
            demo_score += 8
        else:
            action_items.append({
                "severity": "medium",
                "category": "Demo",
                "message": "No live web app demo link provided."
            })

        if video_url and re.match(cls.VALID_URL_REGEX, video_url, re.IGNORECASE):
            demo_score += 7
        else:
            action_items.append({
                "severity": "high",
                "category": "Demo",
                "message": "Missing demo pitch video (YouTube/Loom/Drive link). Judges prioritize video demonstrations."
            })

        score += demo_score
        breakdown["demo_and_video"] = {"score": demo_score, "max": 15, "passed": demo_score >= 10}

        # 5. Team Composition & Roles (15 pts)
        members = team_members or []
        team_score = 0
        if len(members) >= 2:
            team_score = 15
        elif len(members) == 1:
            team_score = 10
            action_items.append({
                "severity": "low",
                "category": "Team",
                "message": "Single-member team. Ensure you have submitted all documentation since judging workload is intense."
            })
        else:
            action_items.append({
                "severity": "high",
                "category": "Team",
                "message": "No team members linked to this submission."
            })

        score += team_score
        breakdown["team_readiness"] = {"score": team_score, "max": 15, "passed": team_score >= 10}

        # 6. Tech Stack & Track Assignment (10 pts)
        tech_stack = submission.get("tech_stack", [])
        if isinstance(tech_stack, str):
            try:
                tech_stack = json.loads(tech_stack)
            except Exception:
                tech_stack = [t.strip() for t in tech_stack.split(",") if t.strip()]

        track = (submission.get("track") or "").strip()
        meta_score = 0
        if track:
            meta_score += 5
        else:
            action_items.append({
                "severity": "high",
                "category": "Track",
                "message": "Hackathon track has not been selected."
            })

        if len(tech_stack) >= 2:
            meta_score += 5
        elif len(tech_stack) == 1:
            meta_score += 3
        else:
            action_items.append({
                "severity": "medium",
                "category": "Tech Stack",
                "message": "Add key technology tags (e.g. Python, React, FastAPI) so judges can evaluate stack depth."
            })

        score += meta_score
        breakdown["track_and_tech_stack"] = {"score": meta_score, "max": 10, "passed": meta_score >= 8}

        # Final Grade
        if score >= 90:
            grade = "Excellent"
        elif score >= 75:
            grade = "Good"
        elif score >= 50:
            grade = "Needs Attention"
        else:
            grade = "Critical"

        return {
            "health_score": score,
            "health_grade": grade,
            "breakdown": breakdown,
            "action_items": action_items
        }

    @classmethod
    def evaluate_and_update_db(cls, submission_id: str) -> Dict[str, Any]:
        """Loads submission from DB, evaluates health, and updates DB record."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,))
        sub_row = cursor.fetchone()
        if not sub_row:
            conn.close()
            raise ValueError(f"Submission {submission_id} not found")

        # Load team members
        team_id = sub_row["team_id"]
        cursor.execute("SELECT * FROM participants WHERE team_id = ?", (team_id,))
        member_rows = cursor.fetchall()
        members = [dict(m) for m in member_rows]

        sub_dict = dict(sub_row)
        if sub_dict.get("tech_stack_json"):
            try:
                sub_dict["tech_stack"] = json.loads(sub_dict["tech_stack_json"])
            except Exception:
                sub_dict["tech_stack"] = []

        result = cls.evaluate(sub_dict, members)

        # Update DB
        cursor.execute("""
            UPDATE submissions
            SET health_score = ?, health_grade = ?, health_breakdown_json = ?, action_items_json = ?, updated_at = ?
            WHERE id = ?
        """, (
            result["health_score"],
            result["health_grade"],
            json.dumps(result["breakdown"]),
            json.dumps(result["action_items"]),
            sub_dict["updated_at"],
            submission_id
        ))
        conn.commit()
        conn.close()

        return result

submission_health_evaluator = SubmissionHealthEvaluator()
