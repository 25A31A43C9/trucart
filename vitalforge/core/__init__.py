"""Core domain schemas, formatting utilities, and contracts for VitalForge."""
from .schema import (
    Product,
    PolicySection,
    EvidenceCitation,
    ClaimType,
    ClaimItem,
    ConstraintState,
    AssistantResponse,
)
from .formatting import format_inr
from .i18n import (
    t,
    get_supported_languages,
    get_language_code,
    get_language_display_name,
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
)

__all__ = [
    "Product",
    "PolicySection",
    "EvidenceCitation",
    "ClaimType",
    "ClaimItem",
    "ConstraintState",
    "AssistantResponse",
    "format_inr",
    "t",
    "get_supported_languages",
    "get_language_code",
    "get_language_display_name",
    "DEFAULT_LANGUAGE",
    "SUPPORTED_LANGUAGES",
]
