import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import current_user, get_case, get_event
from ..models import BlockchainTransaction, User, VerificationEvent
from ..serializers import tx_out
from ..services.chain import ChainError, get_chain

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
