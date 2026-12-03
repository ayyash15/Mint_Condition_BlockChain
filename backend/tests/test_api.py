import hashlib

from app.models import VerificationEvent
from app.security import decrypt_secret
from app.services.events import commitment_is_valid
from tests.conftest import PDF_A, PDF_B, make_case, upload


def test_login_and_auth(env):
    assert env.client.post("/api/auth/login", json={"email": "a@test.lk", "password": "wrong"}).status_code == 401
    assert env.client.get("/api/cases").status_code == 401
    h = env.login()
    me = env.client.get("/api/auth/me", headers=h).json()
    assert me["organisation"]["name"] == "Office A"


def test_cases_and_tenant_isolation(env):
    ha, hb = env.login("a@test.lk"), env.login("b@test.lk")
    case = make_case(env, ha)
    assert case["case_reference"].startswith("TL-")
    assert env.client.get("/api/cases", headers=ha).json()["total"] == 1
    assert env.client.get("/api/cases", headers=hb).json()["total"] == 0
    assert env.client.get(f"/api/cases/{case['id']}", headers=hb).status_code == 404
    assert env.client.get(f"/api/cases/{case['id']}/timeline", headers=hb).status_code == 404
    assert upload(env, hb, case["id"]).status_code == 404


def test_upload_hashes_and_commits(env):
    h = env.login()
    case = make_case(env, h)
    r = upload(env, h, case["id"])
    assert r.status_code == 201
    body = r.json()
    assert body["document"]["sha256_hash"] == hashlib.sha256(PDF_A).hexdigest()
    assert "secret" not in r.text
    with env.Session() as db:
        ev = db.get(VerificationEvent, __import__("uuid").UUID(body["event"]["id"]))
        assert len(decrypt_secret(ev.secret_encrypted)) == 32
        assert ev.secret_encrypted not in r.text
        assert commitment_is_valid(ev)
    assert len(env.storage.objects) == 1  # file stored privately, bytes intact
    assert list(env.storage.objects.values())[0] == PDF_A


def test_upload_rejects_non_pdf_and_empty(env):
    h = env.login()
    case = make_case(env, h)
    assert upload(env, h, case["id"], data=b"hello not a pdf", name="x.pdf").status_code == 400
    assert upload(env, h, case["id"], data=b"", name="x.pdf").status_code == 400


def test_event_chain_and_timeline(env):
    h = env.login()
    case = make_case(env, h)
    e1 = upload(env, h, case["id"]).json()
    e2 = upload(env, h, case["id"], data=PDF_B, name="b.pdf",
                supersedes_document_id=e1["document"]["id"]).json()
    tl = env.client.get(f"/api/cases/{case['id']}/timeline", headers=h).json()["events"]
    assert [e["event_id"] for e in tl] == [e1["event"]["id"], e2["event"]["id"]]
    assert tl[1]["prior_event_id"] == e1["event"]["id"]
    assert tl[0]["anchor"] is None


def test_anchor_sends_only_commitment_and_is_idempotent(env):
    h = env.login()
    case = make_case(env, h)
    up = upload(env, h, case["id"]).json()
    ev_id = up["event"]["id"]
    r = env.client.post(f"/api/events/{ev_id}/anchor", headers=h)
    assert r.status_code == 202 and r.json()["status"] == "PENDING"
    call = env.chain.calls[0]
    assert call["commitment"] == up["event"]["commitment"] and call["ref"] == ev_id
    sent = str(call)
    assert up["document"]["sha256_hash"] not in sent and "KDY" not in sent
    r2 = env.client.post(f"/api/events/{ev_id}/anchor", headers=h)
    assert r2.json()["id"] == r.json()["id"] and len(env.chain.calls) == 1


