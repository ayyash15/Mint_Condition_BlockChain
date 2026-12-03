"""MVP data model (docs: TerraLedger MVP Data Model). JSONB / UUID[] on PostgreSQL."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

JSONType = JSON().with_variant(JSONB(), "postgresql")
UuidArray = JSON().with_variant(ARRAY(Uuid(as_uuid=False)), "postgresql")  # list of uuid strings


def now() -> datetime:
    return datetime.now(timezone.utc)


def _pk():
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def _ts(**kw):
    return mapped_column(DateTime(timezone=True), default=now, **kw)


class Organisation(Base):
    __tablename__ = "organisations"
    id: Mapped[uuid.UUID] = _pk()
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = _ts()


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = _pk()
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisations.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(30), default="notary")
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = _ts()


class ParcelCase(Base):
    __tablename__ = "parcel_cases"
    id: Mapped[uuid.UUID] = _pk()
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisations.id"), index=True)
    case_reference: Mapped[str] = mapped_column(String(40), unique=True)
    parcel_ref: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(300))
    case_type: Mapped[str] = mapped_column(String(50), default="deed_verification")
    status: Mapped[str] = mapped_column(String(30), default="open")
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = _ts()


class SourceReference(Base):
    __tablename__ = "source_references"
    id: Mapped[uuid.UUID] = _pk()
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parcel_cases.id"), index=True)
    source_system: Mapped[str] = mapped_column(String(100))
    reference_type: Mapped[str] = mapped_column(String(50))
    reference_value: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(30), default="active")


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[uuid.UUID] = _pk()
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parcel_cases.id"), index=True)
    document_type: Mapped[str] = mapped_column(String(50), default="deed")
    filename: Mapped[str] = mapped_column(String(255))
    object_key: Mapped[str] = mapped_column(String(400))
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(50), default="upload")
    source_reference_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("source_references.id"), nullable=True)
    supersedes_document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    uploaded_at: Mapped[datetime] = _ts()


class VerificationEvent(Base):
    __tablename__ = "verification_events"
    id: Mapped[uuid.UUID] = _pk()
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parcel_cases.id"), index=True)
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("documents.id"), nullable=True, index=True)
    prior_event_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("verification_events.id"), nullable=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    event_type: Mapped[str] = mapped_column(String(50))
    payload = mapped_column(JSONType)
    payload_digest: Mapped[str] = mapped_column(String(64))  # H_event
    commitment: Mapped[str] = mapped_column(String(64))  # C (only this goes on-chain)
    secret_encrypted: Mapped[str] = mapped_column(Text)  # Fernet-encrypted 32-byte secret
    created_at: Mapped[datetime] = _ts()


class BlockchainTransaction(Base):
    __tablename__ = "blockchain_transactions"
    id: Mapped[uuid.UUID] = _pk()
    verification_event_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("verification_events.id"), index=True)
    network: Mapped[str] = mapped_column(String(30))
    tx_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    submitted_at: Mapped[datetime] = _ts()
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class ConflictFlag(Base):
    __tablename__ = "conflict_flags"
    id: Mapped[uuid.UUID] = _pk()
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parcel_cases.id"), index=True)
    flag_type: Mapped[str] = mapped_column(String(50))
    related_document_ids = mapped_column(UuidArray, nullable=True)
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open")
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = _ts()
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[uuid.UUID] = _pk()
    case_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("parcel_cases.id"), index=True)
    snapshot_data = mapped_column(JSONType)
    hashed_token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = _ts()
    expiry_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
