"""
Voice input custom component bridge for TrueCart.
Uses Streamlit Custom Components v2 (CCv2) for zero-iframe,
native browser speech recognition with automatic single-trigger submission.
"""

from __future__ import annotations
from typing import Any, Dict, Optional
import streamlit as st

HTML_CONTENT = """
<div class="trucart-voice-root" id="voice-root">
    <style>
        .trucart-voice-box {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 6px;
            width: 100%;
            margin: 4px 0 8px 0;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        .trucart-mic-btn {
            background: #FFFFFF;
            border: 1.5px solid #84CC16;
            color: #121316;
            border-radius: 9999px;
            padding: 6px 18px;
            font-size: 0.84rem;
            font-weight: 700;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            box-shadow: 0 1px 4px rgba(132, 204, 22, 0.2);
            transition: all 0.2s ease;
            outline: none;
            user-select: none;
        }
        .trucart-mic-btn:hover:not(:disabled) {
            background: #F7FEE7;
            border-color: #65A30D;
            box-shadow: 0 2px 8px rgba(132, 204, 22, 0.35);
        }
        .trucart-mic-btn:disabled {
            opacity: 0.65;
            cursor: not-allowed;
            border-color: #D1D3CD;
            background: #F4F4F1;
        }
        .trucart-mic-btn.listening {
            background: #F7FEE7;
            border-color: #4D7C0F;
            animation: tc-pulse 1.5s infinite;
        }
        @keyframes tc-pulse {
            0% { box-shadow: 0 0 0 0 rgba(132, 204, 22, 0.6); }
            70% { box-shadow: 0 0 0 8px rgba(132, 204, 22, 0); }
            100% { box-shadow: 0 0 0 0 rgba(132, 204, 22, 0); }
        }
        .trucart-status {
            font-size: 0.8rem;
            color: #4B4E54;
            min-height: 1.25rem;
            text-align: center;
            max-width: 95%;
            word-break: break-word;
        }
    </style>
    <div class="trucart-voice-box">
        <button id="mic-btn" class="trucart-mic-btn" type="button">
            <span id="mic-icon">🎤</span>
            <span id="mic-label">Search with voice</span>
        </button>
        <div id="mic-status" class="trucart-status"></div>
    </div>
</div>
"""

JS_CONTENT = """\
export default function (component) {
    const { data, parentElement, setTriggerValue } = component;
    const btn = parentElement.querySelector("#mic-btn");
    const icon = parentElement.querySelector("#mic-icon");
    const label = parentElement.querySelector("#mic-label");
    const status = parentElement.querySelector("#mic-status");

    if (!btn || !icon || !label || !status) return;

    const currentLocale = data?.voice_locale || "en-IN";
    const currentTooltip = data?.tooltip || "Search with voice";
    const isProcessing = !!data?.is_processing;

    if (isProcessing) {
        btn.disabled = true;
        status.innerHTML = "<span style='color:#737780;'>Processing query...</span>";
    } else {
        btn.disabled = false;
        label.innerText = currentTooltip;
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
        btn.onclick = () => {
            status.innerHTML = "<span style='color:#991B1B;'>⚠️ Browser speech recognition not supported in this browser. Please use the search bar.</span>";
        };
        return;
    }

    if (!window._trucart_speech_rec) {
        window._trucart_speech_rec = new SpeechRec();
        window._trucart_speech_rec.continuous = false;
        window._trucart_speech_rec.interimResults = false;
    }
    const recognition = window._trucart_speech_rec;

    recognition.onstart = () => {
        btn.className = "trucart-mic-btn listening";
        icon.innerText = "🔴";
        label.innerText = "Listening...";
        status.innerHTML = "<span style='color:#3F6212; font-weight:600;'>🟢 Listening in " + currentLocale + "... Speak your shopping query now.</span>";
    };

    recognition.onresult = (event) => {
        if (!event.results || event.results.length === 0) return;
        const transcript = event.results[0][0].transcript;
        if (!transcript || !transcript.trim()) {
            status.innerHTML = "<span style='color:#737780;'>No speech detected. Click mic to retry.</span>";
            resetBtn();
            return;
        }

        const cleanQuery = transcript.trim();
        btn.disabled = true;
        btn.className = "trucart-mic-btn";
        icon.innerText = "⏳";
        label.innerText = "Searching...";
        status.innerHTML = "<span style='color:#3F6212; font-weight:700;'>✅ Transcribed: \\"" + cleanQuery.replace(/"/g, '&quot;') + "\\" &bull; Searching...</span>";

        setTriggerValue("submitted", {
            id: String(Date.now()) + "_" + Math.floor(Math.random() * 1000000),
            transcript: cleanQuery
        });
    };

    recognition.onerror = (event) => {
        resetBtn();
        if (event.error === 'not-allowed' || event.error === 'permission-denied') {
            status.innerHTML = "<span style='color:#991B1B;'>🚫 Microphone access denied. Allow microphone permission in browser settings.</span>";
        } else if (event.error === 'no-speech') {
            status.innerHTML = "<span style='color:#737780;'>No speech detected. Click mic to retry.</span>";
        } else {
            status.innerHTML = "<span style='color:#991B1B;'>Speech recognition error: " + event.error + "</span>";
        }
    };

    recognition.onend = () => {
        if (!btn.disabled) {
            resetBtn();
        }
    };

    function resetBtn() {
        btn.className = "trucart-mic-btn";
        btn.disabled = isProcessing;
        icon.innerText = "🎤";
        label.innerText = currentTooltip;
    }

    btn.onclick = () => {
        if (btn.disabled) return;
        try {
            recognition.lang = currentLocale;
            recognition.start();
        } catch(err) {
            try { recognition.stop(); } catch(e) {}
        }
    };
}
"""

_voice_component_v2 = st.components.v2.component(
    "trucart_voice_input",
    html=HTML_CONTENT,
    js=JS_CONTENT,
)


def voice_input_widget(
    lang: str = "en",
    voice_locale: str = "en-IN",
    tooltip: str = "Search with voice",
    is_processing: bool = False,
    key: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Renders browser speech recognition custom component using CCv2.
    Returns None or a dict: {"id": str, "transcript": str}
    """
    res = _voice_component_v2(
        key=key,
        data={
            "lang": lang,
            "voice_locale": voice_locale,
            "tooltip": tooltip,
            "is_processing": is_processing,
        },
        on_submitted_change=lambda: None,
    )
    if res is not None:
        if hasattr(res, "submitted") and res.submitted:
            return res.submitted
        if isinstance(res, dict) and "submitted" in res and res["submitted"]:
            return res["submitted"]
    return None
