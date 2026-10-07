import hashlib
import hmac
import re
import secrets
from typing import Literal, TypedDict

from .database import Database


class User(TypedDict):
    username: str
    role: Literal["viewer", "analyst"]

COOKIE = "fraud_session"
SESSION_SECONDS = 8 * 60 * 60


def password_hash(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f"scrypt${salt}${digest}"


def verify_password(password: str, encoded: str) -> bool:
    if not isinstance(encoded, str) or not re.fullmatch(r"scrypt\$[0-9a-fA-F]{32}\$[0-9a-fA-F]{128}", encoded):
        return False
    try:
        _, salt, expected = encoded.split("$")
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
    except (ValueError, UnicodeError):
        # A damaged stored hash must fail closed without turning login into a 500.
        return False
    return hmac.compare_digest(digest, bytes.fromhex(expected))


DUMMY_HASH = password_hash("not-a-real-account")


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthStore:
    def __init__(self, database: Database):
        self.db = database

    def create_user(self, username: str, password: str, role: Literal["viewer", "analyst"]) -> None:
        with self.db.connect() as conn:
            conn.execute("INSERT INTO app_users (username, password_hash, role) VALUES (%s, %s, %s)",
                         (username, password_hash(password), role))

    def allowed_attempt(self, username: str, address: str) -> bool:
        # Both buckets are shared by all API processes; unknown usernames are bounded too.
        with self.db.connect() as conn:
            conn.execute("DELETE FROM login_attempts WHERE window_start < now() - interval '15 minutes'")
            for label, limit in [(f"ip:{address}", 50), (f"user:{username}", 10)]:
                row = conn.execute("""INSERT INTO login_attempts (bucket, attempts, window_start)
                    VALUES (%s, 1, now()) ON CONFLICT (bucket) DO UPDATE
                    SET attempts = login_attempts.attempts + 1 RETURNING attempts""", (token_hash(label),)).fetchone()
                if row["attempts"] > limit:
                    return False
        return True

    def login(self, username: str, password: str) -> tuple[str, User] | None:
        with self.db.connect() as conn:
            user = conn.execute("SELECT * FROM app_users WHERE username = %s", (username,)).fetchone()
            valid = verify_password(password, user["password_hash"] if user else DUMMY_HASH)
            if not valid or not user or not user["active"]:
                return None
            token = secrets.token_urlsafe(32)
            conn.execute("DELETE FROM auth_sessions WHERE expires_at <= now()")
            conn.execute("INSERT INTO auth_sessions (token_hash, username, expires_at) VALUES (%s, %s, now() + interval '8 hours')",
                         (token_hash(token), username))
            return token, {"username": username, "role": user["role"]}

    def user(self, token: str | None) -> User | None:
        if not token or len(token) > 128:
            return None
        with self.db.connect() as conn:
            return conn.execute("""SELECT u.username, u.role FROM auth_sessions s
                JOIN app_users u USING (username) WHERE s.token_hash = %s
                AND s.expires_at > now() AND u.active""", (token_hash(token),)).fetchone()

    def logout(self, token: str | None) -> None:
        if token:
            with self.db.connect() as conn:
                conn.execute("DELETE FROM auth_sessions WHERE token_hash = %s", (token_hash(token),))
