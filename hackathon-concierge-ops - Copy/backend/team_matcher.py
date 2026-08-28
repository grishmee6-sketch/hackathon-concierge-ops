import json
from typing import List, Dict, Any, Optional
from database import get_connection

class TeamMatcher:
    """Algorithm for Hackathon Participant Compatibility & Team Matchmaking."""

    ROLE_COMPATIBILITY_MATRIX = {
        "Frontend Developer": ["Backend Developer", "AI/ML Engineer", "UI/UX Designer", "Full Stack Developer"],
        "Backend Developer": ["Frontend Developer", "UI/UX Designer", "AI/ML Engineer", "Product Manager"],
        "AI/ML Engineer": ["Full Stack Developer", "Backend Developer", "UI/UX Designer", "Frontend Developer"],
        "UI/UX Designer": ["Full Stack Developer", "Frontend Developer", "AI/ML Engineer", "Backend Developer"],
        "Full Stack Developer": ["AI/ML Engineer", "UI/UX Designer", "Product Manager", "Blockchain Developer"],
        "Blockchain Developer": ["Frontend Developer", "UI/UX Designer", "Full Stack Developer", "AI/ML Engineer"],
        "Product Manager": ["Full Stack Developer", "AI/ML Engineer", "Frontend Developer", "Backend Developer"]
    }

    @staticmethod
    def calculate_compatibility(p1: Dict[str, Any], p2: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculates compatibility score (0-100) between two participants or a participant and team profile.
        """
        if p1.get("id") == p2.get("id"):
            return {"score": 0, "reasons": []}

        reasons = []

        # 1. Skills Matching (Complementary & Shared) (40 pts)
        skills_1 = set([s.lower() for s in p1.get("skills", [])])
        skills_2 = set([s.lower() for s in p2.get("skills", [])])
        
        shared_skills = skills_1.intersection(skills_2)
        unique_skills = skills_1.symmetric_difference(skills_2)
        
        skill_score = 0.0
        if skills_1 and skills_2:
            # We want both some common ground and complementary strengths
            overlap_ratio = len(shared_skills) / max(1, len(skills_1.union(skills_2)))
            comp_ratio = min(1.0, len(unique_skills) / 6.0)
            skill_score = (overlap_ratio * 15.0) + (comp_ratio * 25.0)
            
            if shared_skills:
                reasons.append(f"Shared tech foundation in {', '.join(list(shared_skills)[:3])}")
            if len(unique_skills) >= 2:
                reasons.append(f"Complementary skill coverage ({len(unique_skills)} distinct skills)")

        # 2. Role Synergy (30 pts)
        role_1 = p1.get("role", "Full Stack Developer")
        role_2 = p2.get("role", "Full Stack Developer")
        role_score = 10.0

        if role_1 != role_2:
            compatible_roles = TeamMatcher.ROLE_COMPATIBILITY_MATRIX.get(role_1, [])
            if role_2 in compatible_roles:
                role_score = 30.0
                reasons.append(f"High role synergy: {role_1} pairs effectively with {role_2}")
            else:
                role_score = 20.0
                reasons.append(f"Diverse role combination ({role_1} + {role_2})")
        else:
            role_score = 12.0
            reasons.append(f"Both specialize in {role_1} (peer collaboration)")

        # 3. Domain & Track Interests (20 pts)
        int_1 = set([i.lower() for i in p1.get("interests", [])])
        int_2 = set([i.lower() for i in p2.get("interests", [])])
        shared_interests = int_1.intersection(int_2)
        
        interest_score = 0.0
        if int_1 and int_2:
            interest_ratio = len(shared_interests) / max(1, len(int_1.union(int_2)))
            interest_score = interest_ratio * 20.0
            if shared_interests:
                reasons.append(f"Mutual interest in {', '.join(list(shared_interests)[:2])}")

        # 4. Experience Level Balance (10 pts)
        exp_1 = p1.get("experience_level", "Intermediate")
        exp_2 = p2.get("experience_level", "Intermediate")
        exp_score = 8.0
        if exp_1 == exp_2:
            exp_score = 10.0
            reasons.append(f"Balanced {exp_1} experience tier")

        total_score = min(100, int(round(skill_score + role_score + interest_score + exp_score)))

        return {
            "score": total_score,
            "reasons": reasons[:3]
        }

    @staticmethod
    def get_all_participants(filter_looking_only: bool = False) -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM participants"
        if filter_looking_only:
            query += " WHERE looking_for_team = 1"
        query += " ORDER BY created_at DESC"
        
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()

        participants = []
        for r in rows:
            participants.append({
                "id": r["id"],
                "name": r["name"],
                "email": r["email"],
                "role": r["role"],
                "skills": json.loads(r["skills_json"]),
                "interests": json.loads(r["interests_json"]),
                "bio": r["bio"],
                "experience_level": r["experience_level"],
                "team_id": r["team_id"],
                "looking_for_team": bool(r["looking_for_team"]),
                "avatar_url": r["avatar_url"],
                "created_at": r["created_at"]
            })
        return participants

    @staticmethod
    def match_for_participant(target_participant_id: str, limit: int = 6) -> List[Dict[str, Any]]:
        all_participants = TeamMatcher.get_all_participants()
        target = next((p for p in all_participants if p["id"] == target_participant_id), None)
        
        if not target:
            return []

        results = []
        for candidate in all_participants:
            if candidate["id"] == target_participant_id:
                continue
            
            compat = TeamMatcher.calculate_compatibility(target, candidate)
            results.append({
                "candidate": candidate,
                "compatibility_score": compat["score"],
                "match_reasons": compat["reasons"]
            })

        results.sort(key=lambda x: x["compatibility_score"], reverse=True)
        return results[:limit]

    @staticmethod
    def search_matches_by_criteria(skills: List[str], role: Optional[str] = None, track: Optional[str] = None) -> List[Dict[str, Any]]:
        all_participants = TeamMatcher.get_all_participants(filter_looking_only=True)
        
        dummy_profile = {
            "id": "query_dummy",
            "role": role or "Full Stack Developer",
            "skills": skills,
            "interests": [track] if track else [],
            "experience_level": "Intermediate"
        }

        results = []
        for candidate in all_participants:
            compat = TeamMatcher.calculate_compatibility(dummy_profile, candidate)
            # Boost if exact role requested
            if role and candidate["role"].lower() == role.lower():
                compat["score"] = min(100, compat["score"] + 15)
                compat["reasons"].insert(0, f"Exact requested role: {candidate['role']}")
            
            results.append({
                "candidate": candidate,
                "compatibility_score": compat["score"],
                "match_reasons": compat["reasons"]
            })

        results.sort(key=lambda x: x["compatibility_score"], reverse=True)
        return results

    @staticmethod
    def get_all_teams() -> List[Dict[str, Any]]:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM teams ORDER BY created_at DESC")
        team_rows = cursor.fetchall()

        teams = []
        for tr in team_rows:
            team_id = tr["id"]
            cursor.execute("SELECT * FROM participants WHERE team_id = ?", (team_id,))
            member_rows = cursor.fetchall()
            
            members = []
            for m in member_rows:
                members.append({
                    "id": m["id"],
                    "name": m["name"],
                    "role": m["role"],
                    "skills": json.loads(m["skills_json"]),
                    "avatar_url": m["avatar_url"]
                })

            teams.append({
                "id": tr["id"],
                "name": tr["name"],
                "track": tr["track"],
                "project_title": tr["project_title"],
                "description": tr["description"],
                "required_skills": json.loads(tr["required_skills_json"]),
                "leader_id": tr["leader_id"],
                "max_members": tr["max_members"],
                "current_member_count": len(members),
                "members": members,
                "is_full": len(members) >= tr["max_members"],
                "created_at": tr["created_at"]
            })

        conn.close()
        return teams

team_matcher = TeamMatcher()
