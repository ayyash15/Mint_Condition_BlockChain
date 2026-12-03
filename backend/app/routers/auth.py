from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user
from ..models import Organisation, User
from ..security import create_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


def _user_out(db: Session, u: User):
    org = db.get(Organisation, u.org_id)
    return {"id": u.id, "full_name": u.full_name, "email": u.email, "role": u.role,
            "organisation": {"id": org.id, "name": org.name}}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or u.status != "active" or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(u), "token_type": "bearer", "user": _user_out(db, u)}


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _user_out(db, user)
