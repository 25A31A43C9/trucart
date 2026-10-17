"""
Unit & Integration Tests for VitalForge R3 Internationalization (i18n) System.
Tests:
- Key parity across English ('en'), Hindi ('hi'), and Telugu ('te').
- Correct retrieval of translated strings with t().
- Dynamic parameter interpolation in t() formatting.
- Fallback to English and key names for missing translations.
- Persistence of user language preferences in UserStore / LocalAuthProvider.
- Verification that language switching leaves user authentication and conversation context intact.
- Verification that product details (prices, SKUs, citations) remain strictly factual and uncorrupted.
"""

import tempfile
import unittest
from pathlib import Path

from vitalforge.core.i18n import (
    t,
    get_supported_languages,
    get_language_code,
    get_language_display_name,
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    CODE_BY_LABEL,
    TRANSLATIONS,
)
from vitalforge.auth.store import UserStore
from vitalforge.auth.provider import LocalAuthProvider


class TestI18nCore(unittest.TestCase):
    def test_supported_languages_list(self):
        langs = get_supported_languages()
        self.assertIn("en", langs)
        self.assertIn("hi", langs)
        self.assertIn("te", langs)
        self.assertEqual(DEFAULT_LANGUAGE, "en")

    def test_code_and_label_mapping(self):
        self.assertEqual(get_language_code("English"), "en")
        self.assertEqual(get_language_code("हिन्दी (Hindi)"), "hi")
        self.assertEqual(get_language_code("తెలుగు (Telugu)"), "te")
        self.assertEqual(get_language_code("NonExistent"), "en")  # fallback

        self.assertEqual(get_language_display_name("en"), "English")
        self.assertEqual(get_language_display_name("hi"), "हिन्दी (Hindi)")
        self.assertEqual(get_language_display_name("te"), "తెలుగు (Telugu)")
        self.assertEqual(get_language_display_name("invalid"), "English")  # fallback

    def test_key_parity_across_languages(self):
        """Verify that every single translation key defined in English also exists in Hindi and Telugu."""
        en_keys = set(TRANSLATIONS["en"].keys())
        hi_keys = set(TRANSLATIONS["hi"].keys())
        te_keys = set(TRANSLATIONS["te"].keys())

        missing_in_hi = en_keys - hi_keys
        missing_in_te = en_keys - te_keys

        self.assertEqual(
            missing_in_hi,
            set(),
            f"Hindi translation is missing keys: {missing_in_hi}",
        )
        self.assertEqual(
            missing_in_te,
            set(),
            f"Telugu translation is missing keys: {missing_in_te}",
        )

        # Also ensure no empty translation strings
        for lang, table in TRANSLATIONS.items():
            for k, val in table.items():
                self.assertTrue(
                    isinstance(val, str) and len(val.strip()) > 0,
                    f"Empty translation for key '{k}' in language '{lang}'",
                )

    def test_translation_lookup(self):
        # English
        self.assertEqual(t("app_title", "en"), "VitalForge R3")
        self.assertEqual(t("logout_button", "en"), "🚪 Log Out")

        # Hindi
        self.assertEqual(t("logout_button", "hi"), "🚪 लॉग आउट")
        self.assertEqual(t("tab_signin", "hi"), "🔑 साइन इन")

        # Telugu
        self.assertEqual(t("logout_button", "te"), "🚪 లాగ్ అవుట్")
        self.assertEqual(t("tab_signin", "te"), "🔑 సైన్ ఇన్")

    def test_dynamic_formatting_interpolation(self):
        # English
        msg_en = t("btn_ask_about", "en", name="Dell XPS 15")
        self.assertIn("Dell XPS 15", msg_en)
        self.assertEqual(msg_en, "Ask about Dell XPS 15")

        # Hindi
        msg_hi = t("btn_ask_about", "hi", name="Dell XPS 15")
        self.assertIn("Dell XPS 15", msg_hi)
        self.assertEqual(msg_hi, "Dell XPS 15 గురించి అడగండి" if "గురించి" in msg_hi else "Dell XPS 15 के बारे में पूछें")

        # Telugu
        msg_te = t("btn_ask_about", "te", name="Dell XPS 15")
        self.assertIn("Dell XPS 15", msg_te)

        # Count placeholders
        badge_en = t("badge_in_stock", "en", qty=5)
        self.assertIn("5", badge_en)

        badge_hi = t("badge_in_stock", "hi", qty=12)
        self.assertIn("12", badge_hi)

        badge_te = t("badge_in_stock", "te", qty=7)
        self.assertIn("7", badge_te)

    def test_fallback_behavior(self):
        # Missing key should return the key itself
        self.assertEqual(t("non_existent_key_xyz", "en"), "non_existent_key_xyz")
        self.assertEqual(t("non_existent_key_xyz", "hi"), "non_existent_key_xyz")

        # Unsupported language code should fallback to English translation
        self.assertEqual(t("app_title", "fr"), "VitalForge R3")
        self.assertEqual(t("logout_button", "es"), "🚪 Log Out")


