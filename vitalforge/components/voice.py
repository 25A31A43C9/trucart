"""
Voice input custom component bridge for TrueCart.
Uses Streamlit's component mechanism with reliable handshake retry,
automatic single-trigger submission, and graceful browser fallbacks.
"""

from __future__ import annotations
import os
from typing import Any, Dict, Optional
import streamlit.components.v1 as components

_COMPONENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_input")
_INDEX_FILE = os.path.join(_COMPONENT_DIR, "index.html")
with open(_INDEX_FILE, "r", encoding="utf-8") as _f:
    HTML_CONTENT = _f.read()
_voice_input_component = components.declare_component("trucart_voice_input", path=_COMPONENT_DIR)


def voice_input_widget(
    lang: str = "en",
    voice_locale: str = "en-IN",
    tooltip: str = "Search with voice",
    is_processing: bool = False,
    key: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Renders browser speech recognition custom component.
    Returns None or a dict: {"id": str, "transcript": str}
    """
    try:
        from streamlit.runtime import get_instance
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx
        ctx = get_script_run_ctx()
        if ctx is not None:
            runtime = get_instance()
            if hasattr(runtime, "component_registry"):
                runtime.component_registry.register_component(_voice_input_component)
    except Exception:
        pass

    return _voice_input_component(
        lang=lang,
        voice_locale=voice_locale,
        tooltip=tooltip,
        is_processing=is_processing,
        key=key,
        default=None,
    )
