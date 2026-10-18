"""
Voice input custom component bridge for Streamlit.
Provides two-way communication between browser speech recognition and Python.
"""

from __future__ import annotations
import os
from typing import Any, Dict, Optional
import streamlit.components.v1 as components

_COMPONENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_input")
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
    return _voice_input_component(
        lang=lang,
        voice_locale=voice_locale,
        tooltip=tooltip,
        is_processing=is_processing,
        key=key,
        default=None,
    )
