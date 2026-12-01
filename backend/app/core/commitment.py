"""TerraLedger commitment scheme v1. See docs/commitment-spec.md.

Must stay byte-for-byte compatible with blockchain-service (TypeScript).
Any change requires a new version + new test vectors.
"""
import hashlib
import json
import secrets as _secrets

DOMAIN_SEPARATOR = b"TERRALEDGER-COMMIT-V1"
SCHEMA_VERSION = 1


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def document_hash(file_bytes: bytes) -> str:
    """H_document: SHA-256 of the exact file bytes, lowercase hex."""
    return sha256_hex(file_bytes)


def canonical_payload(event_id: str, event_type: str, document_hash_hex: str,
                      prior_event_id: str | None, created_at: str) -> bytes:
    """Canonical JSON: sorted keys, no whitespace, UTF-8. Strings/ints/null only (no floats)."""
    payload = {
        "v": SCHEMA_VERSION,
        "event_id": event_id,
        "event_type": event_type,
        "document_hash": document_hash_hex.lower(),
        "prior_event_id": prior_event_id,
        "created_at": created_at,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def event_hash(payload_bytes: bytes) -> str:
    """H_event: SHA-256 of canonical payload bytes, lowercase hex."""
    return sha256_hex(payload_bytes)


def new_secret() -> bytes:
    return _secrets.token_bytes(32)


def commitment(secret: bytes, event_hash_hex: str) -> str:
    """C = SHA-256(DOMAIN_SEPARATOR || secret(32 bytes) || H_event(32 raw bytes))."""
    if len(secret) != 32:
        raise ValueError("secret must be 32 bytes")
    h_event = bytes.fromhex(event_hash_hex)
    if len(h_event) != 32:
        raise ValueError("event hash must be 32 bytes")
    return sha256_hex(DOMAIN_SEPARATOR + secret + h_event)


def verify_commitment(secret: bytes, payload_bytes: bytes, expected_c: str) -> bool:
    return _secrets.compare_digest(commitment(secret, event_hash(payload_bytes)), expected_c.lower())
