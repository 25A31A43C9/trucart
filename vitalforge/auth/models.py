"""
Data models for authentication, user identity, and session management.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass
class User:
    """Authenticated user profile."""
    id: str
    email: str
    name: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> User:
        return cls(
            id=str(data["id"]),
            email=str(data["email"]).lower().strip(),
            name=str(data["name"]).strip(),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
        )


@dataclass
class AuthResult:
    """Result of an authentication or registration attempt."""
    success: bool
    user: Optional[User] = None
    session_token: Optional[str] = None
    error_message: Optional[str] = None
