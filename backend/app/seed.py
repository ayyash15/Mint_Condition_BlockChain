from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .models import Organisation, User
from .security import hash_password


def seed(db: Session):
    """Idempotent: one organisation (= one notary office) and one test user."""
    if db.scalar(select(User).where(User.email == settings.seed_email.lower())):
        return
    org = db.scalar(select(Organisation).where(Organisation.name == settings.seed_org_name)) or Organisation(name=settings.seed_org_name)
    db.add(org)
    db.flush()
    db.add(User(org_id=org.id, full_name=settings.seed_full_name, email=settings.seed_email.lower(),
                password_hash=hash_password(settings.seed_password), role="notary"))
    db.commit()
