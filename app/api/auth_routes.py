"""
Authentication routes for the Sentira dashboard, backed by local MongoDB.

Users are stored in the ``sentira`` database (collection ``users``) with
bcrypt-hashed passwords. Sign-in issues an opaque bearer token stored in the
``sessions`` collection, which the frontend sends back as
``Authorization: Bearer <token>`` on protected calls.

Endpoints (all under /api/auth):
    POST /signup           create an account            -> {token, user}
    POST /login            sign in                       -> {token, user}
    GET  /me               current user (Bearer)         -> {user}
    PATCH /profile         update name/email/role        -> {user}
    POST /change-password  change password (Bearer)      -> {ok}
    POST /logout           invalidate the session token  -> {ok}

MongoDB connection is lazy so importing this module never blocks the API from
booting even if MongoDB is momentarily unavailable.
"""

import os
import secrets
import sys
from datetime import datetime, timezone

import bcrypt
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

# Importing src/config also loads the project-root .env into os.environ, so the
# credentials below can live in .env instead of being hard-coded here.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(_PROJECT_ROOT, "src"))
import config  # noqa: E402,F401

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("SENTIRA_DB", "sentira")

# Default analyst account, seeded on startup so the app is usable out of the box.
# All three come from .env (see .env.example); no password is committed to source.
# If SENTIRA_DEFAULT_PASSWORD is unset, seeding is skipped and accounts are
# created through /api/auth/signup instead.
DEFAULT_NAME = os.environ.get("SENTIRA_DEFAULT_NAME", "")
DEFAULT_EMAIL = os.environ.get("SENTIRA_DEFAULT_EMAIL", "").strip().lower()
DEFAULT_ROLE = "Analyst"
DEFAULT_PASSWORD = os.environ.get("SENTIRA_DEFAULT_PASSWORD", "")

router = APIRouter(prefix="/api/auth", tags=["auth"])

_client = None


def _db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=4000)
    return _client[DB_NAME]


# --- helpers -----------------------------------------------------------------
def _hash(password):
    # bcrypt only uses the first 72 bytes; slice so long inputs don't error.
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def _verify(password, hashed):
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("utf-8"))
    except Exception:
        return False


def _public(user):
    """The user fields safe to send to the client (never the password hash)."""
    return {
        "name": user["name"],
        "email": user["email"],
        "role": user.get("role", DEFAULT_ROLE),
    }


def _issue_token(db, email):
    token = secrets.token_urlsafe(32)
    db.sessions.insert_one({
        "token": token,
        "email": email,
        "created_at": datetime.now(timezone.utc),
    })
    return token


def _valid_email(email):
    return "@" in email and "." in email.split("@")[-1] and len(email) >= 6


def current_user(authorization: str = Header(default="")):
    """FastAPI dependency: resolve the Bearer token to a user document."""
    token = authorization[7:].strip() if authorization.startswith("Bearer ") else ""
    if not token:
        raise HTTPException(status_code=401, detail="Not signed in.")
    db = _db()
    session = db.sessions.find_one({"token": token})
    if not session:
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    user = db.users.find_one({"email": session["email"]})
    if not user:
        raise HTTPException(status_code=401, detail="Account not found.")
    return user


# --- request models ----------------------------------------------------------
class SignupIn(BaseModel):
    name: str
    email: str
    password: str
    role: str = DEFAULT_ROLE


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileIn(BaseModel):
    name: str
    email: str
    role: str = DEFAULT_ROLE


class PasswordIn(BaseModel):
    current: str
    new: str


# --- endpoints ---------------------------------------------------------------
@router.post("/signup")
def signup(body: SignupIn):
    name = body.name.strip()
    email = body.email.strip().lower()
    role = (body.role or DEFAULT_ROLE).strip() or DEFAULT_ROLE

    if not name or not email or not body.password:
        raise HTTPException(status_code=400, detail="Name, email and password are all required.")
    if not _valid_email(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    doc = {
        "name": name,
        "email": email,
        "role": role,
        "password_hash": _hash(body.password),
        "created_at": datetime.now(timezone.utc),
    }
    db = _db()
    try:
        db.users.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    token = _issue_token(db, email)
    return {"token": token, "user": _public(doc)}


@router.post("/login")
def login(body: LoginIn):
    email = body.email.strip().lower()
    db = _db()
    user = db.users.find_one({"email": email})
    if not user or not _verify(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    token = _issue_token(db, email)
    return {"token": token, "user": _public(user)}


@router.get("/me")
def me(user=Depends(current_user)):
    return {"user": _public(user)}


@router.patch("/profile")
def update_profile(body: ProfileIn, user=Depends(current_user)):
    name = body.name.strip()
    new_email = body.email.strip().lower()
    role = (body.role or DEFAULT_ROLE).strip() or DEFAULT_ROLE

    if not name or not new_email:
        raise HTTPException(status_code=400, detail="Name and email are required.")
    if not _valid_email(new_email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    db = _db()
    if new_email != user["email"] and db.users.find_one({"email": new_email}):
        raise HTTPException(status_code=409, detail="That email is already in use.")

    updates = {"name": name, "email": new_email, "role": role}
    db.users.update_one({"_id": user["_id"]}, {"$set": updates})
    # Keep active sessions pointing at the new email if it changed.
    if new_email != user["email"]:
        db.sessions.update_many({"email": user["email"]}, {"$set": {"email": new_email}})

    return {"user": _public({**user, **updates})}


@router.post("/change-password")
def change_password(body: PasswordIn, user=Depends(current_user)):
    if not _verify(body.current, user["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if len(body.new) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")
    db = _db()
    db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": _hash(body.new)}})
    return {"ok": True}


@router.post("/logout")
def logout(authorization: str = Header(default="")):
    token = authorization[7:].strip() if authorization.startswith("Bearer ") else ""
    if token:
        _db().sessions.delete_one({"token": token})
    return {"ok": True}


def init_auth():
    """Create indexes and seed the default account. Called on API startup."""
    db = _db()
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.sessions.create_index([("token", ASCENDING)], unique=True)
    if not (DEFAULT_EMAIL and DEFAULT_PASSWORD):
        print("[auth] no SENTIRA_DEFAULT_EMAIL/PASSWORD in .env - skipping seed account")
        return
    if not db.users.find_one({"email": DEFAULT_EMAIL}):
        db.users.insert_one({
            "name": DEFAULT_NAME or DEFAULT_ROLE,
            "email": DEFAULT_EMAIL,
            "role": DEFAULT_ROLE,
            "password_hash": _hash(DEFAULT_PASSWORD),
            "created_at": datetime.now(timezone.utc),
        })
        print(f"[auth] seeded default account {DEFAULT_EMAIL}")
