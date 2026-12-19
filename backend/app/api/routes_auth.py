from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from app.api.deps import get_auth_service, get_current_user
from app.domain.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SignupBody(BaseModel):
    full_name: str
    email: str
    phone: str


class EmailBody(BaseModel):
    email: str


class VerifyBody(BaseModel):
    email: str
    code: str


class ProfileBody(BaseModel):
    full_name: str
    phone: str
    avatar: dict


def _profile(user: User) -> dict:
    return {"user_id": user.user_id, "full_name": user.full_name, "email": user.email,
            "phone": user.phone, "avatar": user.avatar, "created_at": user.created_at}


@router.post("/signup")
def signup(body: SignupBody, service=Depends(get_auth_service)):
    return service.signup(body.full_name, body.email, body.phone)


@router.post("/login")
def login(body: EmailBody, service=Depends(get_auth_service)):
    return service.request_login(body.email)


@router.post("/verify")
def verify(body: VerifyBody, service=Depends(get_auth_service)):
    return {"token": service.verify(body.email, body.code)}


@router.post("/logout")
def logout(authorization: str = Header("", alias="Authorization"), service=Depends(get_auth_service)):
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() == "bearer" and token:
        service.logout(token)
    return {"status": "ok"}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return _profile(user)


@router.put("/me")
def update_me(body: ProfileBody, user=Depends(get_current_user), service=Depends(get_auth_service)):
    return _profile(service.update_profile(user.user_id, body.full_name, body.phone, body.avatar))
