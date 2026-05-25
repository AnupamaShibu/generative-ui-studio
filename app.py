"""
Generative UI — Streamlit + OpenAI
API key and model are loaded from .env file.
Input bar is pinned to the bottom; textbox clears after each submit.
"""

import streamlit as st
import os
from dotenv import load_dotenv

# ── Load .env (secrets only) ──────────────────────────────────────────────────
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# ── App config ────────────────────────────────────────────────────────────────
MODEL = "gpt-5.4-mini"

if not OPENAI_API_KEY:
    st.error("❌ OPENAI_API_KEY not found. Please set it in your .env file.")
    st.stop()

st.set_page_config(
    page_title="Generative UI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

[data-testid="stSidebar"] { background: #0d0d0d; border-right: 1px solid #1e1e1e; }
[data-testid="stSidebar"] * { color: #e0e0e0 !important; }

/* ── Sticky bottom input bar ── */
[data-testid="stBottom"] {
    background: #f5f4f0 !important;
    border-top: 2px solid #0d0d0d !important;
    padding: 0.8rem 1.2rem !important;
}
[data-testid="stBottom"] > div { background: transparent !important; }

.stApp { background: #f5f4f0; }

/* scrollable content area — leave room for the sticky bar */
.main .block-container {
    padding-bottom: 160px !important;
}

.gen-header {
    font-family: 'Space Mono', monospace;
    font-size: 1.6rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    color: #0d0d0d;
    border-bottom: 2px solid #0d0d0d;
    padding-bottom: 0.5rem;
    margin-bottom: 1.5rem;
}
.gen-header span { color: #ff5c00; }

.component-card {
    background: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: 2px 2px 0px #0d0d0d;
}

.thinking-bar {
    font-family: 'Space Mono', monospace;
    font-size: 0.8rem;
    color: #888;
    background: #fff;
    border: 1px dashed #ccc;
    border-radius: 4px;
    padding: 0.5rem 0.9rem;
    margin-bottom: 1rem;
}

.user-bubble {
    background: #0d0d0d;
    color: #f5f4f0;
    border-radius: 12px 12px 2px 12px;
    padding: 0.7rem 1rem;
    margin: 0.4rem 0 0.4rem auto;
    max-width: 70%;
    font-size: 0.9rem;
}
.upload-badge {
    display: inline-block;
    background: #ff5c00;
    color: #fff;
    border-radius: 4px;
    font-size: 0.7rem;
    font-family: 'Space Mono', monospace;
    padding: 0.1rem 0.4rem;
    margin: 0.15rem;
}

button[kind="primary"] { background: #ff5c00 !important; border: none !important; }

/* ── Sidebar ── */
.sidebar-logo { display:flex; align-items:center; gap:0.75rem; padding:0.6rem 0 1rem 0; }
.logo-icon { font-size:1.8rem; line-height:1; }
.logo-title { font-family:Space Mono,monospace; font-size:1.05rem; font-weight:700; color:#ffffff !important; letter-spacing:-0.02em; line-height:1.2; }
.logo-sub { font-size:0.68rem; color:#ff5c00 !important; font-family:Space Mono,monospace; letter-spacing:0.04em; margin-top:1px; }
.sidebar-section { margin-bottom:1.2rem; padding-top:0.8rem; border-top:1px solid #2a2a2a; }
.section-label { font-family:Space Mono,monospace; font-size:0.62rem; letter-spacing:0.14em; color:#555 !important; margin-bottom:0.6rem; }
.step-item { display:flex; align-items:flex-start; gap:0.6rem; margin-bottom:0.45rem; }
.step-num { font-family:Space Mono,monospace; font-size:0.65rem; color:#ff5c00 !important; font-weight:700; min-width:18px; padding-top:1px; }
.step-text { font-size:0.78rem; color:#bbb !important; line-height:1.4; }
.input-grid { display:flex; flex-wrap:wrap; gap:0.4rem; }
.input-chip { background:#1a1a1a; border:1px solid #2e2e2e; border-radius:4px; padding:0.25rem 0.55rem; font-size:0.72rem; color:#ccc !important; white-space:nowrap; }
</style>
""", unsafe_allow_html=True)

# ── imports ───────────────────────────────────────────────────────────────────
from ui_renderer     import render_components
from llm_client      import stream_ui_json
from input_processor import process_uploads

# ── session state ─────────────────────────────────────────────────────────────
if "history"       not in st.session_state: st.session_state.history       = []
if "last_rendered" not in st.session_state: st.session_state.last_rendered = None
if "prompt_key"    not in st.session_state: st.session_state.prompt_key    = 0  # clears textbox

# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
        <div class="sidebar-logo">
            <span class="logo-icon">⚡</span>
            <div>
                <div class="logo-title">Generative UI</div>
                <div class="logo-sub">Powered by GPT-5.4 mini</div>
            </div>
        </div>
        <div class="sidebar-section">
            <div class="section-label">HOW IT WORKS</div>
            <div class="step-item"><span class="step-num">01</span><span class="step-text">Enter a prompt or upload a file</span></div>
            <div class="step-item"><span class="step-num">02</span><span class="step-text">LLM outputs a structured JSON blueprint</span></div>
            <div class="step-item"><span class="step-num">03</span><span class="step-text">JSON renders as live UI widgets instantly</span></div>
        </div>
        <div class="sidebar-section">
            <div class="section-label">SUPPORTED INPUTS</div>
            <div class="input-grid">
                <div class="input-chip">📄 CSV / TXT</div>
                <div class="input-chip">📊 Excel</div>
                <div class="input-chip">🖼 Images</div>
                <div class="input-chip">📑 PDF</div>
                <div class="input-chip">🔣 JSON</div>
                <div class="input-chip">🐍 Python</div>  
            </div>
        </div>
    """, unsafe_allow_html=True)

    if st.button("🗑  Clear Session", use_container_width=True):
        st.session_state.history       = []
        st.session_state.last_rendered = None
        st.session_state.prompt_key   += 1
        st.rerun()

# ── main scrollable area ───────────────────────────────────────────────────────
st.markdown('<div class="gen-header">Generative <span>UI</span> Studio</div>', unsafe_allow_html=True)

if st.session_state.last_rendered:
    render_components(st.session_state.last_rendered)

# ── sticky bottom input bar ───────────────────────────────────────────────────
with st.container(key="bottom_bar"):
    col_prompt, col_up, col_btn = st.columns([4, 1.2, 1])

    with col_prompt:
        user_prompt = st.text_area(
            "Prompt",
            placeholder='Enter a prompt or upload a file and click Generate UI…',
            height=68,
            label_visibility="collapsed",
            key=f"prompt_{st.session_state.prompt_key}",   # key change = clears box
        )

    with col_up:
        uploaded_files = st.file_uploader(
            "Upload",
            accept_multiple_files=True,
            type=["png", "jpg", "jpeg", "webp", "csv", "txt", "json", "xlsx", "pdf","py"],
            label_visibility="collapsed",
            key=f"uploader_{st.session_state.prompt_key}",
        )

    with col_btn:
        st.markdown("<div style='padding-top:0.3rem'>", unsafe_allow_html=True)
        send = st.button("⚡ Generate UI", type="primary", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

# ── inject bottom CSS via JS after render ─────────────────────────────────────
st.markdown("""
<script>
    // Move the last container into a sticky footer
    window.addEventListener('load', function() {
        const containers = window.parent.document.querySelectorAll('[data-testid="stBottom"]');
        if (containers.length) {
            containers[containers.length - 1].style.position = 'sticky';
            containers[containers.length - 1].style.bottom   = '0';
            containers[containers.length - 1].style.zIndex   = '999';
        }
    });
</script>
""", unsafe_allow_html=True)

# ── on send ───────────────────────────────────────────────────────────────────
if send:
    if not user_prompt and not uploaded_files:
        st.warning("Enter a prompt or upload a file.")
        st.stop()

    extracted_text, image_payloads, upload_labels = process_uploads(uploaded_files or [])

    badge_html = "".join(f'<span class="upload-badge">📎 {l}</span>' for l in upload_labels)
    st.markdown(
        f'<div class="user-bubble">{user_prompt or "(files only)"}{("<br>" + badge_html) if badge_html else ""}</div>',
        unsafe_allow_html=True,
    )

    context_block = ""
    if extracted_text:
        context_block += f"\n\n[ATTACHED FILE CONTENT]\n{extracted_text[:12_000]}"

    full_user_message = (user_prompt or "Analyse the uploaded content.") + context_block

    thinking_ph = st.empty()
    json_ph     = st.empty()
    thinking_ph.markdown('<div class="thinking-bar">⟳ Generating UI blueprint…</div>', unsafe_allow_html=True)

    raw_json  = ""
    token_buf = ""

    for chunk in stream_ui_json(
        api_key=OPENAI_API_KEY,
        model=MODEL,
        user_message=full_user_message,
        image_payloads=image_payloads,
        history=st.session_state.history,
    ):
        raw_json  += chunk
        token_buf += chunk
        if len(token_buf) > 40:
            json_ph.code(raw_json[-600:], language="json")
            token_buf = ""

    thinking_ph.empty()
    json_ph.empty()

    import json, re
    try:
        clean      = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json.strip(), flags=re.MULTILINE)
        ui_spec    = json.loads(clean)
        components = ui_spec.get("components", ui_spec if isinstance(ui_spec, list) else [ui_spec])
    except Exception as e:
        components = [{"type": "error", "message": f"JSON parse error: {e}", "raw": raw_json}]

    st.session_state.last_rendered = components
    st.session_state.history.append({"role": "user",      "content": full_user_message[:2000]})
    st.session_state.history.append({"role": "assistant", "content": raw_json[:4000]})

    # ── Clear textbox by incrementing key, then rerun to show new dashboard ──
    st.session_state.prompt_key += 1
    st.rerun()