def test_transaction_status_refresh(env):
    h = env.login()
    case = make_case(env, h)
    ev_id = upload(env, h, case["id"]).json()["event"]["id"]
    tx = env.client.post(f"/api/events/{ev_id}/anchor", headers=h).json()
    env.chain.status = "CONFIRMED"
    got = env.client.get(f"/api/blockchain/transactions/{tx['id']}", headers=h).json()
    assert got["status"] == "CONFIRMED" and got["confirmed_at"]
    tl = env.client.get(f"/api/cases/{case['id']}/timeline", headers=h).json()["events"]
    assert tl[0]["anchor"]["status"] == "CONFIRMED"


def test_chain_down(env):
    h = env.login()
    case = make_case(env, h)
    ev_id = upload(env, h, case["id"]).json()["event"]["id"]
    env.chain.down = True
    assert env.client.post(f"/api/events/{ev_id}/anchor", headers=h).status_code == 502
    env.chain.down = False
    tx = env.client.post(f"/api/events/{ev_id}/anchor", headers=h).json()
    env.chain.down = True
    got = env.client.get(f"/api/blockchain/transactions/{tx['id']}", headers=h).json()
    assert got["stale"] is True and got["status"] == "PENDING"


def test_verification_match_mismatch_notfound(env):
    h = env.login()
    case = make_case(env, h)
    doc = upload(env, h, case["id"]).json()["document"]
    f = lambda data: {"file": ("d.pdf", data, "application/pdf")}  # noqa: E731
    r = env.client.post("/api/verification/check", headers=h, files=f(PDF_A)).json()
    assert r["result"] == "MATCH" and r["matches"][0]["commitment_valid"] is True
    assert env.client.post("/api/verification/check", headers=h, files=f(PDF_B)).json()["result"] == "NOT_FOUND"
    r = env.client.post("/api/verification/check", headers=h, files=f(PDF_B), data={"document_id": doc["id"]}).json()
    assert r["result"] == "MISMATCH" and r["stored_hash"] == doc["sha256_hash"]
    r = env.client.post("/api/verification/check", headers=h, files=f(PDF_A), data={"document_id": doc["id"]}).json()
    assert r["result"] == "MATCH"
    # other organisation cannot find it
    hb = env.login("b@test.lk")
    assert env.client.post("/api/verification/check", headers=hb, files=f(PDF_A)).json()["result"] == "NOT_FOUND"


def test_superseded_flag(env):
    h = env.login()
    case = make_case(env, h)
    d1 = upload(env, h, case["id"]).json()["document"]
    d2 = upload(env, h, case["id"], data=PDF_B, supersedes_document_id=d1["id"]).json()["document"]
    r = env.client.post("/api/verification/check", headers=h,
                        files={"file": ("d.pdf", PDF_A, "application/pdf")}).json()
    assert r["matches"][0]["superseded_by"] == d2["id"]


def test_reports_and_public_view(env):
    h = env.login()
    case = make_case(env, h)
    up = upload(env, h, case["id"]).json()
    env.client.post(f"/api/events/{up['event']['id']}/anchor", headers=h)
    rep = env.client.post(f"/api/cases/{case['id']}/reports", headers=h, json={"expiry_days": 7})
    assert rep.status_code == 201
    rep = rep.json()
    assert rep["qr_png_data_url"].startswith("data:image/png;base64,") and rep["token"] in rep["verify_url"]

    pub = env.client.get(f"/api/public/verify/{rep['token']}")
    assert pub.status_code == 200
    text = pub.text
    for private in ("deed.pdf", "KDY/123/45", "Sale of Lot 7", "a@test.lk", "secret"):
        assert private not in text
    d = pub.json()["documents"][0]
    assert d["sha256_hash"] == up["document"]["sha256_hash"] and d["anchor"]["status"] == "PENDING"

    files = lambda b: {"file": ("x.pdf", b, "application/pdf")}  # noqa: E731
    assert env.client.post(f"/api/public/verify/{rep['token']}/check", files=files(PDF_A)).json()["result"] == "MATCH"
    assert env.client.post(f"/api/public/verify/{rep['token']}/check", files=files(PDF_B)).json()["result"] == "NOT_FOUND"
    assert env.client.get("/api/public/verify/not-a-token").status_code == 404

    assert env.client.post(f"/api/reports/{rep['report_id']}/revoke", headers=h).status_code == 200
    assert env.client.get(f"/api/public/verify/{rep['token']}").status_code == 410


