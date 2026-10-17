"""
Authentication provider interfaces and implementations.
Provides:
1. LocalAuthProvider: Zero-external-dependency, cryptographic PBKDF2-HMAC-SHA256 authentication with user data isolation.
2. SupabaseAuthProvider: Cloud-native Supabase GoTrue Auth adapter automatically activated when credentials are provided.
"""

from __future__ import annotations
import json
import os
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Union

from vitalforge.auth.models import User, AuthResult
from vitalforge.auth.security import (
    hash_password,
    verify_password,
    generate_session_token,
    validate_email,
    validate_password,
    validate_name,
)
from vitalforge.auth.store import UserStore


class AuthProvider(ABC):
    """Abstract interface for authentication and user-level data persistence."""

    @abstractmethod
    def register(self, email: str, password: str, name: str) -> AuthResult:
        """Register a new user account."""
        pass

    @abstractmethod
    def login(self, email: str, password: str) -> AuthResult:
        """Authenticate user credentials and return an active session token."""
        pass

    @abstractmethod
    def logout(self, session_token: str) -> bool:
        """Terminate an active session."""
        pass

    @abstractmethod
    def get_user_by_token(self, session_token: str) -> Optional[User]:
        """Fetch user profile from an active session token."""
        pass

    @abstractmethod
    def get_user_data(self, user_id: str, key: str) -> Optional[Any]:
        """Retrieve user-isolated data."""
        pass

    @abstractmethod
    def set_user_data(self, user_id: str, key: str, value: Any) -> None:
        """Store user-isolated data."""
        pass


class LocalAuthProvider(AuthProvider):
    """
    Standard OWASP-compliant cryptographic local authentication provider.
    Requires zero external services, ensuring reliable local development and offline test execution.
    """

    def __init__(self, store: Optional[UserStore] = None, session_duration_days: int = 7) -> None:
        self.store = store or UserStore()
        self.session_duration = timedelta(days=session_duration_days)

    def register(self, email: str, password: str, name: str) -> AuthResult:
        # 1. Validation
        valid_name, err_name = validate_name(name)
        if not valid_name:
            return AuthResult(success=False, error_message=err_name)

        valid_email, err_email = validate_email(email)
        if not valid_email:
            return AuthResult(success=False, error_message=err_email)

        valid_pwd, err_pwd = validate_password(password)
        if not valid_pwd:
            return AuthResult(success=False, error_message=err_pwd)

        # 2. Check for existing user
        clean_email = email.lower().strip()
        existing = self.store.get_user_by_email(clean_email)
        if existing:
            return AuthResult(
                success=False,
                error_message="An account with this email address already exists. Please log in instead.",
            )

        # 3. Create password hash and persist user
        pwd_hash = hash_password(password)
        try:
            user = self.store.create_user(clean_email, pwd_hash, name.strip())
        except Exception as e:
            return AuthResult(
                success=False,
                error_message=f"Registration failed due to a database error: {e}",
            )

        # 4. Generate initial active session
        token = generate_session_token()
        expires_at = (datetime.now(timezone.utc) + self.session_duration).isoformat()
        self.store.create_session(user.id, token, expires_at)

        return AuthResult(success=True, user=user, session_token=token)

    def login(self, email: str, password: str) -> AuthResult:
        clean_email = (email or "").lower().strip()
        if not clean_email or not password:
            return AuthResult(
                success=False,
                error_message="Please enter both your email address and password.",
            )

        user_entry = self.store.get_user_by_email(clean_email)
        if not user_entry:
            # Generic message to prevent user enumeration
            return AuthResult(
                success=False,
                error_message="Invalid email address or password. Please check your credentials.",
            )

        user, stored_hash = user_entry
        if not verify_password(password, stored_hash):
            return AuthResult(
                success=False,
                error_message="Invalid email address or password. Please check your credentials.",
            )

        token = generate_session_token()
        expires_at = (datetime.now(timezone.utc) + self.session_duration).isoformat()
        self.store.create_session(user.id, token, expires_at)

        return AuthResult(success=True, user=user, session_token=token)

    def logout(self, session_token: str) -> bool:
        if not session_token:
            return False
        return self.store.delete_session(session_token)

    def get_user_by_token(self, session_token: str) -> Optional[User]:
        if not session_token:
            return None
        return self.store.get_user_by_session(session_token)

    def get_user_data(self, user_id: str, key: str) -> Optional[Any]:
        return self.store.get_user_data(user_id, key)

    def set_user_data(self, user_id: str, key: str, value: Any) -> None:
        self.store.set_user_data(user_id, key, value)


