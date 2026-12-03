import hashlib
import os
from types import SimpleNamespace

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SEED_ON_STARTUP"] = "false"
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Organisation, User  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services.chain import ChainError, get_chain  # noqa: E402
from app.storage import MemoryStorage, get_storage  # noqa: E402

PDF_A = b"%PDF-1.4\n% TerraLedger test deed A\n%%EOF\n"
PDF_B = b"%PDF-1.4\n% TerraLedger test deed B (tampered)\n%%EOF\n"


class FakeChain:
    def __init__(self):
        self.calls = []
        self.status = "PENDING"
        self.down = False
        self.meta = {}
        self.tamper = False

    def anchor(self, idempotency_key, commitment, ref):
        if self.down:
            raise ChainError("unreachable")
        self.calls.append({"idempotency_key": idempotency_key, "commitment": commitment, "ref": ref})
        tx_id = "tx_" + hashlib.sha256(commitment.encode()).hexdigest()[:16]
        self.meta[tx_id] = {"label": "7410", "c": commitment, "ref": ref}
        return {"tx_id": tx_id, "status": "PENDING"}

    def tx_metadata(self, tx_id):
        if self.down:
            raise ChainError("unreachable")
        m = dict(self.meta[tx_id])
        if self.tamper:
            m["c"] = "0" * 64
        return m

    def tx_status(self, tx_id):
        if self.down:
            raise ChainError("unreachable")
        return {"status": self.status, "confirmations": 5 if self.status == "CONFIRMED" else 0}


@pytest.fixture
def env():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as db:
        for name, email in (("Office A", "a@test.lk"), ("Office B", "b@test.lk")):
            org = Organisation(name=name)
            db.add(org)
            db.flush()
            db.add(User(org_id=org.id, full_name=name + " user", email=email, password_hash=hash_password("pw-12345")))
        db.commit()

    def override_db():
        with Session() as db:
            yield db

    storage, chain = MemoryStorage(), FakeChain()
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_chain] = lambda: chain
    client = TestClient(app)

    def login(email="a@test.lk"):
        r = client.post("/api/auth/login", json={"email": email, "password": "pw-12345"})
        assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["access_token"]}

    yield SimpleNamespace(client=client, Session=Session, storage=storage, chain=chain, login=login)
    app.dependency_overrides.clear()


def make_case(env, headers, **kw):
    body = {"parcel_ref": "KDY/123/45", "title": "Sale of Lot 7", **kw}
    r = env.client.post("/api/cases", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def upload(env, headers, case_id, data=PDF_A, name="deed.pdf", **form):
    return env.client.post(f"/api/cases/{case_id}/documents", headers=headers,
                           files={"file": (name, data, "application/pdf")}, data=form)
