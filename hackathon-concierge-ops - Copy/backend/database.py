import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from config import DB_PATH

def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Documents
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id TEXT PRIMARY KEY,
        filename TEXT NOT NULL,
        file_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        status TEXT NOT NULL,
        error_message TEXT,
        total_pages INTEGER DEFAULT 1,
        total_chunks INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """)

    # Chunks
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chunks (
        id TEXT PRIMARY KEY,
        document_id TEXT NOT NULL,
        chunk_index INTEGER NOT NULL,
        page_number INTEGER DEFAULT 1,
        content TEXT NOT NULL,
        vector_json TEXT,
        token_count INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE
    )
    """)

    # Participants
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS participants (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT,
        role TEXT NOT NULL,
        skills_json TEXT NOT NULL,
        interests_json TEXT NOT NULL,
        bio TEXT,
        experience_level TEXT DEFAULT 'Intermediate',
        team_id TEXT,
        looking_for_team INTEGER DEFAULT 1,
        avatar_url TEXT,
        created_at TEXT NOT NULL
    )
    """)

    # Migration: Ensure password_hash exists if database was created earlier
    try:
        cursor.execute("ALTER TABLE participants ADD COLUMN password_hash TEXT")
    except Exception:
        pass

    # Team Invitations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team_invitations (
        id TEXT PRIMARY KEY,
        team_id TEXT NOT NULL,
        team_name TEXT NOT NULL,
        sender_id TEXT NOT NULL,
        sender_name TEXT NOT NULL,
        recipient_id TEXT NOT NULL,
        recipient_email TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL
    )
    """)

    # Events (Hackathons)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        slug TEXT NOT NULL UNIQUE,
        description TEXT NOT NULL,
        banner_url TEXT,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        prize_pool TEXT NOT NULL,
        tracks_json TEXT NOT NULL,
        status TEXT DEFAULT 'active',
        created_at TEXT NOT NULL
    )
    """)

    # Event Registrations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS event_registrations (
        id TEXT PRIMARY KEY,
        event_id TEXT NOT NULL,
        user_id TEXT NOT NULL,
        team_id TEXT,
        registered_at TEXT NOT NULL,
        FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES participants (id) ON DELETE CASCADE
    )
    """)

    # Teams
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teams (
        id TEXT PRIMARY KEY,
        event_id TEXT DEFAULT 'event_ai_web3_2026',
        name TEXT NOT NULL,
        track TEXT NOT NULL,
        project_title TEXT NOT NULL,
        description TEXT,
        required_skills_json TEXT NOT NULL,
        leader_id TEXT,
        max_members INTEGER DEFAULT 4,
        created_at TEXT NOT NULL
    )
    """)

    # Migration: Ensure event_id, judge_score, judge_feedback exist on teams
    try:
        cursor.execute("ALTER TABLE teams ADD COLUMN event_id TEXT DEFAULT 'event_ai_web3_2026'")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE teams ADD COLUMN judge_score REAL DEFAULT 0")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE teams ADD COLUMN judge_feedback TEXT")
    except Exception:
        pass

    # Submissions
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS submissions (
        id TEXT PRIMARY KEY,
        event_id TEXT DEFAULT 'event_ai_web3_2026',
        team_id TEXT NOT NULL,
        project_title TEXT NOT NULL,
        tagline TEXT,
        description TEXT,
        tech_stack_json TEXT NOT NULL,
        track TEXT NOT NULL,
        repo_url TEXT,
        demo_url TEXT,
        video_url TEXT,
        submission_status TEXT DEFAULT 'draft',
        health_score INTEGER DEFAULT 0,
        health_grade TEXT DEFAULT 'Needs Attention',
        health_breakdown_json TEXT,
        action_items_json TEXT,
        judge_score REAL DEFAULT 0,
        judge_feedback TEXT,
        submitted_at TEXT,
        updated_at TEXT NOT NULL
    )
    """)

    # Migration: Ensure event_id, judge_score, judge_feedback exist on submissions
    try:
        cursor.execute("ALTER TABLE submissions ADD COLUMN event_id TEXT DEFAULT 'event_ai_web3_2026'")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE submissions ADD COLUMN judge_score REAL DEFAULT 0")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE submissions ADD COLUMN judge_feedback TEXT")
    except Exception:
        pass



    # Issues
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS issues (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        priority TEXT NOT NULL,
        status TEXT NOT NULL,
        reported_by TEXT NOT NULL,
        team_name TEXT,
        resolution_notes TEXT,
        resolved_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)

    # Chat Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_logs (
        id TEXT PRIMARY KEY,
        query TEXT NOT NULL,
        response TEXT NOT NULL,
        sources_json TEXT,
        matched_chunks_count INTEGER DEFAULT 0,
        latency_ms REAL DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """)

    # Activity Feed
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS activity_feed (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        meta_json TEXT,
        created_at TEXT NOT NULL
    )
    """)

    # Settings
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value_json TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()

# Activity Logging Helper
def log_activity(type_str: str, title: str, description: str, meta: Optional[Dict] = None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO activity_feed (type, title, description, meta_json, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (type_str, title, description, json.dumps(meta or {}), datetime.utcnow().isoformat() + "Z"))
    conn.commit()
    conn.close()
