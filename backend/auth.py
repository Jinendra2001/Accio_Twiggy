"""Profiles are resolved from signed identity on every request."""

import os
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from backend.catalog import Allergen, Diet
from backend.db import engine, users

router = APIRouter(prefix="/api")
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("Set a random JWT_SECRET of at least 32 characters")
passwords = PasswordHasher()
bearer = HTTPBearer()
cities = ("Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune")


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Profile(Input):
    city: str
    diet: Diet
    allergens: list[Allergen] = Field(default_factory=list, max_length=7)
    address: str = Field(default="", max_length=240)
    budget: int | None = Field(None, gt=0, le=10_000_000, strict=True)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @field_validator("city")
    @classmethod
    def known_city(cls, v):
        if v.title() == "Bangalore":
            return "Bengaluru"
        if v.title() not in cities:
            raise ValueError("Choose a supported city")
        return v.title()

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Supply latitude and longitude together")
        return self


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=r"^[A-Za-z0-9@._+-]{3,100}$")
    password: str = Field(min_length=8, max_length=256)


class Signup(Credentials):
    profile: Profile


class Token(BaseModel):
    token: str


def token_for(uid: str) -> Token:
    now = datetime.now(UTC)
    return Token(
        token=jwt.encode(
            {"sub": uid, "iat": now, "exp": now + timedelta(hours=24), "iss": "twiggy"},
            secret,
            algorithm="HS256",
        )
    )


def decode(token: str) -> str:
    try:
        return jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            issuer="twiggy",
            options={"require": ["sub", "exp", "iat"]},
        )["sub"]
    except jwt.InvalidTokenError as e:
        raise HTTPException(401, "Invalid or expired token") from e


def actor(credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]) -> str:
    return decode(credentials.credentials)


def create(profile: Profile, credentials: Credentials | None = None) -> Token:
    uid = str(uuid4())
    values = {"id": uid, "profile": profile.model_dump()}
    if credentials:
        values.update(
            username=credentials.username.lower(),
            password_hash=passwords.hash(credentials.password),
        )
    try:
        with engine.begin() as c:
            c.execute(users.insert().values(**values))
    except IntegrityError as e:
        raise HTTPException(409, "Username already registered") from e
    return token_for(uid)


@router.post("/eval/token")
def eval_token(profile: Profile) -> Token:
    return create(profile)


@router.post("/signup", status_code=201)
def signup(info: Signup) -> Token:
    return create(info.profile, info)


@router.post("/login")
def login(info: Credentials) -> Token:
    with engine.connect() as c:
        user = c.execute(select(users).where(users.c.username == info.username.lower())).first()
    try:
        if user and passwords.verify(user.password_hash, info.password):
            return token_for(user.id)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Incorrect username or password")


@router.get("/profile")
def profile(uid: str = Depends(actor)) -> Profile:
    with engine.connect() as c:
        data = c.scalar(select(users.c.profile).where(users.c.id == uid))
    if not data:
        raise HTTPException(401, "Unknown user")
    return Profile(**data)


@router.put("/profile")
def save_profile(value: Profile, uid: str = Depends(actor)) -> Profile:
    with engine.begin() as c:
        row = c.execute(
            update(users)
            .where(users.c.id == uid)
            .values(profile=value.model_dump(), version=users.c.version + 1)
        )
        if not row.rowcount:
            raise HTTPException(401, "Unknown user")
    return value
