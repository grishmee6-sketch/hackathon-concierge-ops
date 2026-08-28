import os
from pathlib import Path
from dotenv import load_dotenv

# Base Paths
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent

# Load environment variables from .env files
load_dotenv(ROOT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = BASE_DIR / "uploads"
STATIC_DIR = BASE_DIR / "static"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# Database
DB_PATH = DATA_DIR / "hackathon_concierge.db"

# Security & Organizer Access
ORGANIZER_PASSCODE = os.getenv("ORGANIZER_PASSCODE", "gem2026")
AUTH_SECRET = os.getenv("AUTH_SECRET", "team_gem_secret_token_key_2026")

# Hackathon Event Configuration
DEFAULT_HACKATHON_CONFIG = {
    "event_name": "Global AI & Web3 Innovators Hackathon 2026",
    "theme": "Autonomous Agents for Real-World Impact",
    "start_time": "2026-08-25T09:00:00Z",
    "deadline": "2026-08-28T18:00:00Z",  # Live countdown target
    "organizer_email": "organizers@hackathon-gem.ai",
    "max_team_size": 4,
    "min_team_size": 1,
    "tracks": [
        "Autonomous AI Agents",
        "Developer Tooling & Infra",
        "Decentralized Systems & Web3",
        "Healthcare & Life Sciences",
        "Climate Tech & Smart Cities"
    ],
    "prizes": {
        "1st_place": "$10,000 + Accelerator Fast-Track",
        "2nd_place": "$5,000 + Cloud Credits",
        "3rd_place": "$2,500 + Mentorship",
        "best_agentic_ux": "$1,500 Special Award"
    }
}

# RAG & AI Configuration
EMBEDDING_DIM = 64
SIMILARITY_THRESHOLD = 0.12  # Minimum cosine similarity for document retrieval
TOP_K_CHUNKS = 4

# API Keys (Optional - System works 100% locally & offline if unset)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
