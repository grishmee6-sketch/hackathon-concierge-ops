import os
import sys
import uvicorn
from pathlib import Path

# Ensure UTF-8 output encoding on Windows
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse

from config import HOST, PORT, STATIC_DIR, UPLOADS_DIR
from database import init_db
from seed_data import seed_database

# Import Routers
from api.documents import router as documents_router
from api.chat import router as chat_router
from api.teams import router as teams_router
from api.submissions import router as submissions_router
from api.issues import router as issues_router
from api.analytics import router as analytics_router
from api.config import router as config_router
from api.members import router as members_router
from api.auth import router as auth_router
from api.events import router as events_router
from api.admin_chat import router as admin_chat_router

app = FastAPI(
    title="Autonomous Hackathon Concierge & Event Operations Agent",
    description="Team Gem - Production AI System for Hackathon Operations, Grounded RAG Concierge, Team Matchmaking, Submission Health, and Organizer Triage.",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routers
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(teams_router)
app.include_router(submissions_router)
app.include_router(issues_router)
app.include_router(analytics_router)
app.include_router(config_router)
app.include_router(members_router)
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(admin_chat_router)



# Mount uploads static path for inspecting files
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Mount static frontend
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Health Endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Autonomous Hackathon Concierge & Event Operations Agent",
        "team": "Gem",
        "members": ["Niharika Nayak", "S Grishmee", "Jagana Harika", "Jigyansa Nayak"]
    }

@app.get("/")
async def serve_index():
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {
        "message": "Autonomous Hackathon Concierge & Event Operations API is online.",
        "docs_url": "/docs",
        "team": "Gem"
    }

@app.get("/admin")
async def serve_admin():
    return RedirectResponse(url="/?portal=organizer")

@app.get("/participant")
async def serve_participant():
    return RedirectResponse(url="/?portal=participant")

# Fallback for SPA routing
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path.startswith("uploads/"):
        return {"error": "API route not found"}
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Autonomous Hackathon Concierge API"}

@app.on_event("startup")
def on_startup():
    print("=" * 60)
    print("[STARTUP] Initializing Autonomous Hackathon Concierge & Event Operations Agent...")
    print("[TEAM GEM] Niharika Nayak, S Grishmee, Jagana Harika, Jigyansa Nayak")
    print("=" * 60)
    init_db()
    seed_database()
    print("[SERVER] All systems ready and listening on http://localhost:8000")

if __name__ == "__main__":
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
