import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, get_case
from ..models import ConflictFlag, SourceReference, User
from ..serializers import flag_out, ref_out
from ..services.conflicts import check_source_reference

router = APIRouter(tags=["conflicts"])


class RefIn(BaseModel):
    source_system: str = Field(min_length=1, max_length=100)
    reference_type: str = Field(min_length=1, max_length=50)  # e.g. deed_no, folio, parcel_ref, plan_no
    reference_value: str = Field(min_length=1, max_length=200)


class ResolveIn(BaseModel):
    status: Literal["resolved", "dismissed"]
    resolution_notes: str = Field(min_length=3, max_length=2000)


@router.post("/api/cases/{case_id}/source-references", status_code=201)
def add_reference(case_id: uuid.UUID, body: RefIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = get_case(db, case_id, user)
    ref = SourceReference(case_id=case.id, **body.model_dump())
    db.add(ref)
    db.flush()
    flags = check_source_reference(db, case, ref)
    db.commit()
    return {"reference": ref_out(ref), "new_flags": [flag_out(f) for f in flags]}


@router.get("/api/cases/{case_id}/source-references")
def list_references(case_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    case = get_case(db, case_id, user)
    return [ref_out(r) for r in db.scalars(select(SourceReference).where(SourceReference.case_id == case.id))]


@router.get("/api/cases/{case_id}/flags")
def list_flags(case_id: uuid.UUID, status: str | None = None, db: Session = Depends(get_db),
               user: User = Depends(current_user)):
    case = get_case(db, case_id, user)
    q = select(ConflictFlag).where(ConflictFlag.case_id == case.id).order_by(ConflictFlag.detected_at.desc())
    if status:
        q = q.where(ConflictFlag.status == status)
    return [flag_out(f) for f in db.scalars(q)]


@router.post("/api/flags/{flag_id}/resolve")
def resolve_flag(flag_id: uuid.UUID, body: ResolveIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    f = db.get(ConflictFlag, flag_id)
    if not f:
        raise HTTPException(404, "Flag not found")
    get_case(db, f.case_id, user)
    f.status, f.resolution_notes = body.status, body.resolution_notes
    f.resolved_by, f.resolved_at = user.id, datetime.now(timezone.utc)
    db.commit()
    return flag_out(f)