class SupabaseAuthProvider(AuthProvider):
    """
    Cloud-native authentication provider connecting to Supabase GoTrue Auth REST API.
    Activated when SUPABASE_URL and SUPABASE_ANON_KEY are provided.
    Falls back gracefully to local store for isolated user data.
    """

    def __init__(
        self,
        supabase_url: str,
        supabase_key: str,
        local_store: Optional[UserStore] = None,
    ) -> None:
        self.url = supabase_url.rstrip("/")
        self.key = supabase_key
        self.local_store = local_store or UserStore()

    def _get_headers(self, token: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "apikey": self.key,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def register(self, email: str, password: str, name: str) -> AuthResult:
        valid_name, err_name = validate_name(name)
        if not valid_name:
            return AuthResult(success=False, error_message=err_name)

        valid_email, err_email = validate_email(email)
        if not valid_email:
            return AuthResult(success=False, error_message=err_email)

        valid_pwd, err_pwd = validate_password(password)
        if not valid_pwd:
            return AuthResult(success=False, error_message=err_pwd)

        endpoint = f"{self.url}/auth/v1/signup"
        payload = json.dumps({
            "email": email.strip(),
            "password": password,
            "data": {"name": name.strip()},
        }).encode("utf-8")

        req = urllib.request.Request(endpoint, data=payload, headers=self._get_headers(), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                user_data = data.get("user") or data
                user = User(
                    id=str(user_data["id"]),
                    email=user_data.get("email", email).lower(),
                    name=user_data.get("user_metadata", {}).get("name", name),
                )
                session_token = data.get("access_token")
                return AuthResult(success=True, user=user, session_token=session_token)
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                msg = err_data.get("msg") or err_data.get("error_description") or str(e)
            except Exception:
                msg = str(e)
            return AuthResult(success=False, error_message=f"Supabase registration error: {msg}")
        except Exception as e:
            return AuthResult(success=False, error_message=f"Network error connecting to Supabase: {e}")

    def login(self, email: str, password: str) -> AuthResult:
        if not email or not password:
            return AuthResult(success=False, error_message="Please enter both email and password.")

        endpoint = f"{self.url}/auth/v1/token?grant_type=password"
        payload = json.dumps({"email": email.strip(), "password": password}).encode("utf-8")
        req = urllib.request.Request(endpoint, data=payload, headers=self._get_headers(), method="POST")

        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                user_data = data["user"]
                user = User(
                    id=str(user_data["id"]),
                    email=user_data.get("email", email).lower(),
                    name=user_data.get("user_metadata", {}).get("name", "Customer"),
                )
                session_token = data.get("access_token")
                return AuthResult(success=True, user=user, session_token=session_token)
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                msg = err_data.get("msg") or err_data.get("error_description") or "Invalid email or password."
            except Exception:
                msg = "Invalid email or password."
            return AuthResult(success=False, error_message=msg)
        except Exception as e:
            return AuthResult(success=False, error_message=f"Network error connecting to Supabase: {e}")

    def logout(self, session_token: str) -> bool:
        if not session_token:
            return False
        endpoint = f"{self.url}/auth/v1/logout"
        req = urllib.request.Request(endpoint, headers=self._get_headers(session_token), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10.0):
                return True
        except Exception:
            return False

    def get_user_by_token(self, session_token: str) -> Optional[User]:
        if not session_token:
            return None
        endpoint = f"{self.url}/auth/v1/user"
        req = urllib.request.Request(endpoint, headers=self._get_headers(session_token), method="GET")
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                user_data = json.loads(resp.read().decode("utf-8"))
                return User(
                    id=str(user_data["id"]),
                    email=user_data.get("email", "").lower(),
                    name=user_data.get("user_metadata", {}).get("name", "Customer"),
                )
        except Exception:
            return None

    def get_user_data(self, user_id: str, key: str) -> Optional[Any]:
        return self.local_store.get_user_data(user_id, key)

    def set_user_data(self, user_id: str, key: str, value: Any) -> None:
        self.local_store.set_user_data(user_id, key, value)


def get_auth_provider(
    db_path: Optional[Union[str, Path]] = None,
    force_local: bool = False,
) -> AuthProvider:
    """
    Factory creating the appropriate authentication provider:
    - If SUPABASE_URL and SUPABASE_ANON_KEY (or SUPABASE_KEY) are defined: returns SupabaseAuthProvider.
    - Otherwise (default local mode): returns LocalAuthProvider with SQLite storage.
    """
    if not force_local:
        supabase_url = os.environ.get("SUPABASE_URL")
        supabase_key = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("SUPABASE_KEY")

        # Also check Streamlit secrets if running inside Streamlit
        if not supabase_url or not supabase_key:
            try:
                import streamlit as st
                if hasattr(st, "secrets") and "SUPABASE_URL" in st.secrets:
                    supabase_url = st.secrets["SUPABASE_URL"]
                    supabase_key = st.secrets.get("SUPABASE_ANON_KEY") or st.secrets.get("SUPABASE_KEY")
            except Exception:
                pass

        if supabase_url and supabase_key:
            return SupabaseAuthProvider(
                supabase_url=supabase_url,
                supabase_key=supabase_key,
                local_store=UserStore(db_path=db_path),
            )

    return LocalAuthProvider(store=UserStore(db_path=db_path))


def seed_demo_user_if_needed(provider: AuthProvider) -> None:
    """Pre-seeds a demo account for immediate demonstration/evaluation if it does not exist."""
    if isinstance(provider, LocalAuthProvider):
        demo_email = "demo@vitalforge.in"
        if not provider.store.get_user_by_email(demo_email):
            provider.register(
                email=demo_email,
                password="DemoPassword123",
                name="TalentAP Evaluator",
            )

