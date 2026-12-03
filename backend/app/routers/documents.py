import os
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..core.commitment import document_hash
from ..db import get_db
from ..deps import current_user, get_case, read_upload
from ..models import Document, User
from ..serializers import doc_out, event_out
from ..serializers import flag_out
from ..services.conflicts import check_duplicate_file
from ..services.events import create_anchor_event
from ..storage import get_storage

router = APIRouter(tags=["documents"])


@router.post("/api/cases/{case_id}/documents", status_code=201)
async def upload_document(case_id: uuid.UUID, file: UploadFile = File(...), document_type: str = Form("deed"),
                          supersedes_document_id: uuid.UUID | None = Form(None),
                          db: Session = Depends(get_db), user: User = Depends(current_user),
                          storage=Depends(get_storage)):
    case = get_case(db, case_id, user)
    data = await read_upload(file, pdf_only=True)
    if supersedes_document_id:
        old = db.get(Document, supersedes_document_id)
        if not old or old.case_id != case.id:
            raise HTTPException(400, "supersedes_document_id must be a document in the same case")

    doc_id = uuid.uuid4()
    doc = Document(id=doc_id, case_id=case.id, document_type=document_type,
                   filename=os.path.basename(file.filename or "document.pdf")[:255],
                   object_key=f"{case.org_id}/{case.id}/{doc_id}.pdf", sha256_hash=document_hash(data),
                   supersedes_document_id=supersedes_document_id, uploaded_by=user.id)
    db.add(doc)
    db.flush()
    event = create_anchor_event(db, case, doc, user)
    flags = check_duplicate_file(db, case, doc)
    storage.put(doc.object_key, data)
    db.commit()
    return {"document": doc_out(doc), "event": event_out(event), "new_flags": [flag_out(f) for f in flags],
            "next": f"POST /api/events/{event.id}/anchor"}
