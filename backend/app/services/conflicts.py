"""Rule-based inconsistency flags. They ask for HUMAN REVIEW; they never accuse anyone or decide ownership."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ConflictFlag, Document, ParcelCase, SourceReference

REVIEW_NOTE = "Requires human review; this is not a finding of fraud or of legal ownership."


def _flag(db: Session, case: ParcelCase, flag_type: str, description: str, doc_ids=()):
    dup = db.scalar(select(ConflictFlag).where(ConflictFlag.case_id == case.id, ConflictFlag.flag_type == flag_type,
                                               ConflictFlag.status == "open", ConflictFlag.description == description))
    if dup:
        return None
    f = ConflictFlag(case_id=case.id, flag_type=flag_type, description=description,
                     related_document_ids=[str(i) for i in doc_ids])
    db.add(f)
    return f


def check_duplicate_file(db: Session, case: ParcelCase, doc: Document) -> list[ConflictFlag]:
    """DUPLICATE_FILE: identical file bytes already exist in this organisation."""
    rows = db.execute(select(Document, ParcelCase).join(ParcelCase, ParcelCase.id == Document.case_id)
                      .where(ParcelCase.org_id == case.org_id, Document.sha256_hash == doc.sha256_hash,
                             Document.id != doc.id)).all()
    out = []
    for other_doc, other_case in rows:
        where = "this case" if other_case.id == case.id else f"case {other_case.case_reference}"
        f = _flag(db, case, "DUPLICATE_FILE",
                  f"File '{doc.filename}' is byte-identical to '{other_doc.filename}' already recorded in {where}. {REVIEW_NOTE}",
                  [doc.id, other_doc.id])
        out.append(f)
        if other_case.id != case.id:
            out.append(_flag(db, other_case, "DUPLICATE_FILE",
                             f"File '{other_doc.filename}' is byte-identical to '{doc.filename}' newly uploaded in case {case.case_reference}. {REVIEW_NOTE}",
                             [other_doc.id, doc.id]))
    return [f for f in out if f]


def check_source_reference(db: Session, case: ParcelCase, ref: SourceReference) -> list[ConflictFlag]:
    """DUPLICATE_REFERENCE: same source reference used in another case. PARCEL_REFERENCE_MISMATCH: parcel ref disagrees with the case."""
    out = []
    others = db.execute(select(SourceReference, ParcelCase).join(ParcelCase, ParcelCase.id == SourceReference.case_id)
                        .where(ParcelCase.org_id == case.org_id, SourceReference.case_id != case.id,
                               SourceReference.source_system == ref.source_system,
                               SourceReference.reference_type == ref.reference_type,
                               SourceReference.reference_value == ref.reference_value)).all()
    for _, other_case in others:
        label = f"{ref.source_system} {ref.reference_type} {ref.reference_value}"
        out.append(_flag(db, case, "DUPLICATE_REFERENCE",
                         f"Reference '{label}' is also used in case {other_case.case_reference}. {REVIEW_NOTE}"))
        out.append(_flag(db, other_case, "DUPLICATE_REFERENCE",
                         f"Reference '{label}' is also used in case {case.case_reference}. {REVIEW_NOTE}"))
    if ref.reference_type == "parcel_ref" and ref.reference_value != case.parcel_ref:
        out.append(_flag(db, case, "PARCEL_REFERENCE_MISMATCH",
                         f"Source {ref.source_system} gives parcel reference '{ref.reference_value}' but the case parcel is "
                         f"'{case.parcel_ref}'. {REVIEW_NOTE}"))
    return [f for f in out if f]
