"""
Authentication and access control package for VitalForge R3.
Supports both local cryptographic authentication and cloud Supabase GoTrue Auth.
"""

from vitalforge.auth.models import User, AuthResult
from vitalforge.auth.security import (
    hash_password,
    verify_password,
    validate_email,
    validate_password,
    validate_name,
)
from vitalforge.auth.store import UserStore
from vitalforge.auth.provider import (
    AuthProvider,
    LocalAuthProvider,
    SupabaseAuthProvider,
    get_auth_provider,
    seed_demo_user_if_needed,
)

__all__ = [
    "User",
    "AuthResult",
    "hash_password",
    "verify_password",
    "validate_email",
    "validate_password",
    "validate_name",
    "UserStore",
    "AuthProvider",
    "LocalAuthProvider",
    "SupabaseAuthProvider",
    "get_auth_provider",
    "seed_demo_user_if_needed",
]
