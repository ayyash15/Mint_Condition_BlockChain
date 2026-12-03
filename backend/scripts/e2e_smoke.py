"""End-to-end self-test of a RUNNING backend (the demo flow). Usage:
    docker compose exec backend python scripts/e2e_smoke.py [--wait]
--wait: after anchoring, poll up to 5 minutes for CONFIRMED and run the on-chain check.
Exit code 0 = every step passed (anchoring is reported as SKIP if the blockchain service is not reachable)."""
import os
import sys
import time
import uuid

import httpx

BASE = os.environ.get("API_URL", "http://localhost:8000")
EMAIL = os.environ.get("SEED_EMAIL", "notary@terraledger.test")
PASSWORD = os.environ.get("SEED_PASSWORD", "ChangeMe123!")


def pdf(text: str) -> bytes:
    return f"%PDF-1.4\n% {text}\n%%EOF\n".encode()


def run(client, wait=False, out=print):
    results = []

    def step(name, ok, detail=""):
        results.append((name, ok))
        out(f"[{'PASS' if ok is True else 'SKIP' if ok is None else 'FAIL'}] {name} {detail}")
        return ok

    r = client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    if not step("login", r.status_code == 200, r.text[:80] if r.status_code != 200 else ""):
        return False
    h = {"Authorization": "Bearer " + r.json()["access_token"]}
    tag = uuid.uuid4().hex[:8]

    case = client.post("/api/cases", headers=h, json={"parcel_ref": f"SMOKE/{tag}", "title": "Smoke test case"}).json()
    step("create case", "id" in case)
    original, tampered = pdf(f"smoke original {tag}"), pdf(f"smoke TAMPERED {tag}")
    up = client.post(f"/api/cases/{case['id']}/documents", headers=h, files={"file": ("deed.pdf", original, "application/pdf")})
    step("upload + hash", up.status_code == 201)
    doc, ev = up.json()["document"], up.json()["event"]

    f = lambda b: {"file": ("x.pdf", b, "application/pdf")}  # noqa: E731
    step("original -> MATCH", client.post("/api/verification/check", headers=h, files=f(original)).json()["result"] == "MATCH")
    step("tampered -> MISMATCH", client.post("/api/verification/check", headers=h, files=f(tampered), data={"document_id": doc["id"]}).json()["result"] == "MISMATCH")
    step("unknown -> NOT_FOUND", client.post("/api/verification/check", headers=h, files=f(pdf("never uploaded " + tag))).json()["result"] == "NOT_FOUND")

    c2 = client.post("/api/cases", headers=h, json={"parcel_ref": f"SMOKE2/{tag}", "title": "Second case"}).json()
    dup = client.post(f"/api/cases/{c2['id']}/documents", headers=h, files={"file": ("copy.pdf", original, "application/pdf")}).json()
    step("duplicate file flagged", bool(dup["new_flags"]) and dup["new_flags"][0]["flag_type"] == "DUPLICATE_FILE")

    rep = client.post(f"/api/cases/{case['id']}/reports", headers=h, json={"expiry_days": 1}).json()
    pub = client.get(f"/api/public/verify/{rep['token']}")
    step("report + QR + public view", pub.status_code == 200 and rep["qr_png_data_url"].startswith("data:image/png"))

    a = client.post(f"/api/events/{ev['id']}/anchor", headers=h)
    if a.status_code == 502:
        step("anchor on Cardano", None, "(blockchain service not reachable: " + a.json()["detail"][:70] + ")")
    else:
        tx = a.json()
        step("anchor on Cardano", a.status_code == 202 and bool(tx.get("tx_id")), f"tx_id={tx.get('tx_id')} {tx.get('explorer_url')}")
        if wait:
            deadline = time.time() + 300
            while tx["status"] == "PENDING" and time.time() < deadline:
                time.sleep(5)
                tx = client.get(f"/api/blockchain/transactions/{tx['id']}", headers=h).json()
            step("tx confirmed", tx["status"] == "CONFIRMED", tx["status"])
            v = client.post(f"/api/events/{ev['id']}/verify-onchain", headers=h).json()
            step("independent on-chain check", v.get("result") == "VERIFIED", str(v))

    bad = [n for n, ok in results if ok is False]
    out("\nALL GOOD" if not bad else "\nFAILED: " + ", ".join(bad))
    return not bad


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=30) as c:
        sys.exit(0 if run(c, wait="--wait" in sys.argv) else 1)
