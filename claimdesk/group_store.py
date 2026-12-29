"""Local, single-insurer group store. No preconfigured identities or entitlements."""

import hashlib
import hmac
import secrets
import sqlite3
import time
from contextlib import contextmanager
from threading import BoundedSemaphore

from fastapi import HTTPException, Request, Response

from .records import records_directory

COOKIE = "claimdesk_group"
PATH = "/api/records/group"
SESSION_SECONDS = 8 * 3600
INVITE_SECONDS = 48 * 3600
_hash_slots = BoundedSemaphore(2)
_SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
 edition TEXT NOT NULL, insurer TEXT NOT NULL, product TEXT NOT NULL,
 version TEXT NOT NULL, reference TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL,
 limit_paise INTEGER, terms TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, company INTEGER REFERENCES companies, email TEXT NOT NULL UNIQUE,
 name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('insurer','hr','employee')),
 salt BLOB, password BLOB, invite BLOB UNIQUE, expires INTEGER, disabled INTEGER NOT NULL DEFAULT 0,
 CHECK((company IS NULL)=(role='insurer')), UNIQUE(id,company)
);
CREATE UNIQUE INDEX IF NOT EXISTS first_owner ON users(role) WHERE role='insurer';
CREATE TABLE IF NOT EXISTS members (
 id INTEGER PRIMARY KEY, company INTEGER NOT NULL, user INTEGER NOT NULL,
 name TEXT NOT NULL, member TEXT NOT NULL COLLATE NOCASE, relation TEXT NOT NULL,
 FOREIGN KEY(user,company) REFERENCES users(id,company), UNIQUE(company,member), UNIQUE(id,user)
);
CREATE TABLE IF NOT EXISTS sessions (
 hash BLOB PRIMARY KEY, user INTEGER NOT NULL REFERENCES users, expires INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reviewer_confirmations (
 review INTEGER PRIMARY KEY REFERENCES reviews(id), officer INTEGER NOT NULL, checked INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
 id INTEGER PRIMARY KEY, user INTEGER NOT NULL REFERENCES users,
 beneficiary INTEGER NOT NULL, treatment TEXT NOT NULL, date TEXT NOT NULL,
 question TEXT NOT NULL, amount INTEGER, citations TEXT NOT NULL, created INTEGER NOT NULL,
 reply TEXT, answered INTEGER, FOREIGN KEY(beneficiary,user) REFERENCES members(id,user)
);
CREATE TABLE IF NOT EXISTS signins (id BLOB PRIMARY KEY, attempts INTEGER NOT NULL, until INTEGER NOT NULL);
"""


def now():
    return int(time.time())


def digest(value):
    return hashlib.sha256(value.encode()).digest()


@contextmanager
def store(write=False):
    folder = records_directory()
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "groups.sqlite", timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(_SCHEMA)
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            409, "Company, account or member ID already registered. No changes made."
        ) from exc
    except sqlite3.OperationalError as exc:
        raise HTTPException(
            503, "The group workspace is unavailable. Retry shortly."
        ) from exc
    finally:
        db.close()


def current(db, request: Request, role=None, optional=False):
    key = digest(request.cookies.get(COOKIE, ""))
    user = db.execute(
        """SELECT u.id,u.email,u.name,u.company,u.role FROM sessions s JOIN users u ON u.id=s.user
        WHERE s.hash=? AND s.expires>? AND NOT u.disabled""",
        (key, now()),
    ).fetchone()
    if not user:
        if optional:
            return None
        raise HTTPException(401, "Sign in again to continue.")
    # Cookie identity may have changed in a different tab since form rendering.
    expected = request.headers.get("X-Group-Account")
    if expected is not None and expected != str(user["id"]):
        raise HTTPException(401, "The active account changed. Refresh the workspace.")
    if role and user["role"] != role:
        raise HTTPException(403, "This account does not have access to that action.")
    return dict(user)


def start_session(db, user_id, request: Request, response: Response):
    token = secrets.token_urlsafe(32)
    db.execute(
        "DELETE FROM sessions WHERE expires<=? OR hash=?",
        (now(), digest(request.cookies.get(COOKIE, ""))),
    )
    db.execute(
        "INSERT INTO sessions VALUES(?,?,?)",
        (digest(token), user_id, now() + SESSION_SECONDS),
    )
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path=PATH,
        max_age=SESSION_SECONDS,
    )


def password_hash(password, salt):
    if not _hash_slots.acquire(timeout=1):
        raise HTTPException(503, "Sign-in busy. Retry shortly.")
    try:
        return hashlib.scrypt(
            password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2
        )
    finally:
        _hash_slots.release()


def authenticate(email, password, request, response, *, setup=False, token=None):
    # Count attempts independently of the transaction that changes credentials.
    key = digest(email)
    with store(True) as db:
        db.execute("DELETE FROM signins WHERE until<=?", (now(),))
        if setup and db.execute("SELECT 1 FROM users").fetchone():
            raise HTTPException(409, "Setup is complete. Sign in instead.")
        row = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if db.execute(
            "SELECT 1 FROM signins WHERE id=? AND attempts>=8", (key,)
        ).fetchone():
            raise HTTPException(429, "Too many attempts. Try again in five minutes.")
        db.execute(
            "INSERT INTO signins VALUES(?,1,?) ON CONFLICT(id) DO UPDATE SET attempts=attempts+1",
            (key, now() + 300),
        )
    salt = (
        secrets.token_bytes(16)
        if setup or token or not row or not row["salt"]
        else row["salt"]
    )
    hashed = password_hash(password, salt)
    invalid = HTTPException(
        403, "Check the email, password or invitation. The account may be inactive."
    )
    with store(True) as db:
        if setup:
            uid = db.execute(
                "INSERT INTO users(email,name,role,salt,password) VALUES(?,?,'insurer',?,?)",
                (email, "Insurance operations", salt, hashed),
            ).lastrowid
        elif token:
            account = db.execute(
                """UPDATE users SET salt=?,password=?,invite=NULL,expires=NULL
            WHERE invite=? AND email=? AND expires>? AND NOT disabled AND password IS NULL RETURNING id""",
                (salt, hashed, digest(token), email, now()),
            ).fetchone()
            if not account:
                raise invalid
            uid = account["id"]
        else:
            if (
                not row
                or not row["password"]
                or not hmac.compare_digest(row["password"], hashed)
                or row["disabled"]
            ):
                raise invalid
            uid = row["id"]
            if not db.execute(
                "SELECT 1 FROM users WHERE id=? AND NOT disabled AND password=?",
                (uid, hashed),
            ).fetchone():
                raise invalid
        db.execute("DELETE FROM signins WHERE id=?", (key,))
        start_session(db, uid, request, response)
    return {"ok": True}


def issue(db, uid, email):
    token = secrets.token_urlsafe(24)
    db.execute(
        "UPDATE users SET invite=?,expires=? WHERE id=?",
        (digest(token), now() + INVITE_SECONDS, uid),
    )
    return {"email": email, "token": token}
