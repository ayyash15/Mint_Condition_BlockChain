import uuid

import jwt
from fastapi import Depends, HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import Document, ParcelCase, User, VerificationEvent
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not creds:
        raise HTTPException(401, "Not authenticated")
    try:
        data = decode_token(creds.credentials)
        user = db.get(User, uuid.UUID(data["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401, "Invalid or expired token")
    if not user or user.status != "active":
        raise HTTPException(401, "Invalid or expired token")
    return user


def get_case(db: Session, case_id: uuid.UUID, user: User) -> ParcelCase:
    case = db.get(ParcelCase, case_id)
    if not case or case.org_id != user.org_id:  # tenant isolation: other orgs look like "not found"
        raise HTTPException(404, "Case not found")
    return case


def get_document(db: Session, doc_id: uuid.UUID, user: User) -> Document:
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    get_case(db, doc.case_id, user)
    return doc


def get_event(db: Session, event_id: uuid.UUID, user: User) -> VerificationEvent:
    ev = db.get(VerificationEvent, event_id)
    if not ev:
        raise HTTPException(404, "Event not found")
    get_case(db, ev.case_id, user)
    return ev


async def read_upload(file: UploadFile, pdf_only: bool = False) -> bytes:
    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"File too large (max {settings.max_upload_mb} MB)")
    if not data:
        raise HTTPException(400, "Empty file")
    if pdf_only and not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Only PDF files are accepted")
    return data