def test_duplicate_file_flag_across_cases_and_resolve(env):
    h = env.login()
    c1, c2 = make_case(env, h), make_case(env, h, parcel_ref="KDY/999/1")
    assert upload(env, h, c1["id"]).json()["new_flags"] == []
    r = upload(env, h, c2["id"], name="copy.pdf").json()
    assert r["new_flags"][0]["flag_type"] == "DUPLICATE_FILE"
    assert "human review" in r["new_flags"][0]["description"]
    f1 = env.client.get(f"/api/cases/{c1['id']}/flags", headers=h).json()
    assert len(f1) == 1  # the original case is told too
    done = env.client.post(f"/api/flags/{f1[0]['id']}/resolve", headers=h,
                           json={"status": "resolved", "resolution_notes": "Intended re-upload"}).json()
    assert done["status"] == "resolved" and done["resolved_at"]
    assert env.client.get(f"/api/cases/{c1['id']}/flags?status=open", headers=h).json() == []
    tl = env.client.get(f"/api/cases/{c2['id']}/timeline", headers=h).json()
    assert len(tl["flags"]) == 1
    hb = env.login("b@test.lk")
    assert env.client.post(f"/api/flags/{f1[0]['id']}/resolve", headers=hb,
                           json={"status": "dismissed", "resolution_notes": "not my case"}).status_code == 404


def test_source_reference_rules(env):
    h = env.login()
    c1, c2 = make_case(env, h), make_case(env, h, parcel_ref="KDY/999/1")
    body = {"source_system": "Registrar General", "reference_type": "deed_no", "reference_value": "D-1234"}
    assert env.client.post(f"/api/cases/{c1['id']}/source-references", headers=h, json=body).json()["new_flags"] == []
    r = env.client.post(f"/api/cases/{c2['id']}/source-references", headers=h, json=body).json()
    assert r["new_flags"][0]["flag_type"] == "DUPLICATE_REFERENCE"
    r = env.client.post(f"/api/cases/{c1['id']}/source-references", headers=h,
                        json={"source_system": "Survey Dept", "reference_type": "parcel_ref", "reference_value": "OTHER/1"}).json()
    assert r["new_flags"][0]["flag_type"] == "PARCEL_REFERENCE_MISMATCH"
    assert len(env.client.get(f"/api/cases/{c1['id']}/source-references", headers=h).json()) == 2
    # other organisation is unaffected and cannot see them
    hb = env.login("b@test.lk")
    cb = make_case(env, hb)
    assert env.client.post(f"/api/cases/{cb['id']}/source-references", headers=hb, json=body).json()["new_flags"] == []


def test_verify_onchain(env):
    h = env.login()
    case = make_case(env, h)
    ev_id = upload(env, h, case["id"]).json()["event"]["id"]
    assert env.client.post(f"/api/events/{ev_id}/verify-onchain", headers=h).status_code == 409
    tx = env.client.post(f"/api/events/{ev_id}/anchor", headers=h).json()
    assert tx["explorer_url"].endswith(tx["tx_id"]) and "preprod" in tx["explorer_url"]
    ok = env.client.post(f"/api/events/{ev_id}/verify-onchain", headers=h).json()
    assert ok["result"] == "VERIFIED" and ok["onchain_commitment_match"] and ok["local_commitment_valid"]
    env.chain.tamper = True
    bad = env.client.post(f"/api/events/{ev_id}/verify-onchain", headers=h).json()
    assert bad["result"] == "MISMATCH" and bad["onchain_commitment_match"] is False
