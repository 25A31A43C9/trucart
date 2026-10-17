"""
Internationalization (i18n) system for VitalForge R3.
Supports English (default), हिन्दी (Hindi), and తెలుగు (Telugu).
Provides comprehensive UI translations across navigation, forms, dialogs,
search prompts, product card buttons, badges, errors, and store policy summaries.
Preserves genuine product names, prices, SKUs, and citation strings without corruption.
"""

from __future__ import annotations
from typing import Any, Dict, Optional

DEFAULT_LANGUAGE = "en"

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "hi": "हिन्दी (Hindi)",
    "te": "తెలుగు (Telugu)",
}

CODE_BY_LABEL: Dict[str, str] = {
    "English": "en",
    "हिन्दी (Hindi)": "hi",
    "తెలుగు (Telugu)": "te",
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        # App branding & navigation
        "app_title": "TruCart",
        "tagline": "Premium AI Commerce Platform",
        "trust_badge": "🛡️ TruCart Verified • Zero-Hallucination Commerce",
        "language_selector_label": "🌐 Language",

        # Authentication screen
        "auth_portal_title": "TruCart Customer Portal",
        "auth_portal_subheadline": "Sign in or register to access genuine catalogue recommendations, real-time verified specs, and personalized bookmarking with zero hallucinations.",
        "tab_signin": "🔑 Sign In",
        "tab_register": "✨ Create Account",
        "demo_account_hint": "💡 <strong>Demonstration Account:</strong> <code>demo@vitalforge.in</code> &bull; Password: <code>DemoPassword123</code>",
        "email_label": "Email Address",
        "email_placeholder": "name@domain.com",
        "password_label": "Password",
        "password_placeholder": "Enter your password",
        "signin_button": "Sign In ↵",
        "err_enter_email_password": "Please enter both email address and password.",
        "auth_failed_prefix": "Authentication failed",
        "fullname_label": "Full Name",
        "fullname_placeholder": "e.g. Rohan Sharma",
        "reg_password_label": "Password (min 8 characters, letters & digits)",
        "reg_password_placeholder": "Choose a secure password",
        "confirm_password_label": "Confirm Password",
        "confirm_password_placeholder": "Re-enter password",
        "create_account_button": "Create Account & Sign In ↵",
        "err_passwords_mismatch": "Passwords do not match. Please ensure both fields are identical.",

        # Security card
        "security_card_title": "🔒 Enterprise Security & Data Segregation",
        "security_card_intro": "TruCart protects customer accounts with production security standards:",
        "security_bullet_1_title": "Cryptographic Salting & Hashing:",
        "security_bullet_1_desc": "Passwords hashed with OWASP PBKDF2-HMAC-SHA256 (600,000 rounds). Plaintext passwords are never stored or logged.",
        "security_bullet_2_title": "Strict Data Isolation:",
        "security_bullet_2_desc": "Your bookmarked products and search preferences are strictly segregated by user ID in persistent storage.",
        "security_bullet_3_title": "Pluggable Architecture:",
        "security_bullet_3_desc": "Zero-configuration encrypted SQLite mode for offline/local evaluation, with automatic Supabase GoTrue Auth cloud integration when configured.",

        # Sidebar navigation
        "auth_customer_badge": "Authenticated Customer",
        "new_chat_button": "➕ New Chat",
        "logout_button": "🚪 Log Out",
        "active_constraints_header": "🧭 Active Constraints",
        "budget_ceiling": "Budget Ceiling",
        "budget_floor": "Budget Floor",
        "category": "Category",
        "brand": "Brand",
        "specs": "Specs",
        "clear_constraints_button": "Clear Search Constraints",
        "saved_products_drawer": "🔖 Saved Products ({count})",
        "no_saved_products": "No products bookmarked yet. Click **Save** on any product card.",
        "compare_saved_button": "⚖️ Compare Saved Products",
        "comparison_tray_header": "⚖️ Comparison Tray ({count}/3)",
        "run_compare_button": "Run Compare",
        "clear_button": "Clear",
        "auth_required_title": "🔒 Authentication Required",
        "auth_required_desc": "Sign in or create an account to access verified product recommendations and your saved bookmarks.",
        "verified_policies_header": "🛡️ Verified Store Policies",
        "policy_returns": "- **30-Day Returns**: Full refund within 30 days. Free return shipping on footwear & apparel exchanges (`POL-RET-01`).",
        "policy_shipping": "- **Shipping**: Free ground shipping on orders over ₹1,499.00 (`POL-SHP-01`).",
        "policy_warranty": "- **Warranty**: 1-year limited manufacturer warranty on electronics & appliances (`POL-WAR-01`).",
        "policy_price_match": "- **Price Match**: Matching authorized direct retailers within 14 days. No marketplace sellers or arbitrary haggling (`POL-PRC-01`).",
        "grounding_caption": "Grounding: **100% Catalogue Verified**",
        "currency_caption": "Currency: **INR (₹) Standard**",

        # Product card actions & tags
        "btn_save": "🔖 Save",
        "btn_saved": "🔖 Saved",
        "btn_compare": "⚖️ Compare",
        "btn_compared": "⚖️ Added",
        "btn_ask_about": "Ask about {name}",
        "badge_in_stock": "🟢 In Stock ({qty})",
        "badge_out_of_stock": "🔴 Out of Stock",
        "citation_label": "Citation:",

        # Assistant turn cards
        "badge_policy_refusal": "🛑 Policy Boundary / Request Declined",
        "badge_clarification": "💬 Clarification Needed",
        "badge_verified_match": "✨ Verified Catalogue Match",
        "zero_hallucinations": "Zero Hallucinations",
        "policy_enforcement": "📜 **Policy Enforcement:** `{citation}`",
        "verified_recommendations_header": "🛍️ Verified Recommendations",
        "citations_audit_proof": "🔍 Source Citations & Audit Proof",
        "verified_truth_citation": "↳ Verified Truth Citation: `{citation}`",

        # Conversation mode
        "shopping_dialogue_header": "Shopping Dialogue",
        "follow_up_input_placeholder": "Ask a follow-up, refine budget, or compare products... (Press Enter to send)",

        # Homepage hero & suggestions
        "hero_headline": "What are you shopping for today?",
        "hero_subheadline": "Describe what you need. VitalForge verifies prices, confirms stock, cites genuine specs, and never hallucinates discounts.",
        "hero_search_placeholder": "Describe what you need, your budget, or your preferred brand... (Press Enter)",
        "hero_search_button": "Search ↵",
        "example_queries_caption": "💡 **Example queries to try:**",
        "example_phone": "📱 Find the best phone under ₹20,000",
        "example_programming": "💻 Compare laptops for programming",
        "example_audio": "🎧 Find wireless audio with good battery life",
        "example_shoes": "👟 Help me find running shoes under ₹11,000",
        "cat_explorer_header": "Explore Popular Categories",
        "cat_explorer_sub": "All items backed by 100% verified catalogue data",
        "cat_laptops": "💻 Laptops (3 SKUs)",
        "cat_audio": "🎧 Audio Gear (3 SKUs)",
        "cat_footwear": "👟 Footwear (2 SKUs)",
        "cat_kitchen": "☕ Kitchen (2 SKUs)",

        # Empty state & Zero match exploration
        "badge_no_matches": "🔍 No Exact Catalog Matches",
        "empty_state_title": "We couldn't find items matching your request",
        "empty_state_desc": "TruCart strictly guarantees 100% verified, in-stock products backed by factual catalogue specifications. We do not invent mock inventory. Explore our verified active departments below:",
        "explore_categories_label": "Explore Verified In-Stock Departments:",

        # Voice & Speech Controls
        "voice_input_tooltip": "🎤 Voice Search (Speak naturally)",
        "voice_unsupported": "Speech recognition is not supported in this browser. Please use keyboard input.",
        "voice_listening": "Listening... Speak your shopping request now.",
        "voice_speak_response": "🔊 Listen to Response",
        "voice_stop_speaking": "⏹️ Stop Voice",
    },
    "hi": {
        # App branding & navigation
        "app_title": "TruCart",
        "tagline": "प्रीमियम AI कॉमर्स प्लेटफॉर्म",
        "trust_badge": "🛡️ TruCart सत्यापित • शून्य-भ्रम कॉमर्स",
        "language_selector_label": "🌐 भाषा / Language",

        # Authentication screen
        "auth_portal_title": "TruCart ग्राहक पोर्टल",
        "auth_portal_subheadline": "वास्तविक कैटलॉग अनुशंसाओं, वास्तविक विनिर्देशों और व्यक्तिगत बुकमार्किंग का उपयोग करने के लिए साइन इन या रजिस्टर करें।",
        "tab_signin": "🔑 साइन इन",
        "tab_register": "✨ नया खाता बनाएँ",
        "demo_account_hint": "💡 <strong>डेमो खाता:</strong> <code>demo@vitalforge.in</code> &bull; पासवर्ड: <code>DemoPassword123</code>",
        "email_label": "ईमेल पता",
        "email_placeholder": "name@domain.com",
        "password_label": "पासवर्ड",
        "password_placeholder": "अपना पासवर्ड दर्ज करें",
        "signin_button": "साइन इन करें ↵",
        "err_enter_email_password": "कृपया ईमेल पता और पासवर्ड दोनों दर्ज करें।",
        "auth_failed_prefix": "प्रमाणीकरण विफल",
        "fullname_label": "पूरा नाम",
        "fullname_placeholder": "जैसे रोहन शर्मा",
        "reg_password_label": "पासवर्ड (न्यूनतम 8 वर्ण, अक्षर और संख्या)",
        "reg_password_placeholder": "एक सुरक्षित पासवर्ड चुनें",
        "confirm_password_label": "पासवर्ड की पुष्टि करें",
        "confirm_password_placeholder": "पुनः पासवर्ड दर्ज करें",
        "create_account_button": "खाता बनाएँ और साइन इन करें ↵",
        "err_passwords_mismatch": "पासवर्ड मेल नहीं खाते। कृपया दोनों फ़ील्ड में एक जैसा पासवर्ड दर्ज करें।",

        # Security card
        "security_card_title": "🔒 एंटरप्राइज सुरक्षा और डेटा पृथक्करण",
        "security_card_intro": "TruCart ग्राहक खातों को उद्योग-मानक सुरक्षा द्वारा सुरक्षित रखता है:",
        "security_bullet_1_title": "क्रिप्टोग्राफिक साल्टिंग और हैशिंग:",
        "security_bullet_1_desc": "पासवर्ड OWASP PBKDF2-HMAC-SHA256 (600,000 राउंड्स) से हैश किए जाते हैं। सादा पासवर्ड कभी संग्रहीत नहीं होता।",
        "security_bullet_2_title": "सख्त डेटा पृथक्करण:",
        "security_bullet_2_desc": "आपके सहेजे गए उत्पाद और खोज प्राथमिकताएँ उपयोगकर्ता आईडी द्वारा दृढ़ता से अलग रखी जाती हैं।",
        "security_bullet_3_title": "प्लग करने योग्य आर्किटेक्चर:",
        "security_bullet_3_desc": "ऑफ़लाइन मूल्यांकन के लिए एन्क्रिप्टेड SQLite और क्लाउड पर Supabase GoTrue Auth का सहज समर्थन।",

        # Sidebar navigation
        "auth_customer_badge": "प्रमाणित ग्राहक",
        "new_chat_button": "➕ नई चैट",
        "logout_button": "🚪 लॉग आउट",
        "active_constraints_header": "🧭 सक्रिय फ़िल्टर",
        "budget_ceiling": "अधिकतम बजट",
        "budget_floor": "न्यूनतम बजट",
        "category": "श्रेणी",
        "brand": "ब्रांड",
        "specs": "विशेषताएँ",
        "clear_constraints_button": "खोज फ़िल्टर हटाएँ",
        "saved_products_drawer": "🔖 सहेजे गए उत्पाद ({count})",
        "no_saved_products": "अभी कोई उत्पाद बुकमार्क नहीं किया गया है। किसी उत्पाद कार्ड पर **सहेजें** पर क्लिक करें।",
        "compare_saved_button": "⚖️ सहेजे गए उत्पादों की तुलना करें",
        "comparison_tray_header": "⚖️ तुलना ट्रे ({count}/3)",
        "run_compare_button": "तुलना करें",
        "clear_button": "हटाएँ",
        "auth_required_title": "🔒 प्रमाणीकरण आवश्यक",
        "auth_required_desc": "सत्यापित उत्पाद अनुशंसाओं और अपने सहेजे गए बुकमार्क तक पहुँचने के लिए साइन इन या रजिस्टर करें।",
        "verified_policies_header": "🛡️ सत्यापित स्टोर नीतियाँ",
        "policy_returns": "- **30-दिन में वापसी**: 30 दिनों के भीतर पूर्ण वापसी। फुटवियर और कपड़ों पर मुफ़्त रिटर्न शिपिंग (`POL-RET-01`).",
        "policy_shipping": "- **शिपिंग**: ₹1,499.00 से अधिक के ऑर्डर पर मुफ़्त ग्राउंड शिपिंग (`POL-SHP-01`).",
        "policy_warranty": "- **वारंटी**: इलेक्ट्रॉनिक्स और उपकरणों पर 1 वर्ष की सीमित निर्माता वारंटी (`POL-WAR-01`).",
        "policy_price_match": "- **प्राइस मैच**: 14 दिनों के भीतर अधिकृत खुदरा विक्रेताओं से मूल्य मिलान। कोई अनधिकृत बाज़ार नहीं (`POL-PRC-01`).",
        "grounding_caption": "सत्यापन: **100% कैटलॉग सत्यापित**",
        "currency_caption": "मुद्रा: **भारतीय रुपया (₹)**",

        # Product card actions & tags
        "btn_save": "🔖 सहेजें",
        "btn_saved": "🔖 सहेजा गया",
        "btn_compare": "⚖️ तुलना करें",
        "btn_compared": "⚖️ जोड़ा गया",
        "btn_ask_about": "{name} के बारे में पूछें",
        "badge_in_stock": "🟢 स्टॉक में उपलब्ध ({qty})",
        "badge_out_of_stock": "🔴 स्टॉक में अनुपलब्ध",
        "citation_label": "संदर्भ:",

        # Assistant turn cards
        "badge_policy_refusal": "🛑 नीति सीमा / अनुरोध अस्वीकृत",
        "badge_clarification": "💬 स्पष्टीकरण आवश्यक",
        "badge_verified_match": "✨ सत्यापित कैटलॉग मिलान",
        "zero_hallucinations": "शून्य भ्रम",
        "policy_enforcement": "📜 **नीति प्रवर्तन:** `{citation}`",
        "verified_recommendations_header": "🛍️ सत्यापित अनुशंसाएँ",
        "citations_audit_proof": "🔍 स्रोत संदर्भ और ऑडिट प्रमाण",
        "verified_truth_citation": "↳ सत्यापित संदर्भ: `{citation}`",

        # Conversation mode
        "shopping_dialogue_header": "शॉपिंग संवाद",
        "follow_up_input_placeholder": "प्रश्न पूछें, बजट बदलें, या उत्पादों की तुलना करें... (Enter दबाएँ)",

        # Homepage hero & suggestions
        "hero_headline": "आज आप क्या खरीदना चाहते हैं?",
        "hero_subheadline": "अपनी आवश्यकता बताएं। VitalForge कीमतों की पुष्टि करता है, स्टॉक जांचता है, वास्तविक विनिर्देशों को उद्धृत करता है, और कभी भी गलत छूट नहीं बताता।",
        "hero_search_placeholder": "अपनी आवश्यकता, बजट या पसंदीदा ब्रांड का विवरण दें... (Enter दबाएँ)",
        "hero_search_button": "खोजें ↵",
        "example_queries_caption": "💡 **प्रयास करने के लिए उदाहरण प्रश्न:**",
        "example_phone": "📱 ₹20,000 के अंदर सबसे अच्छा फोन खोजें",
        "example_programming": "💻 प्रोग्रामिंग के लिए लैपटॉप की तुलना करें",
        "example_audio": "🎧 अच्छी बैटरी लाइफ वाले वायरलेस ऑडियो खोजें",
        "example_shoes": "👟 ₹11,000 के अंदर रनिंग शूज़ खोजने में मदद करें",
        "cat_explorer_header": "लोकप्रिय श्रेणियों को देखें",
        "cat_explorer_sub": "सभी वस्तुएं 100% सत्यापित कैटलॉग डेटा द्वारा समर्थित हैं",
        "cat_laptops": "💻 लैपटॉप (3 SKUs)",
        "cat_audio": "🎧 ऑडियो गियर (3 SKUs)",
        "cat_footwear": "👟 जूते / फुटवियर (2 SKUs)",
        "cat_kitchen": "☕ रसोई उपकरण (2 SKUs)",

        # Empty state & Zero match exploration
        "badge_no_matches": "🔍 कोई सटीक कैटलॉग मिलान नहीं मिला",
        "empty_state_title": "आपकी खोज से मेल खाने वाले उत्पाद नहीं मिले",
        "empty_state_desc": "TruCart केवल 100% सत्यापित, वास्तविक विनिर्देशों वाले इन-स्टॉक उत्पादों की अनुशंसा करता है। हम कभी भी नकली इन्वेंट्री नहीं बनाते हैं। हमारे सत्यापित विभागों को देखें:",
        "explore_categories_label": "सत्यापित इन-स्टॉक विभाग देखें:",

        # Voice & Speech Controls
        "voice_input_tooltip": "🎤 वॉइस सर्च (स्वाभाविक रूप से बोलें)",
        "voice_unsupported": "इस ब्राउज़र में स्पीच रिकग्निशन समर्थित नहीं है। कृपया कीबोर्ड का उपयोग करें।",
        "voice_listening": "सुन रहे हैं... कृपया अपना शॉपिंग प्रश्न बोलें।",
        "voice_speak_response": "🔊 उत्तर सुनें",
        "voice_stop_speaking": "⏹️ आवाज़ रोकें",
    },
    "te": {
        # App branding & navigation
        "app_title": "TruCart",
        "tagline": "ప్రీమియం AI కామర్స్ ప్లాట్‌ఫారమ్",
        "trust_badge": "🛡️ TruCart ధృవీకరించబడింది • జీరో-హాల్యూసినేషన్ కామర్స్",
        "language_selector_label": "🌐 భాష / Language",

        # Authentication screen
        "auth_portal_title": "TruCart కస్టమర్ పోర్టల్",
        "auth_portal_subheadline": "నిజమైన కేటలాగ్ సిఫార్సులు, ఖచ్చితమైన స్పెసిఫికేషన్లు మరియు వ్యక్తిగత బుక్‌మార్క్‌లను పొందడానికి సైన్ ఇన్ లేదా రిజిస్టర్ అవ్వండి.",
        "tab_signin": "🔑 సైన్ ఇన్",
        "tab_register": "✨ కొత్త ఖాతా సృష్టించండి",
        "demo_account_hint": "💡 <strong>డెమో ఖాతా:</strong> <code>demo@vitalforge.in</code> &bull; పాస్‌వర్డ్: <code>DemoPassword123</code>",
        "email_label": "ఈమెయిల్ చిరునామా",
        "email_placeholder": "name@domain.com",
        "password_label": "పాస్‌వర్డ్",
        "password_placeholder": "మీ పాస్‌వర్డ్ నమోదు చేయండి",
        "signin_button": "సైన్ ఇన్ చేయండి ↵",
        "err_enter_email_password": "దయచేసి ఈమెయిల్ మరియు పాస్‌వర్డ్ రెండింటినీ నమోదు చేయండి.",
        "auth_failed_prefix": "ప్రామాణీకరణ విఫలమైంది",
        "fullname_label": "పూర్తి పేరు",
        "fullname_placeholder": "ఉదా. రోహన్ శర్మ",
        "reg_password_label": "పాస్‌వర్డ్ (కనీసం 8 అక్షరాలు, అక్షరాలు & సంఖ్యలు)",
        "reg_password_placeholder": "సురక్షితమైన పాస్‌వర్డ్‌ను ఎంచుకోండి",
        "confirm_password_label": "పాస్‌వర్డ్ నిర్ధారించండి",
        "confirm_password_placeholder": "పాస్‌వర్డ్‌ను మళ్లీ నమోదు చేయండి",
        "create_account_button": "ఖాతా సృష్టించి సైన్ ఇన్ చేయండి ↵",
        "err_passwords_mismatch": "పాస్‌వర్డ్‌లు సరిపోలడం లేదు. దయచేసి రెండు ఫీల్డ్‌లలో ఒకే పాస్‌వర్డ్ ఇవ్వండి.",

        # Security card
        "security_card_title": "🔒 ఎంటర్‌ప్రైజ్ భద్రత మరియు డేటా విభజన",
        "security_card_intro": "TruCart కస్టమర్ ఖాతాలను అత్యున్నత భద్రతా ప్రమాణాలతో రక్షిస్తుంది:",
        "security_bullet_1_title": "క్రిప్టోగ్రాఫిక్ సాల్టింగ్ & హ్యాషింగ్:",
        "security_bullet_1_desc": "పాస్‌వర్డ్‌లు OWASP PBKDF2-HMAC-SHA256 (600,000 రౌండ్లు) తో భద్రపరచబడతాయి. ప్లెయిన్‌టెక్స్ట్ పాస్‌వర్డ్‌లు ఎప్పుడూ నిల్వ చేయబడవు.",
        "security_bullet_2_title": "ఖచ్చితమైన డేటా విభజన:",
        "security_bullet_2_desc": "మీ సేవ్ చేసిన ఉత్పత్తులు మరియు శోధన ప్రాధాన్యతలు వినియోగదారు ID ద్వారా వేరు చేయబడతాయి.",
        "security_bullet_3_title": "ప్లగ్ చేయగల ఆర్కిటెక్చర్:",
        "security_bullet_3_desc": "ఆఫ్‌లైన్ మూల్యాంకనం కోసం ఎన్‌క్రిప్ట్ చేసిన SQLite మరియు క్లౌడ్ కోసం Supabase GoTrue Auth అనుసంధానం.",

        # Sidebar navigation
        "auth_customer_badge": "ధృవీకరించబడిన కస్టమర్",
        "new_chat_button": "➕ కొత్త చాట్",
        "logout_button": "🚪 లాగ్ అవుట్",
        "active_constraints_header": "🧭 యాక్టివ్ ఫిల్టర్లు",
        "budget_ceiling": "గరిష్ట బడ్జెట్",
        "budget_floor": "కనిష్ట బడ్జెట్",
        "category": "వర్గం",
        "brand": "బ్రాండ్",
        "specs": "స్పెసిఫికేషన్లు",
        "clear_constraints_button": "శోధన ఫిల్టర్లను తొలగించండి",
        "saved_products_drawer": "🔖 సేవ్ చేసిన ఉత్పత్తులు ({count})",
        "no_saved_products": "ఇంకా ఏ ఉత్పత్తులు సేవ్ చేయబడలేదు. ఉత్పత్తి కార్డ్‌పై **సేవ్** క్లిక్ చేయండి.",
        "compare_saved_button": "⚖️ సేవ్ చేసిన ఉత్పత్తులను సరిపోల్చండి",
        "comparison_tray_header": "⚖️ పోలిక ట్రే ({count}/3)",
        "run_compare_button": "సరిపోల్చండి",
        "clear_button": "తొలగించు",
        "auth_required_title": "🔒 ప్రామాణీకరణ అవసరం",
        "auth_required_desc": "ధృవీకరించబడిన ఉత్పత్తి సిఫార్సులు మరియు మీ సేవ్ చేసిన వస్తువులను పొందడానికి సైన్ ఇన్ లేదా రిజిస్టర్ అవ్వండి.",
        "verified_policies_header": "🛡️ ధృవీకరించబడిన స్టోర్ విధానాలు",
        "policy_returns": "- **30-రోజుల రిటర్న్స్**: 30 రోజుల్లో పూర్తి రీఫండ్. పాదరక్షలు మరియు దుస్తులపై ఉచిత రిటర్న్ షిప్పింగ్ (`POL-RET-01`).",
        "policy_shipping": "- **షిప్పింగ్**: ₹1,499.00 పైన ఆర్డర్లపై ఉచిత గ్రౌండ్ షిప్పింగ్ (`POL-SHP-01`).",
        "policy_warranty": "- **వారంటీ**: ఎలక్ట్రానిక్స్ మరియు ఉపకరణాలపై 1 సంవత్సరం పరిమిత తయారీదారు వారంటీ (`POL-WAR-01`).",
        "policy_price_match": "- **ధర సరిపోలిక**: 14 రోజుల్లో అధీకృత రిటైలర్లతో ధర సరిపోలిక (`POL-PRC-01`).",
        "grounding_caption": "ఆధారం: **100% కేటలాగ్ ధృవీకరించబడింది**",
        "currency_caption": "కరెన్సీ: **భారతీయ రూపాయి (₹)**",

        # Product card actions & tags
        "btn_save": "🔖 సేవ్ చేయి",
        "btn_saved": "🔖 సేవ్ చేయబడింది",
        "btn_compare": "⚖️ సరిపోల్చు",
        "btn_compared": "⚖️ జోడించబడింది",
        "btn_ask_about": "{name} గురించి అడగండి",
        "badge_in_stock": "🟢 స్టాక్‌లో ఉంది ({qty})",
        "badge_out_of_stock": "🔴 స్టాక్‌లో లేదు",
        "citation_label": "రిఫరెన్స్:",

        # Assistant turn cards
        "badge_policy_refusal": "🛑 విధాన పరిమితి / అభ్యర్థన తిరస్కరించబడింది",
        "badge_clarification": "💬 వివరణ అవసరం",
        "badge_verified_match": "✨ ధృవీకరించబడిన కేటలాగ్ మ్యాచ్",
        "zero_hallucinations": "జీరో హాల్యూసినేషన్లు",
        "policy_enforcement": "📜 **విధాన అమలు:** `{citation}`",
        "verified_recommendations_header": "🛍️ ధృవీకరించబడిన సిఫార్సులు",
        "citations_audit_proof": "🔍 మూల ప్రమాణాలు మరియు ఆడిట్ రుజువు",
        "verified_truth_citation": "↳ ధృవీకరించబడిన రిఫరెన్స్: `{citation}`",

        # Conversation mode
        "shopping_dialogue_header": "షాపింగ్ సంభాషణ",
        "follow_up_input_placeholder": "ప్రశ్న అడగండి, బడ్జెట్ మార్చండి లేదా ఉత్పత్తులను సరిపోల్చండి... (Enter నొక్కండి)",

        # Homepage hero & suggestions
        "hero_headline": "ఈ రోజు మీరు ఏమి కొనాలనుకుంటున్నారు?",
        "hero_subheadline": "మీకు ఏమి కావాలో వివరించండి. VitalForge ధరలను ధృవీకరిస్తుంది, స్టాక్‌ను తనిఖీ చేస్తుంది, నిజమైన స్పెసిఫికేషన్లను చూపుతుంది మరియు ఎప్పుడూ తప్పుడు డిస్కౌంట్లను సృష్టించదు.",
        "hero_search_placeholder": "మీకు కావాల్సిన వస్తువు, బడ్జెట్ లేదా బ్రాండ్ వివరించండి... (Enter నొక్కండి)",
        "hero_search_button": "వెతకండి ↵",
        "example_queries_caption": "💡 **ప్రయత్నించడానికి ఉదాహరణ ప్రశ్నలు:**",
        "example_phone": "📱 ₹20,000 లోపు ఉత్తమ ఫోన్ కనుగొనండి",
        "example_programming": "💻 ప్రోగ్రామింగ్ కోసం ల్యాప్‌టాప్‌లను సరిపోల్చండి",
        "example_audio": "🎧 మంచి బ్యాటరీ లైఫ్ ఉన్న వైర్‌లెస్ ఆడియో కనుగొనండి",
        "example_shoes": "👟 ₹11,000 లోపు రన్నింగ్ షూస్ కనుగొనడంలో సహాయపడండి",
        "cat_explorer_header": "జనాదరణ పొందిన వర్గాలను చూడండి",
        "cat_explorer_sub": "అన్ని ఉత్పత్తులు 100% ధృవీకరించబడిన కేటలాగ్ డేటా ఆధారితమైనవి",
        "cat_laptops": "💻 ల్యాప్‌టాప్‌లు (3 SKUs)",
        "cat_audio": "🎧 ఆడియో గేర్ (3 SKUs)",
        "cat_footwear": "👟 పాదరక్షలు (2 SKUs)",
        "cat_kitchen": "☕ కిచెన్ ఉపకరణాలు (2 SKUs)",

        # Empty state & Zero match exploration
        "badge_no_matches": "🔍 ఖచ్చితమైన కేటలాగ్ సరిపోలికలు కనుగొనబడలేదు",
        "empty_state_title": "ఈ శోధనకు సరిపోలే ఉత్పత్తులు కనుగొనబడలేదు",
        "empty_state_desc": "TruCart కేవలం 100% ధృవీకరించబడిన, వాస్తవ కేటలాగ్ వివరణలతో కూడిన ఇన్-స్టాక్ ఉత్పత్తులను మాత్రమే సిఫార్సు చేస్తుంది. క్రింద మా ధృవీకరించబడిన విభాగాలను అన్వేషించండి:",
        "explore_categories_label": "ధృవీకరించబడిన ఇన్-స్టాక్ విభాగాలను అన్వేషించండి:",

        # Voice & Speech Controls
        "voice_input_tooltip": "🎤 వాయిస్ సెర్చ్ (సహజంగా మాట్లాడండి)",
        "voice_unsupported": "ఈ బ్రౌజర్‌లో స్పీచ్ రికగ్నిషన్ సపోర్ట్ లేదు. దయచేసి కీబోర్డ్ ఉపయోగించండి.",
        "voice_listening": "వింటున్నాము... దయచేసి మీ షాపింగ్ అభ్యర్థనను మాట్లాడండి.",
        "voice_speak_response": "🔊 సమాధానం వినండి",
        "voice_stop_speaking": "⏹️ వాయిస్ ఆపండి",
    },
}


def get_supported_languages() -> Dict[str, str]:
    """Returns mapping of language code to display name."""
    return dict(SUPPORTED_LANGUAGES)


def get_language_code(display_name: str) -> str:
    """Resolve display name to code with default fallback."""
    return CODE_BY_LABEL.get(display_name, DEFAULT_LANGUAGE)


def get_language_display_name(code: str) -> str:
    """Resolve code to display name with default fallback."""
    return SUPPORTED_LANGUAGES.get(code, SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE])


def t(key: str, lang: Optional[str] = None, **kwargs: Any) -> str:
    """
    Look up localized UI text for `key` in `lang`.
    Falls back gracefully to English, then to `key` itself if missing.
    Interpolates any provided formatting kwargs safely.
    """
    effective_lang = lang if lang in TRANSLATIONS else DEFAULT_LANGUAGE
    template = TRANSLATIONS[effective_lang].get(key)
    if template is None:
        template = TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)

    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template

    return template
