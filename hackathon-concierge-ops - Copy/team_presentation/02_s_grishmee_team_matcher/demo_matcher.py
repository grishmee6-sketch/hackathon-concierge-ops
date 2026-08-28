import sys
from pathlib import Path

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from team_matcher import team_matcher
from database import init_db
from seed_data import seed_database

def run_matcher_demo():
    print("=" * 70)
    print(" [TEAM GEM] TEAM MATCHING & COMPATIBILITY ENGINE DEMONSTRATION")
    print(" Engineer: S Grishmee")
    print("=" * 70)

    seed_database()

    participants = team_matcher.get_all_participants()
    print(f"\n[1] Loaded {len(participants)} Registered Participants from Database.")
    
    target_id = "part_05"  # Alex Rivera
    target = next((p for p in participants if p["id"] == target_id), None)
    
    if target:
        print(f"\n[2] Target Participant: {target['name']} ({target['role']})")
        print(f"    Skills: {', '.join(target['skills'])}")
        print(f"    Interests: {', '.join(target['interests'])}")

        matches = team_matcher.match_for_participant(target_id, limit=3)
        print(f"\n[3] Top Compatibility Matches Calculated:")
        for idx, match in enumerate(matches, 1):
            cand = match["candidate"]
            print(f"\n    Match #{idx}: {cand['name']} - Compatibility: {match['compatibility_score']}%")
            print(f"    Role: {cand['role']} | Exp: {cand['experience_level']}")
            print(f"    Skills: {', '.join(cand['skills'])}")
            print("    Reasons:")
            for r in match["match_reasons"]:
                print(f"      - {r}")

    print("\n" + "=" * 70)
    print("[4] Organizer Criteria Search: Looking for 'UI/UX Designer' with 'Figma' & 'React'")
    search_results = team_matcher.search_matches_by_criteria(
        skills=["Figma", "React", "Design Systems"],
        role="UI/UX Designer",
        track="Autonomous AI Agents"
    )
    for idx, match in enumerate(search_results[:2], 1):
        cand = match["candidate"]
        print(f"    Found #{idx}: {cand['name']} ({cand['role']}) - Score: {match['compatibility_score']}%")
        print(f"    Match Highlights: {', '.join(match['match_reasons'])}")

    print("\n[SUCCESS] Team Matcher Module Demonstration Completed Successfully!")

if __name__ == "__main__":
    run_matcher_demo()
