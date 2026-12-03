import uuid

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, get_case
from ..models import BlockchainTransaction, ConflictFlag, Document, ParcelCase, User, VerificationEvent
from ..serializers import case_out, doc_out, flag_out, tx_out

router = APIRouter(prefix="/api/cases", tags=["cases"])


class CaseIn(BaseModel):
    parcel_ref: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=300)
    case_type: str = "deed_verification"
    case_reference: str | None = Field(default=None, max_length=40)


@router.post("", status_code=201)
def create_case(body: CaseIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    ref = body.case_reference or f"TL-{uuid.uuid4().hex[:8].upper()}"
    c = ParcelCase(org_id=user.org_id, case_reference=ref, parcel_ref=body.parcel_ref, title=body.title,
                   case_type=body.case_type, created_by=user.id)
    db.add(c)
    db.commit()
    return case_out(c, document_count=0)


@router.get("")
def list_cases(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
               db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(ParcelCase).where(ParcelCase.org_id == user.org_id)
                      .order_by(ParcelCase.created_at.desc()).limit(limit).offset(offset)).all()
    counts = dict(db.execute(select(Document.case_id, func.count()).where(Document.case_id.in_([r.id for r in rows]))
                             .group_by(Document.case_id)).all()) if rows else {}
    total = db.scalar(select(func.count()).select_from(ParcelCase).where(ParcelCase.org_id == user.org_id))
    return {"total": total, "items": [case_out(r, document_count=counts.get(r.id, 0)) for r in rows]}


@router.get("/{case_id}")
def get_case_detail(case_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = get_case(db, case_id, user)
    n = db.scalar(select(func.count()).select_from(Document).where(Document.case_id == c.id))
    return case_out(c, document_count=n)


@router.get("/{case_id}/documents")
def list_documents(case_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = get_case(db, case_id, user)
    docs = db.scalars(select(Document).where(Document.case_id == c.id).order_by(Document.uploaded_at.desc())).all()
    return [doc_out(d) for d in docs]


@router.get("/{case_id}/timeline")
def timeline(case_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = get_case(db, case_id, user)
    events = db.scalars(select(VerificationEvent).where(VerificationEvent.case_id == c.id)
                        .order_by(VerificationEvent.created_at.asc())).all()
    out = []
    for e in events:
        doc = db.get(Document, e.document_id) if e.document_id else None
        actor = db.get(User, e.actor_id)
        tx = db.scalar(select(BlockchainTransaction).where(BlockchainTransaction.verification_event_id == e.id)
                       .order_by(BlockchainTransaction.submitted_at.desc()).limit(1))
        out.append({"event_id": e.id, "event_type": e.event_type, "created_at": e.created_at,
                    "actor": {"id": actor.id, "full_name": actor.full_name},
                    "document": doc_out(doc) if doc else None, "commitment": e.commitment,
                    "prior_event_id": e.prior_event_id, "anchor": tx_out(tx) if tx else None})
    flags = db.scalars(select(ConflictFlag).where(ConflictFlag.case_id == c.id).order_by(ConflictFlag.detected_at)).all()
    return {"case": case_out(c), "events": out, "flags": [flag_out(f) for f in flags]}