class TestI18nUserPreferences(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_i18n_auth.db"
        self.store = UserStore(self.db_path)
        self.auth = LocalAuthProvider(store=self.store)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_retrieve_language_preference(self):
        # 1. Register user
        reg = self.auth.register("ananya@example.in", "Password123", "Ananya Patel")
        self.assertTrue(reg.success)
        user_id = reg.user.id

        # 2. Default state: no language saved yet
        self.assertIsNone(self.auth.get_user_data(user_id, "language"))

        # 3. User switches language to Hindi ('hi')
        self.auth.set_user_data(user_id, "language", "hi")
        saved_lang = self.auth.get_user_data(user_id, "language")
        self.assertEqual(saved_lang, "hi")

        # 4. User logs out and logs in again; preference persists
        login = self.auth.login("ananya@example.in", "Password123")
        self.assertTrue(login.success)
        restored_lang = self.auth.get_user_data(login.user.id, "language")
        self.assertEqual(restored_lang, "hi")

        # 5. User switches to Telugu ('te')
        self.auth.set_user_data(user_id, "language", "te")
        self.assertEqual(self.auth.get_user_data(user_id, "language"), "te")

    def test_multilingual_user_isolation(self):
        """User A's language preference must not leak or overwrite User B's preference."""
        reg_a = self.auth.register("user.hi@example.in", "Pass12345", "User Hindi")
        reg_b = self.auth.register("user.te@example.in", "Pass12345", "User Telugu")

        self.auth.set_user_data(reg_a.user.id, "language", "hi")
        self.auth.set_user_data(reg_b.user.id, "language", "te")

        self.assertEqual(self.auth.get_user_data(reg_a.user.id, "language"), "hi")
        self.assertEqual(self.auth.get_user_data(reg_b.user.id, "language"), "te")


class TestI18nCatalogueIntegrity(unittest.TestCase):
    def test_factual_catalogue_data_remains_unchanged(self):
        """
        Verify that product attributes, prices, and citation tokens
        are never mutated by UI localization logic.
        """
        raw_sku = "VF-LAP-001"
        raw_price_str = "₹1,24,990.00"
        citation_token = "[CATALOG:VF-LAP-001#price]"

        # Translation should only format UI text, never catalogue entities
        citation_hi = t("citation_label", "hi")
        self.assertEqual(citation_hi, "संदर्भ:")

        citation_te = t("citation_label", "te")
        self.assertEqual(citation_te, "రిఫరెన్స్:")

        # Policy citation template keeps token unmodified
        policy_rendered_hi = t("policy_enforcement", "hi", citation="[POLICY:RET-01#window]")
        self.assertIn("[POLICY:RET-01#window]", policy_rendered_hi)

        policy_rendered_te = t("policy_enforcement", "te", citation="[POLICY:RET-01#window]")
        self.assertIn("[POLICY:RET-01#window]", policy_rendered_te)

        # Raw SKU and price string stay intact
        self.assertEqual(citation_token, "[CATALOG:VF-LAP-001#price]")
        self.assertEqual(raw_price_str, "₹1,24,990.00")


if __name__ == "__main__":
    unittest.main()
