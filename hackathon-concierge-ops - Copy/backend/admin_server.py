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

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Adjust path to import backend modules properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import UPLOADS_DIR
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
    title="Redesigned Hackathon Admin Console (Port 5666)",
    description="Streamlined, instruction-compliant Organizer administration panel running independently on Port 5666.",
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


# Mount uploads static path
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Mount redesigned static admin frontend
STATIC_ADMIN_DIR = Path(__file__).resolve().parent / "static_admin"
if STATIC_ADMIN_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_ADMIN_DIR)), name="static")

@app.get("/")
async def serve_admin_index():
    admin_html = STATIC_ADMIN_DIR / "admin.html"
    if admin_html.exists():
        return FileResponse(str(admin_html))
    return {"message": "Admin Server Port 5666 Offline."}

@app.get("/admin.js")
async def serve_admin_js():
    admin_js = STATIC_ADMIN_DIR / "admin.js"
    if admin_js.exists():
        return FileResponse(str(admin_js))
    return {"message": "JS file not found."}

@app.get("/{full_path:path}")
async def serve_spa_fallback(full_path: str):
    if full_path.startswith("api/") or full_path.startswith("uploads/"):
        return {"error": "API route not found"}
    admin_html = STATIC_ADMIN_DIR / "admin.html"
    if admin_html.exists():
        return FileResponse(str(admin_html))
    return {"message": "Redesigned Hackathon Admin Console"}

@app.on_event("startup")
def on_startup():
    print("=" * 60)
    print("[STARTUP] Redesigned Hackathon Admin Console Server Running on Port 5666...")
    print("=" * 60)
    init_db()

if __name__ == "__main__":
    uvicorn.run("admin_server:app", host="0.0.0.0", port=5666, reload=True)
