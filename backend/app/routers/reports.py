import base64
import io
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import qrcode
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..core.commitment import document_hash
from ..db import get_db
from ..deps import current_user, get_case, read_upload
from ..models import BlockchainTransaction, Document, Organisation, Report, User, VerificationEvent
from ..security import sha256_hex_str

router = APIRouter(tags=["reports"])


class ReportIn(BaseModel):
    expiry_days: int = Field(30, ge=1, le=365)


def _aware(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _qr_data_url(url: str) -> str:
    buf = io.BytesIO()
    qrcode.make(url).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@router.post("/api/cases/{case_id}/reports", status_code=201)
def create_report(case_id: uuid.UUID, body: ReportIn = ReportIn(), db: Session = Depends(get_db),
                  user: User = Depends(current_user)):
    case = get_case(db, case_id, user)
    org = db.get(Organisation, case.org_id)
    docs = db.scalars(select(Document).where(Document.case_id == case.id).order_by(Document.uploaded_at)).all()
    items = []
    for d in docs:
        ev = db.scalar(select(VerificationEvent).where(VerificationEvent.document_id == d.id)
                       .order_by(VerificationEvent.created_at.desc()).limit(1))
        items.append({"document_id": str(d.id), "document_type": d.document_type, "filename": d.filename,
                      "sha256_hash": d.sha256_hash, "uploaded_at": d.uploaded_at.isoformat(),
                      "event_id": str(ev.id) if ev else None, "commitment": ev.commitment if ev else None})
    snapshot = {"organisation": org.name, "case_reference": case.case_reference, "parcel_ref": case.parcel_ref,
                "title": case.title, "generated_at": datetime.now(timezone.utc).isoformat(), "documents": items}
    token = secrets.token_urlsafe(32)  # shown once; only its hash is stored
    report = Report(case_id=case.id, snapshot_data=snapshot, hashed_token=sha256_hex_str(token), created_by=user.id,
                    expiry_at=datetime.now(timezone.utc) + timedelta(days=body.expiry_days))
    db.add(report)
    db.commit()
    url = f"{settings.public_base_url.rstrip('/')}/verify/{token}"
    return {"report_id": report.id, "token": token, "verify_url": url, "qr_png_data_url": _qr_data_url(url),
            "expires_at": report.expiry_at}


@router.post("/api/reports/{report_id}/revoke")
def revoke_report(report_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    r = db.get(Report, report_id)
    if not r:
        raise HTTPException(404, "Report not found")
    get_case(db, r.case_id, user)
    r.revoked = True
    db.commit()
    return {"report_id": r.id, "revoked": True}


# ---------- public (no login) ----------
def _load_report(db: Session, reference: str) -> Report:
    r = db.scalar(select(Report).where(Report.hashed_token == sha256_hex_str(reference)))
    if not r:
        raise HTTPException(404, "Report not found")
    if r.revoked or _aware(r.expiry_at) < datetime.now(timezone.utc):
        raise HTTPException(410, "This report has expired or been revoked")
    return r


def _anchor_for(db: Session, event_id: str | None):
    if not event_id:
        return None
    tx = db.scalar(select(BlockchainTransaction).where(BlockchainTransaction.verification_event_id == uuid.UUID(event_id))
                   .order_by(BlockchainTransaction.submitted_at.desc()).limit(1))
    return {"network": tx.network, "tx_id": tx.tx_id, "status": tx.status, "confirmed_at": tx.confirmed_at} if tx else None


@router.get("/api/public/verify/{reference}")
def public_view(reference: str, db: Session = Depends(get_db)):
    """Limited public view: no filenames, parcel details, titles, user data or secrets."""
    r = _load_report(db, reference)
    s = r.snapshot_data
    return {"organisation": s["organisation"], "case_reference": s["case_reference"],
            "generated_at": s["generated_at"], "expires_at": r.expiry_at,
            "documents": [{"document_type": d["document_type"], "sha256_hash": d["sha256_hash"],
                           "uploaded_at": d["uploaded_at"], "anchor": _anchor_for(db, d["event_id"])}
                          for d in s["documents"]],
            "disclaimer": "Proves a document is unchanged since anchoring. Not proof of legal ownership."}


@router.post("/api/public/verify/{reference}/check")
async def public_check(reference: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    r = _load_report(db, reference)
    h = document_hash(await read_upload(file))
    hit = next((d for d in r.snapshot_data["documents"] if d["sha256_hash"] == h), None)
    if not hit:
        return {"result": "NOT_FOUND", "computed_hash": h}
    return {"result": "MATCH", "computed_hash": h, "document_type": hit["document_type"],
            "uploaded_at": hit["uploaded_at"], "anchor": _anchor_for(db, hit["event_id"])}
