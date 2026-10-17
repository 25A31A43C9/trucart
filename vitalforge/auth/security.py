"""
Cryptographic security and input validation utilities.
Enforces OWASP-compliant PBKDF2-HMAC-SHA256 password hashing with unique random salt,
constant-time verification to prevent timing attacks, and strict input validation.
"""

from __future__ import annotations
import hashlib
import hmac
import re
import secrets
from typing import Optional, Tuple

# OWASP recommended minimum iterations for PBKDF2-HMAC-SHA256
PBKDF2_ITERATIONS = 600_000
HASH_ALGORITHM = "sha256"


def hash_password(password: str) -> str:
    """
    Securely hash a password using PBKDF2-HMAC-SHA256 with a cryptographically random salt.
    Returns: 'pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>'
    """
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")

    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_{HASH_ALGORITHM}${PBKDF2_ITERATIONS}${salt.hex()}${key.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """
    Verify a password against a stored PBKDF2 hash using constant-time comparison.
    Prevents timing side-channel attacks.
    """
    if not password or not stored_hash:
        return False

    try:
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != f"pbkdf2_{HASH_ALGORITHM}":
            return False

        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_key = bytes.fromhex(parts[3])

        candidate_key = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            password.encode("utf-8"),
            salt,
            iterations,
        )

        return hmac.compare_digest(candidate_key, expected_key)
    except Exception:
        return False


def generate_session_token() -> str:
    """Generate a high-entropy cryptographically random session token (256-bit)."""
    return secrets.token_urlsafe(32)


def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """Validate email format and basic RFC constraints."""
    if not email or not isinstance(email, str):
        return False, "Email address is required."

    cleaned = email.strip()
    if len(cleaned) < 5 or len(cleaned) > 254:
        return False, "Email address length must be between 5 and 254 characters."

    # Standard RFC-compliant email regex pattern
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(pattern, cleaned):
        return False, "Please enter a valid email address (e.g., name@example.com)."

    return True, None


def validate_password(password: str) -> Tuple[bool, Optional[str]]:
    """
    Enforce strong password policy:
    - Minimum 8 characters
    - Must contain at least one letter and one number
    """
    if not password or not isinstance(password, str):
        return False, "Password is required."

    if len(password) < 8:
        return False, "Password must be at least 8 characters long."

    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."

    if not re.search(r"\d", password):
        return False, "Password must contain at least one numeric digit."

    return True, None


def validate_name(name: str) -> Tuple[bool, Optional[str]]:
    """Validate user full name."""
    if not name or not isinstance(name, str):
        return False, "Full name is required."

    cleaned = name.strip()
    if len(cleaned) < 2:
        return False, "Name must be at least 2 characters long."

    if len(cleaned) > 100:
        return False, "Name cannot exceed 100 characters."

    return True, None
