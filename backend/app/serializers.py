def doc_out(d):
    return {"id": d.id, "case_id": d.case_id, "document_type": d.document_type, "filename": d.filename,
            "sha256_hash": d.sha256_hash, "supersedes_document_id": d.supersedes_document_id,
            "uploaded_by": d.uploaded_by, "uploaded_at": d.uploaded_at}


def explorer_url(network, tx_id):
    if not tx_id:
        return None
    return f"https://{network}.cardanoscan.io/transaction/{tx_id}" if network != "mainnet" else f"https://cardanoscan.io/transaction/{tx_id}"


def tx_out(t, **extra):
    return {"explorer_url": explorer_url(t.network, t.tx_id), "id": t.id, "event_id": t.verification_event_id, "network": t.network, "tx_id": t.tx_id,
            "status": t.status, "submitted_at": t.submitted_at, "confirmed_at": t.confirmed_at,
            "failure_reason": t.failure_reason, **extra}


def event_out(e, tx=None):  # never includes the secret
    return {"id": e.id, "case_id": e.case_id, "document_id": e.document_id, "prior_event_id": e.prior_event_id,
            "event_type": e.event_type, "commitment": e.commitment, "created_at": e.created_at,
            "anchor": tx_out(tx) if tx else None}


def case_out(c, **extra):
    return {"id": c.id, "case_reference": c.case_reference, "parcel_ref": c.parcel_ref, "title": c.title,
            "case_type": c.case_type, "status": c.status, "created_at": c.created_at, **extra}


def ref_out(r):
    return {"id": r.id, "case_id": r.case_id, "source_system": r.source_system, "reference_type": r.reference_type,
            "reference_value": r.reference_value, "status": r.status}


def flag_out(f):
    return {"id": f.id, "case_id": f.case_id, "flag_type": f.flag_type, "description": f.description,
            "related_document_ids": f.related_document_ids or [], "status": f.status,
            "resolution_notes": f.resolution_notes, "detected_at": f.detected_at, "resolved_at": f.resolved_at}
