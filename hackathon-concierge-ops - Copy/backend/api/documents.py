import os
import uuid
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from typing import List, Dict, Any

from config import UPLOADS_DIR
from database import get_connection, log_activity
from rag_engine import rag_engine

router = APIRouter(prefix="/api/documents", tags=["documents"])

@router.get("")
def list_documents():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM documents ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    # Validate extension
    filename = file.filename or "uploaded_file"
    file_ext = Path(filename).suffix.lower().lstrip(".")
    
    allowed_exts = ["pdf", "txt", "md", "markdown", "text", "csv", "json"]
    if file_ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: .{file_ext}. Please upload PDF, TXT, or Markdown documents."
        )

    doc_id = f"doc_{uuid.uuid4().hex[:10]}"
    saved_path = UPLOADS_DIR / f"{doc_id}_{filename}"

    try:
        # Save file to disk
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = saved_path.stat().st_size
        if file_size == 0:
            saved_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="Uploaded file is empty (0 bytes).")

        # Process and index immediately through RAG Pipeline
        result = rag_engine.process_and_index_document(
            doc_id=doc_id,
            file_path=saved_path,
            filename=filename,
            file_type=file_ext,
            file_size=file_size
        )
        return {
            "success": True,
            "message": f"Successfully indexed '{filename}' ({result['total_pages']} pages, {result['total_chunks']} chunks)",
            "document": result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@router.get("/{doc_id}/chunks")
def get_document_chunks(doc_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.document_id, c.chunk_index, c.page_number, c.content, c.token_count, c.created_at, d.filename
        FROM chunks c
        JOIN documents d ON c.document_id = d.id
        WHERE c.document_id = ?
        ORDER BY c.chunk_index ASC
    """, (doc_id,))
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        raise HTTPException(status_code=404, detail="Document chunks not found.")
    return [dict(r) for r in rows]

@router.delete("/{doc_id}")
def delete_document(doc_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
    doc = cursor.fetchone()
    if not doc:
        conn.close()
        raise HTTPException(status_code=404, detail="Document not found.")

    filename = doc["filename"]

    # Delete chunks
    cursor.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
    # Delete document record
    cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()

    # Clean file from disk
    for f in UPLOADS_DIR.glob(f"{doc_id}_*"):
        f.unlink(missing_ok=True)

    log_activity("document_deleted", f"Document Removed: {filename}", f"Organizer deleted {filename} and all indexed vector chunks.", {"doc_id": doc_id})

    return {"success": True, "message": f"Document '{filename}' and all associated vector chunks removed."}
