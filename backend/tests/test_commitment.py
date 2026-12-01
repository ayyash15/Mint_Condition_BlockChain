import json
from pathlib import Path

from app.core.commitment import (canonical_payload, commitment, document_hash,
                                 event_hash, new_secret, verify_commitment)

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "docs" / "test-vectors.json").read_text())["vectors"]


def test_vector_1_full_chain():
    v = VECTORS[0]
    hd = document_hash(v["document_utf8"].encode())
    assert hd == v["document_hash"]
    p = canonical_payload("3f2b9c1e-0000-4000-8000-000000000001", "DOCUMENT_ANCHORED", hd, None, "2026-12-02T00:00:00Z")
    assert p.decode() == v["canonical_payload"]
    assert event_hash(p) == v["event_hash"]
    assert commitment(bytes.fromhex(v["secret_hex"]), v["event_hash"]) == v["commitment"]


def test_vector_2_with_prior():
    v = VECTORS[1]
    assert event_hash(v["canonical_payload"].encode()) == v["event_hash"]
    assert commitment(bytes.fromhex(v["secret_hex"]), v["event_hash"]) == v["commitment"]


def test_modified_file_mismatches():
    assert VECTORS[2]["document_hash"] != VECTORS[0]["document_hash"]


def test_verify_roundtrip_and_tamper():
    s = new_secret()
    p = canonical_payload("e1", "DOCUMENT_ANCHORED", "00" * 32, None, "2026-12-02T00:00:00Z")
    c = commitment(s, event_hash(p))
    assert verify_commitment(s, p, c)
    assert not verify_commitment(new_secret(), p, c)
    assert not verify_commitment(s, p.replace(b"e1", b"e2"), c)


def test_key_order_does_not_matter():
    a = canonical_payload("e", "T", "ab" * 32, None, "t")
    assert a.startswith(b'{"created_at"')
