import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.commitment import canonical_payload, commitment, event_hash, new_secret, verify_commitment
from ..models import Document, ParcelCase, User, VerificationEvent
from ..security import decrypt_secret, encrypt_secret

ANCHOR_EVENT = "DOCUMENT_ANCHORED"


def utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_anchor_event(db: Session, case: ParcelCase, doc: Document, actor: User) -> VerificationEvent:
    """Build payload -> H_event -> random secret -> commitment C. Secret stays encrypted in DB."""
    prior = db.scalar(select(VerificationEvent).where(VerificationEvent.case_id == case.id)
                      .order_by(VerificationEvent.created_at.desc()).limit(1))
    event_id = uuid.uuid4()
    payload_bytes = canonical_payload(str(event_id), ANCHOR_EVENT, doc.sha256_hash,
                                      str(prior.id) if prior else None, utc_iso())
    h_event = event_hash(payload_bytes)
    secret = new_secret()
    ev = VerificationEvent(
        id=event_id, case_id=case.id, document_id=doc.id, prior_event_id=prior.id if prior else None,
        actor_id=actor.id, event_type=ANCHOR_EVENT, payload=json.loads(payload_bytes),
        payload_digest=h_event, commitment=commitment(secret, h_event), secret_encrypted=encrypt_secret(secret),
    )
    db.add(ev)
    return ev


def commitment_is_valid(ev: VerificationEvent, doc: Document | None = None) -> bool:
    """Recompute C from the stored payload + secret and compare (and bind to the document hash)."""
    p = ev.payload
    payload_bytes = canonical_payload(p["event_id"], p["event_type"], p["document_hash"], p["prior_event_id"], p["created_at"])
    ok = verify_commitment(decrypt_secret(ev.secret_encrypted), payload_bytes, ev.commitment)
    ok = ok and event_hash(payload_bytes) == ev.payload_digest
    if doc is not None:
        ok = ok and p["document_hash"] == doc.sha256_hash
    return ok
