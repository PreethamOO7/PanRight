import hashlib
import hmac
import os
import re
import secrets
import smtplib
import sqlite3
import time
from contextlib import closing
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

load_dotenv()
router = APIRouter(prefix="/api/v1", tags=["Authentication"])
USERS_DIR = Path("files") / "users"
OTP_LIFETIME = 600
SESSION_LIFETIME = 30 * 24 * 60 * 60
MAX_ATTEMPTS = 5


class EmailRequest(BaseModel):
    mail: str

    @field_validator("mail")
    @classmethod
    def normalize_mail(cls, value: str) -> str:
        value = value.strip().lower()
        if len(value) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class LoginRequest(EmailRequest):
    otp: str

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9]{6}", value):
            raise ValueError("OTP must contain exactly six digits")
        return value


def auth_secret() -> bytes:
    secret = os.getenv("AUTH_SECRET", "")
    if len(secret) < 32:
        raise HTTPException(status_code=503, detail="Authentication is not configured")
    return secret.encode("utf-8")


def connect_user(mail: str) -> sqlite3.Connection:
    user_dir = USERS_DIR / hashlib.sha256(mail.encode("utf-8")).hexdigest()
    user_dir.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(user_dir / "auth.sqlite3", timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS otp (digest TEXT NOT NULL, expires REAL NOT NULL, attempts INTEGER NOT NULL, sent REAL NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, created REAL NOT NULL, expires REAL NOT NULL)")
    db.commit()
    return db


def otp_digest(secret: bytes, mail: str, otp: str) -> str:
    return hmac.new(secret, f"{mail}:{otp}".encode(), hashlib.sha256).hexdigest()


def send_email(mail: str, otp: str) -> None:
    host = os.getenv("SMTP_HOST")
    sender = os.getenv("SMTP_FROM")
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    if not host or not sender or not username or not password:
        raise HTTPException(status_code=503, detail="Email service is not configured")
    message = EmailMessage()
    message["Subject"] = "Your login verification code"
    message["From"] = sender
    message["To"] = mail
    message.set_content(f"Your verification code is {otp}. It expires in 10 minutes.")
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as smtp:
            smtp.starttls()
            smtp.login(username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not send verification email") from exc


@router.post("/send-mail")
def send_mail(request: EmailRequest):
    secret = auth_secret()
    otp = f"{secrets.randbelow(1_000_000):06d}"
    with closing(connect_user(request.mail)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT sent FROM otp").fetchone()
        if previous and time.time() - previous[0] < 60:
            raise HTTPException(status_code=429, detail="Please wait before requesting another code")
        send_email(request.mail, otp)
        now = time.time()
        db.execute("DELETE FROM otp")
        db.execute("INSERT INTO otp VALUES (?, ?, 0, ?)", (otp_digest(secret, request.mail, otp), now + OTP_LIFETIME, now))
    return {"message": "Verification code sent", "expires_in": OTP_LIFETIME}


@router.post("/login")
def login(request: LoginRequest):
    secret = auth_secret()
    with closing(connect_user(request.mail)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        record = db.execute("SELECT digest, expires, attempts FROM otp").fetchone()
        now = time.time()
        if not record or record[1] <= now or record[2] >= MAX_ATTEMPTS:
            raise HTTPException(status_code=401, detail="Invalid or expired verification code")
        if not hmac.compare_digest(record[0], otp_digest(secret, request.mail, request.otp)):
            db.execute("UPDATE otp SET attempts = attempts + 1")
            db.commit()
            raise HTTPException(status_code=401, detail="Invalid or expired verification code")
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM otp")
        db.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)", (hashlib.sha256(token.encode()).hexdigest(), now, now + SESSION_LIFETIME))
    return {"access_token": token, "token_type": "bearer", "expires_in": SESSION_LIFETIME}
