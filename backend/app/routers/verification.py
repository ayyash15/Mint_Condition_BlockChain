import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.commitment import document_hash
from ..db import get_db
from ..deps import current_user, get_document, read_upload
from ..models import BlockchainTransaction, Document, ParcelCase, User, VerificationEvent
from ..serializers import tx_out
from ..services.events import commitment_is_valid

router = APIRouter(tags=["verification"])


def match_info(db: Session, doc: Document) -> dict:
    case = db.get(ParcelCase, doc.case_id)
    ev = db.scalar(select(VerificationEvent).where(VerificationEvent.document_id == doc.id)
                   .order_by(VerificationEvent.created_at.desc()).limit(1))
    tx = db.scalar(select(BlockchainTransaction).where(BlockchainTransaction.verification_event_id == ev.id)
                   .order_by(BlockchainTransaction.submitted_at.desc()).limit(1)) if ev else None
    newer = db.scalar(select(Document).where(Document.supersedes_document_id == doc.id).limit(1))
    return {"document_id": doc.id, "filename": doc.filename, "document_type": doc.document_type,
            "uploaded_at": doc.uploaded_at, "case_id": case.id, "case_reference": case.case_reference,
            "superseded_by": newer.id if newer else None,
            "event_id": ev.id if ev else None,
            "commitment_valid": commitment_is_valid(ev, doc) if ev else False,
            "anchor": tx_out(tx) if tx else None}


@router.post("/api/verification/check")
async def check(file: UploadFile = File(...), document_id: uuid.UUID | None = Form(None),
                db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Re-upload a file. With document_id: MATCH / MISMATCH against that document.
    Without: search the organisation for the hash -> MATCH / NOT_FOUND."""
    h = document_hash(await read_upload(file))
    if document_id:
        doc = get_document(db, document_id, user)
        return {"result": "MATCH" if doc.sha256_hash == h else "MISMATCH", "computed_hash": h,
                "stored_hash": doc.sha256_hash, "matches": [match_info(db, doc)] if doc.sha256_hash == h else []}
    docs = db.scalars(select(Document).join(ParcelCase, ParcelCase.id == Document.case_id)
                      .where(ParcelCase.org_id == user.org_id, Document.sha256_hash == h)).all()
    return {"result": "MATCH" if docs else "NOT_FOUND", "computed_hash": h, "stored_hash": None,
            "matches": [match_info(db, d) for d in docs]}
