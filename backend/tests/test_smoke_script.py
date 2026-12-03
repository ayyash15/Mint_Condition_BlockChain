import importlib.util
from pathlib import Path

from tests.conftest import env  # noqa: F401


def test_smoke_script_passes_against_app(env):  # noqa: F811
    from app.models import User
    from sqlalchemy import select
    with env.Session() as db:  # script logs in as the seeded demo user
        a = db.scalar(select(User).where(User.email == "a@test.lk"))
    spec = importlib.util.spec_from_file_location("e2e", Path(__file__).resolve().parents[1] / "scripts" / "e2e_smoke.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.EMAIL, mod.PASSWORD = a.email, "pw-12345"
    lines = []
    assert mod.run(env.client, wait=False, out=lines.append), "\n".join(lines)
    assert any("anchor on Cardano" in l and "PASS" in l for l in lines)
