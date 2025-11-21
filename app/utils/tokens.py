# app/utils/tokens.py
import secrets
import hashlib
from datetime import datetime, timedelta

def new_token_urlsafe(n_bytes: int = 48) -> str:
    return secrets.token_urlsafe(n_bytes)

def hash_token(token: str) -> str:
    # SHA256 hex digest for storing server-side
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def token_expiry(hours: int = 24*24*7):  # default 1 week
    return datetime.utcnow() + timedelta(hours=hours)
