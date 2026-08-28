import sys
from pathlib import Path

# Ensure UTF-8 output encoding on Windows terminals
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Ensure backend imports work
BASE_DIR = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from rag_engine import rag_engine, TOP_K_CHUNKS
from database import init_db
from seed_data import seed_database

def run_rag_demo():
    print("=" * 70)
    print(" [TEAM GEM] AI RAG CONCIERGE DEMONSTRATION")
    print(" Engineer: Niharika Nayak")
    print("=" * 70)

    # Initialize DB & Seed rulebooks
    seed_database()

    test_queries = [
        ("What is the maximum team size allowed?", True),
        ("What are the judging criteria and point weights?", True),
        ("What is the submission deadline and time?", True),
        ("What is the Wi-Fi password for the venue?", True),
        ("Can we use pre-trained quantum teleportation models from Mars?", False),
        ("Is there a prize for 15th place?", False)
    ]

    for idx, (query, expected_in_doc) in enumerate(test_queries, 1):
        print(f"\n[{idx}] USER QUERY: \"{query}\"")
        print(f"    Expected Grounded: {'YES (In Rulebook)' if expected_in_doc else 'NO (Should trigger Fallback)'}")
        
        chunks = rag_engine.retrieve_relevant_chunks(query, top_k=TOP_K_CHUNKS)
        response = rag_engine.generate_grounded_response(query, chunks)

        print(f"    Latency: {response['latency_ms']} ms | Matched Chunks: {len(chunks)}")
        print(f"    AI CONCIERGE ANSWER:")
        for line in response['answer'].split('\n'):
            print(f"       {line}")
        
        if response['sources']:
            print("    CITATIONS:")
            for s in response['sources']:
                print(f"       - [{s['filename']}, Page {s['page_number']}] (Relevance Score: {s['similarity_score']})")
        else:
            print("    [GUARD] Anti-hallucination fallback triggered successfully.")
        print("-" * 70)

    print("\n[SUCCESS] Module Demonstration Completed Successfully!")

if __name__ == "__main__":
    run_rag_demo()
