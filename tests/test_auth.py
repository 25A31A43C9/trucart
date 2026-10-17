"""
Comprehensive Unit & Integration Tests for VitalForge Auth System.
Tests:
- Registration (name, email, password validation).
- Password security (OWASP PBKDF2-HMAC-SHA256, no plain text storage).
- Login, logout, session expiration and revocation.
- Strict user-level data isolation (User A vs User B).
- Supabase provider integration & local fallback.
"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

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
    LocalAuthProvider,
    SupabaseAuthProvider,
    get_auth_provider,
)


class TestAuthSecurity(unittest.TestCase):
    def test_password_hashing_and_verification(self):
        password = "SecurePassword123"
        hashed = hash_password(password)

        # 1. Must use PBKDF2 with 600,000 iterations
        self.assertTrue(hashed.startswith("pbkdf2_sha256$600000$"))
        # 2. Plaintext password must never appear in hash
        self.assertNotIn(password, hashed)

        # 3. Correct password verifies
        self.assertTrue(verify_password(password, hashed))
        # 4. Incorrect password rejected
        self.assertFalse(verify_password("WrongPassword123", hashed))
        self.assertFalse(verify_password("", hashed))
        self.assertFalse(verify_password(password, "malformed$hash"))

    def test_input_validation(self):
        # Email validation
        self.assertTrue(validate_email("user@example.com")[0])
        self.assertTrue(validate_email("customer.name+tag@store.in")[0])
        self.assertFalse(validate_email("invalid-email")[0])
        self.assertFalse(validate_email("")[0])
        self.assertFalse(validate_email("user@")[0])

        # Password validation
        self.assertTrue(validate_password("SecurePass1")[0])
        self.assertFalse(validate_password("short1")[0])  # < 8 chars
        self.assertFalse(validate_password("nonumbershere")[0])  # no digits
        self.assertFalse(validate_password("12345678")[0])  # no letters
        self.assertFalse(validate_password("")[0])

        # Name validation
        self.assertTrue(validate_name("Alice Johnson")[0])
        self.assertFalse(validate_name("A")[0])  # < 2 chars
        self.assertFalse(validate_name("   ")[0])


class TestLocalAuthProvider(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_users.db"
        self.store = UserStore(self.db_path)
        self.auth = LocalAuthProvider(store=self.store)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registration_success(self):
        res = self.auth.register(
            email="shopper@vitalforge.in",
            password="StrongPassword123",
            name="Rohan Sharma",
        )
        self.assertTrue(res.success)
        self.assertIsNotNone(res.user)
        self.assertEqual(res.user.email, "shopper@vitalforge.in")
        self.assertEqual(res.user.name, "Rohan Sharma")
        self.assertIsNotNone(res.session_token)

    def test_registration_duplicate_email_rejected(self):
        self.auth.register("shopper@vitalforge.in", "Password123", "First User")
        # Attempt with same email (even with different case)
        res = self.auth.register("SHOPPER@vitalforge.in", "Password456", "Second User")
        self.assertFalse(res.success)
        self.assertIn("already exists", res.error_message)

    def test_registration_validation_errors(self):
        # Invalid email
        res1 = self.auth.register("bad-email", "Password123", "User")
        self.assertFalse(res1.success)
        self.assertIn("valid email", res1.error_message)

        # Weak password
        res2 = self.auth.register("user@test.com", "weak", "User")
        self.assertFalse(res2.success)
        self.assertIn("at least 8 characters", res2.error_message)

        # Missing name
        res3 = self.auth.register("user@test.com", "Password123", "")
        self.assertFalse(res3.success)
        self.assertIn("required", res3.error_message)

    def test_login_success_and_session_retrieval(self):
        reg = self.auth.register("alice@test.com", "SecurePass123", "Alice")
        self.assertTrue(reg.success)

        # Log in
        login_res = self.auth.login("alice@test.com", "SecurePass123")
        self.assertTrue(login_res.success)
        self.assertEqual(login_res.user.id, reg.user.id)
        self.assertIsNotNone(login_res.session_token)

        # Retrieve user via session token
        session_user = self.auth.get_user_by_token(login_res.session_token)
        self.assertIsNotNone(session_user)
        self.assertEqual(session_user.id, reg.user.id)

    def test_login_invalid_credentials(self):
        self.auth.register("bob@test.com", "SecurePass123", "Bob")

        # Wrong password
        res1 = self.auth.login("bob@test.com", "WrongPassword123")
        self.assertFalse(res1.success)
        self.assertIn("Invalid email address or password", res1.error_message)

        # Non-existent user
        res2 = self.auth.login("nobody@test.com", "SecurePass123")
        self.assertFalse(res2.success)
        self.assertIn("Invalid email address or password", res2.error_message)

    def test_logout_revokes_session(self):
        login_res = self.auth.register("carol@test.com", "SecurePass123", "Carol")
        token = login_res.session_token

        # Session is valid initially
        self.assertIsNotNone(self.auth.get_user_by_token(token))

        # Logout
        logged_out = self.auth.logout(token)
        self.assertTrue(logged_out)

        # Session must now be invalid
        self.assertIsNone(self.auth.get_user_by_token(token))

    def test_user_data_isolation(self):
        """Verify strict isolation: User A cannot see or mutate User B's saved data."""
        user_a = self.auth.register("user_a@test.com", "Password123", "User A").user
        user_b = self.auth.register("user_b@test.com", "Password123", "User B").user

        # User A saves products
        self.auth.set_user_data(user_a.id, "saved_products", ["VF-LAP-001", "VF-LAP-002"])
        # User B saves different products
        self.auth.set_user_data(user_b.id, "saved_products", ["VF-AUD-001"])

        data_a = self.auth.get_user_data(user_a.id, "saved_products")
        data_b = self.auth.get_user_data(user_b.id, "saved_products")

        self.assertEqual(data_a, ["VF-LAP-001", "VF-LAP-002"])
        self.assertEqual(data_b, ["VF-AUD-001"])

        # User A has no search history yet
        self.assertIsNone(self.auth.get_user_data(user_a.id, "chat_history"))

    def test_expired_session_token_rejected(self):
        """Verify that an expired session token is strictly rejected."""
        from datetime import datetime, timedelta, timezone
        user = self.auth.register("expired@test.com", "Password123", "Expired User").user
        expired_token = "expired-token-123"
        past_time = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        self.store.create_session(user.id, expired_token, past_time)

        # Retrieval must fail because expires_at < now
        self.assertIsNone(self.auth.get_user_by_token(expired_token))
        self.assertIsNone(self.store.get_user_by_session(expired_token))

    def test_session_persistence_across_store_instances(self):
        """Verify that user sessions and data persist across multiple store connections."""
        reg = self.auth.register("persistent@test.com", "Password123", "Persistent User")
        self.assertTrue(reg.success)
        token = reg.session_token
        user_id = reg.user.id

        # Save user data
        self.auth.set_user_data(user_id, "preferences", {"currency": "INR", "dark_mode": False})

        # Create a completely new store instance pointing to the same SQLite database
        new_store = UserStore(self.db_path)
        new_auth = LocalAuthProvider(store=new_store)

        # Retrieve user via token in the new instance
        reloaded_user = new_auth.get_user_by_token(token)
        self.assertIsNotNone(reloaded_user)
        self.assertEqual(reloaded_user.id, user_id)
        self.assertEqual(reloaded_user.email, "persistent@test.com")

        # Retrieve user data in the new instance
        reloaded_prefs = new_auth.get_user_data(user_id, "preferences")
        self.assertEqual(reloaded_prefs, {"currency": "INR", "dark_mode": False})

    def test_user_data_mutation_and_deletion_isolation(self):
        """Verify that mutating or deleting User A's data has zero effect on User B."""
        user_a = self.auth.register("ua@test.com", "Password123", "User A").user
        user_b = self.auth.register("ub@test.com", "Password123", "User B").user

        # User A saves laptops, User B saves audio
        self.auth.set_user_data(user_a.id, "saved_products", ["VF-LAP-001"])
        self.auth.set_user_data(user_b.id, "saved_products", ["VF-AUD-001"])

        # User A updates saved items
        self.auth.set_user_data(user_a.id, "saved_products", ["VF-LAP-001", "VF-LAP-002", "VF-LAP-003"])
        self.assertEqual(len(self.auth.get_user_data(user_a.id, "saved_products")), 3)
        self.assertEqual(self.auth.get_user_data(user_b.id, "saved_products"), ["VF-AUD-001"])

        # User A deletes their saved items
        self.store.delete_user_data(user_a.id, "saved_products")
        self.assertIsNone(self.auth.get_user_data(user_a.id, "saved_products"))
        self.assertEqual(self.auth.get_user_data(user_b.id, "saved_products"), ["VF-AUD-001"])

    def test_no_plaintext_passwords_stored(self):
        """Verify that raw passwords are never stored in the database."""
        raw_password = "SecretPassword123"
        self.auth.register("vault@test.com", raw_password, "Vault User")

        with self.store._connection() as conn:
            row = conn.execute("SELECT password_hash FROM users WHERE email = 'vault@test.com'").fetchone()
            self.assertIsNotNone(row)
            stored_hash = row["password_hash"]

            # Must start with algorithm identifier and 600,000 iterations
            self.assertTrue(stored_hash.startswith("pbkdf2_sha256$600000$"))
            # Plaintext password must NOT appear in the hash
            self.assertNotIn(raw_password, stored_hash)

            # Query all columns as text: plaintext password must not exist anywhere in database
            all_rows = conn.execute("SELECT * FROM users WHERE email = 'vault@test.com'").fetchone()
            row_dict = dict(all_rows)
            for val in row_dict.values():
                self.assertNotIn(raw_password, str(val))

    def test_sql_injection_defense(self):
        """Verify parameterized queries prevent SQL injection payloads in email and login."""
        payload_email = "victim' OR '1'='1"
        payload_pass = "' OR '1'='1' --"

        # Email validation should cleanly catch invalid email format
        res = self.auth.register(payload_email, "ValidPassword123", "SQL Injection Test")
        self.assertFalse(res.success)

        # Login attempt with injection payload must fail cleanly without SQL errors
        res_login = self.auth.login(payload_email, payload_pass)
        self.assertFalse(res_login.success)


class TestSupabaseAuthProviderFallback(unittest.TestCase):
    def test_factory_returns_local_when_no_supabase_env(self):
        with patch.dict("os.environ", {}, clear=True):
            provider = get_auth_provider(force_local=True)
            self.assertIsInstance(provider, LocalAuthProvider)

    def test_factory_returns_supabase_when_env_present(self):
        env = {
            "SUPABASE_URL": "https://xyzcompany.supabase.co",
            "SUPABASE_ANON_KEY": "fake-anon-key-12345",
        }
        with patch.dict("os.environ", env):
            provider = get_auth_provider(force_local=False)
            self.assertIsInstance(provider, SupabaseAuthProvider)
            self.assertEqual(provider.url, "https://xyzcompany.supabase.co")


if __name__ == "__main__":
    unittest.main()
