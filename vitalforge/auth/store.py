"""
Persistent storage layer for users, sessions, and isolated user-scoped data.
Uses SQLite for zero-configuration, acid-compliant local persistence.
Enforces strict user-level data isolation.
"""

from __future__ import annotations
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, Optional, Tuple, Union

from vitalforge.auth.models import User


class UserStore:
    """Manages user persistence, active sessions, and user-scoped data."""

    def __init__(self, db_path: Optional[Union[str, Path]] = None) -> None:
        if db_path is None:
            base_dir = Path(__file__).resolve().parent.parent.parent
            self.db_path = base_dir / "data" / "users.db"
        else:
            self.db_path = Path(db_path)

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        """Create database tables with constraints and indexes."""
        with self._connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS user_data (
                    user_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, key),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
                CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
                """
            )

    def create_user(self, email: str, password_hash: str, name: str) -> User:
        """Create a new user account."""
        user_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        normalized_email = email.lower().strip()

        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, password_hash, name, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, normalized_email, password_hash, name.strip(), created_at),
            )

        return User(id=user_id, email=normalized_email, name=name.strip(), created_at=created_at)

    def get_user_by_email(self, email: str) -> Optional[Tuple[User, str]]:
        """Fetch user profile and stored password hash by email."""
        normalized_email = email.lower().strip()
        with self._connection() as conn:
            row = conn.execute(
                "SELECT id, email, password_hash, name, created_at FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()

        if not row:
            return None

        user = User(
            id=row["id"],
            email=row["email"],
            name=row["name"],
            created_at=row["created_at"],
        )
        return user, row["password_hash"]

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Fetch user profile by user_id."""
        with self._connection() as conn:
            row = conn.execute(
                "SELECT id, email, name, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()

        if not row:
            return None

        return User(
            id=row["id"],
            email=row["email"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def create_session(self, user_id: str, token: str, expires_at: str) -> None:
        """Register an active authenticated session."""
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO sessions (token, user_id, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token, user_id, created_at, expires_at),
            )

    def get_user_by_session(self, token: str) -> Optional[User]:
        """Fetch the user profile associated with a valid, non-expired session."""
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connection() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.email, u.name, u.created_at
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.token = ? AND s.expires_at > ?
                """,
                (token, now_iso),
            ).fetchone()

        if not row:
            return None

        return User(
            id=row["id"],
            email=row["email"],
            name=row["name"],
            created_at=row["created_at"],
        )

    def delete_session(self, token: str) -> bool:
        """Invalidate a specific session token."""
        with self._connection() as conn:
            cursor = conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return cursor.rowcount > 0

    def delete_user_sessions(self, user_id: str) -> None:
        """Invalidate all sessions for a user."""
        with self._connection() as conn:
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))

    def set_user_data(self, user_id: str, key: str, value: Any) -> None:
        """
        Save user-isolated data (e.g. saved products, preferences).
        Strictly segregated by user_id.
        """
        now_iso = datetime.now(timezone.utc).isoformat()
        value_json = json.dumps(value)
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO user_data (user_id, key, value_json, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, key, value_json, now_iso),
            )

    def get_user_data(self, user_id: str, key: str) -> Optional[Any]:
        """
        Retrieve user-isolated data.
        Returns None if key does not exist for this user.
        """
        with self._connection() as conn:
            row = conn.execute(
                "SELECT value_json FROM user_data WHERE user_id = ? AND key = ?",
                (user_id, key),
            ).fetchone()

        if not row:
            return None

        try:
            return json.loads(row["value_json"])
        except Exception:
            return None

    def delete_user_data(self, user_id: str, key: str) -> None:
        """Delete user-isolated data entry."""
        with self._connection() as conn:
            conn.execute(
                "DELETE FROM user_data WHERE user_id = ? AND key = ?",
                (user_id, key),
            )
