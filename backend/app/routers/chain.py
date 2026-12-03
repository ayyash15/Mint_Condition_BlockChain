import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import current_user, get_case, get_event
from ..models import BlockchainTransaction, Document, User, VerificationEvent
from ..serializers import explorer_url, tx_out
from ..services.chain import ChainError, get_chain
from ..services.events import commitment_is_valid

router = APIRouter(tags=["blockchain"])


@router.post("/api/events/{event_id}/anchor", status_code=202)
def anchor_event(event_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user),
                 chain=Depends(get_chain)):
    ev = get_event(db, event_id, user)
    prior = db.scalars(select(BlockchainTransaction).where(BlockchainTransaction.verification_event_id == ev.id)
                       .order_by(BlockchainTransaction.submitted_at.desc())).all()
    live = next((t for t in prior if t.status != "FAILED"), None)
    if live:  # already anchored / in flight: idempotent
        return tx_out(live)
    key = str(ev.id) if not prior else f"{ev.id}:retry{len(prior)}"
    try:
        res = chain.anchor(key, ev.commitment, str(ev.id))  # ONLY C + opaque ref leave the backend
    except ChainError as e:
        raise HTTPException(502, f"Blockchain service error: {e}")
    tx = BlockchainTransaction(verification_event_id=ev.id, network=settings.chain_network,
                               tx_id=res.get("tx_id"), status=res.get("status", "PENDING"))
    db.add(tx)
    db.commit()
    return tx_out(tx)


@router.get("/api/blockchain/transactions/{tx_row_id}")
def get_transaction(tx_row_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user),
                    chain=Depends(get_chain)):
    tx = db.get(BlockchainTransaction, tx_row_id)
    if not tx:
        raise HTTPException(404, "Transaction not found")
    ev = db.get(VerificationEvent, tx.verification_event_id)
    get_case(db, ev.case_id, user)
    stale = False
    if tx.status == "PENDING" and tx.tx_id:
        try:
            res = chain.tx_status(tx.tx_id)
            tx.status = res.get("status", tx.status)
            if tx.status == "CONFIRMED":
                tx.confirmed_at = datetime.now(timezone.utc)
            if tx.status == "FAILED":
                tx.failure_reason = res.get("failure_reason")
            db.commit()
        except ChainError:
            stale = True  # service unreachable: return last known status
    return tx_out(tx, stale=stale)


@router.post("/api/events/{event_id}/verify-onchain")
def verify_onchain(event_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user),
                   chain=Depends(get_chain)):
    """Independent check: recompute C from the stored payload + secret, then compare with the commitment
    actually read back from the Cardano transaction metadata."""
    ev = get_event(db, event_id, user)
    tx = db.scalar(select(BlockchainTransaction).where(BlockchainTransaction.verification_event_id == ev.id,
                                                       BlockchainTransaction.status != "FAILED")
                   .order_by(BlockchainTransaction.submitted_at.desc()))
    if not tx or not tx.tx_id:
        raise HTTPException(409, "Event has not been anchored yet")
    doc = db.get(Document, ev.document_id) if ev.document_id else None
    local_ok = commitment_is_valid(ev, doc)
    try:
        meta = chain.tx_metadata(tx.tx_id)
    except ChainError as e:
        raise HTTPException(502, f"Blockchain service error: {e}")
    onchain_ok = str(meta.get("c", "")).lower() == ev.commitment and str(meta.get("ref", "")) == str(ev.id)
    return {"result": "VERIFIED" if (local_ok and onchain_ok) else "MISMATCH",
            "local_commitment_valid": local_ok, "onchain_commitment_match": onchain_ok,
            "tx_id": tx.tx_id, "network": tx.network, "tx_status": tx.status,
            "explorer_url": explorer_url(tx.network, tx.tx_id)}
