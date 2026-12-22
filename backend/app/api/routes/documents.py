import os
import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.models.models import Document, User
from app.api.deps import get_current_user

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def _sanitize_filename(name: str) -> str:
    base_name = os.path.basename(name or "document")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name)
    return cleaned[:120] or "document"


@router.get("")
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "content_type": d.content_type,
            "category": d.category,
            "file_size": d.file_size,
            "created_at": d.created_at.isoformat(),
        }
        for d in docs
    ]


@router.post("/upload", status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("cv"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    safe_original = _sanitize_filename(file.filename or "")
    ext = os.path.splitext(safe_original)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, DOCX, TXT.",
        )

    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty file is not allowed.")
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit.")

    # Basic file-signature verification to block disguised executables
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Invalid PDF file content.")
    if ext == ".docx" and not data.startswith(b"PK"):
        raise HTTPException(status_code=400, detail="Invalid DOCX file content.")

    user_dir = os.path.realpath(os.path.join(settings.UPLOAD_DIR, f"user_{current_user.id}"))
    os.makedirs(user_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    storage_path = os.path.realpath(os.path.join(user_dir, safe_name))

    # Prevent path traversal
    if not storage_path.startswith(user_dir + os.sep):
        raise HTTPException(status_code=400, detail="Invalid storage path.")

    with open(storage_path, "wb") as f:
        f.write(data)

    doc = Document(
        user_id=current_user.id,
        filename=safe_original,
        content_type=file.content_type or "application/octet-stream",
        storage_path=storage_path,
        file_size=len(data),
        category=category.strip()[:60] or "cv",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {
        "id": doc.id,
        "filename": doc.filename,
        "category": doc.category,
        "file_size": doc.file_size,
        "created_at": doc.created_at.isoformat(),
    }


@router.get("/{doc_id}/download")
def download_document(doc_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc or not os.path.exists(doc.storage_path):
        raise HTTPException(status_code=404, detail="Document not found.")
    return FileResponse(doc.storage_path, filename=doc.filename, media_type=doc.content_type)


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    if os.path.exists(doc.storage_path):
        os.remove(doc.storage_path)
    db.delete(doc)
    db.commit()
