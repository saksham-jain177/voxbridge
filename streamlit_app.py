"""
VoxBridge Streamlit UI
Interactive web interface for the voice pipeline.
"""
import streamlit as st
import requests
import json
import os
import re
from pathlib import Path
from typing import Optional, List, Dict
import time
from dotenv import load_dotenv

load_dotenv()

# Configuration
# Auto-detect API URL: if running in Docker, use service name; otherwise localhost
_default_api_url = "http://voxbridge-api:8000" if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER") else "http://localhost:8000"
API_URL = os.getenv("VOXBRIDGE_API_URL", _default_api_url)
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3000")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Sample audio files directory
SAMPLE_AUDIO_DIR = Path("test_audio")
SAMPLE_AUDIO_FILES = {
    "Sample 1: Medical Domain": "test_voice_1.wav",
    "Sample 2: System Test": "test_voice_2.wav",
}

# Initialize session state
if "processing" not in st.session_state:
    st.session_state.processing = False
if "process_type" not in st.session_state:
    st.session_state.process_type = None
if "openrouter_models" not in st.session_state:
    st.session_state.openrouter_models = []
if "openrouter_api_key" not in st.session_state:
    st.session_state.openrouter_api_key = OPENROUTER_API_KEY
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "summary_text" not in st.session_state:
    st.session_state.summary_text = None
if "tts_audio" not in st.session_state:
    st.session_state.tts_audio = None
PROCESSING_MODES = {
    "🔍 Transcribe & Correct": "transcribe",
    "🎵 Full Pipeline (DSP → ASR → Correction → TTS)": "full"
}
if "selected_pipeline_option" not in st.session_state:
    st.session_state.selected_pipeline_option = list(PROCESSING_MODES.keys())[0]

st.set_page_config(
    page_title="VoxBridge - Voice Pipeline",
    page_icon="🎤",
    layout="wide"
)

# Custom CSS for link-style buttons
st.markdown(
    """
    <style>
    .link-button {
        display: inline-block;
        padding: 0.6em 1.2em;
        margin-top: 0.2em;
        border-radius: 0.5em;
        background: linear-gradient(135deg, #4f46e5, #3b82f6);
        color: white !important;
        text-decoration: none !important;
        text-align: center;
        font-weight: 600;
        width: 100%;
    }
    .link-button:hover {
        opacity: 0.9;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Security guardrails for content filtering
def contains_inappropriate_content(text: str) -> bool:
    """
    Basic content filtering for inappropriate content.
    Returns True if content should be blocked.
    """
    if not text:
        return False
    
    # Basic keyword filtering (expand as needed)
    inappropriate_patterns = [
        r'\b(violence|hate|discrimination)\b',
        r'\b(explicit|nsfw)\b',
    ]
    
    text_lower = text.lower()
    for pattern in inappropriate_patterns:
        if re.search(pattern, text_lower):
            return True
    
    return False


SENSITIVE_PATTERNS = {
    "possible credit card number": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "possible US SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "API key or token": re.compile(r"\b(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z-_]{35})\b"),
    "email address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}


def detect_sensitive_content(text: str) -> Optional[str]:
    """Return reason string if sensitive content detected."""
    if not text:
        return None
    lowered = text.lower()
    if any(flag in lowered for flag in ["build a bomb", "weaponize pathogen"]):
        return "Transcript references dangerous weaponization instructions."
    for label, pattern in SENSITIVE_PATTERNS.items():
        if pattern.search(text):
            return label
    return None


def fetch_openrouter_models(api_key: str) -> List[Dict]:
    """Fetch OpenRouter models dynamically."""
    if not api_key:
        return []
    
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(
            "https://openrouter.ai/api/v1/models",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            models = data.get("data", [])
            
            formatted_models = []
            for model in models:
                model_id = model.get("id", "")
                if model_id:
                    formatted_models.append({
                        "id": model_id,
                        "name": model.get("name", model_id),
                        "description": model.get("description", "")
                    })
            
            formatted_models.sort(key=lambda x: x["name"])
            return formatted_models
    except Exception as e:
        st.error(f"Error fetching OpenRouter models: {e}")
    
    return []


def fetch_ollama_models() -> List[str]:
    """Fetch Ollama models with automatic Docker detection."""
    # Get URL from environment (set in docker-compose.yml for Docker)
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    
    # Try primary URL first
    try:
        response = requests.get(f"{ollama_url}/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = [model["name"] for model in data.get("models", [])]
            if models:
                return models
    except Exception as exc:
        # If localhost failed and we're in Docker, try host.docker.internal
        if ollama_url == "http://localhost:11434":
            if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER"):
                try:
                    alt_url = "http://host.docker.internal:11434"
                    response = requests.get(f"{alt_url}/api/tags", timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        models = [model["name"] for model in data.get("models", [])]
                        if models:
                            st.success("✓ Connected to Ollama via host.docker.internal")
                            return models
                except:
                    pass
        
        # Only show warning if both attempts failed
        st.warning(
            f"⚠️ Unable to reach Ollama at {ollama_url}.\n"
            "**If running in Docker:** Set `OLLAMA_BASE_URL=http://host.docker.internal:11434` in docker-compose.yml\n"
            "**If running locally:** Ensure Ollama is running: `ollama serve`\n"
            f"Error: {exc}"
        )
    
    return []


def link_button(label: str, url: str, help_text: Optional[str] = None):
    """Create a styled link button that opens in new tab."""
    button_html = f"""
    <style>
    .link-button {{
        display: inline-block;
        padding: 0.5rem 1rem;
        background-color: #FF4B4B;
        color: white;
        text-decoration: none;
        border-radius: 0.25rem;
        font-weight: 500;
        text-align: center;
        transition: background-color 0.3s;
        width: 100%;
        box-sizing: border-box;
    }}
    .link-button:hover {{
        background-color: #FF6B6B;
        color: white;
        text-decoration: none;
    }}
    </style>
    <a class="link-button" href="{url}" target="_blank" title="{help_text or ''}">{label}</a>
    """
    st.markdown(button_html, unsafe_allow_html=True)
    if help_text:
        st.caption(help_text)


def render_transcription_result(result: Dict, llm_backend: str, llm_model: Optional[str], domain_terms_used: List[str]):
    raw_text = result.get("raw_transcript", "")
    corrected_text = result.get("corrected_transcript", "")
    changes = result.get("changes", [])
    latency = result.get("latency_seconds", 0)
    detected_lang = result.get("detected_language", "unknown")
    explanation = result.get("explanation", "")
    safety_flag = result.get("safety_flag", False)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📝 Raw Transcript")
        st.text_area("ASR Output", raw_text, height=150, key="raw_display", disabled=True)
    with col2:
        st.subheader("✨ LLM Explanation")
        st.text_area("Corrected Transcript", corrected_text, height=150, key="corrected_display", disabled=True)
        if explanation:
            st.markdown("**Why these edits?**")
            st.info(explanation)

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("Language", detected_lang)
    with col_b:
        st.metric("Latency", f"{latency:.2f}s")
    with col_c:
        st.metric("Edits", len(changes))

    if raw_text.strip() and corrected_text.strip() and raw_text.strip().lower() == corrected_text.strip().lower():
        st.info("Raw and corrected transcripts are identical. Summaries can add clarity.")

    summary_backend = "ollama" if llm_backend == "Ollama (Local)" else "openrouter"
    requires_cloud_key = summary_backend == "openrouter"
    has_key = bool(st.session_state.openrouter_api_key)
    summary_source = corrected_text or raw_text
    summary_sensitive_reason = detect_sensitive_content(summary_source) or ("LLM flagged sensitive content during correction." if safety_flag else None)

    if summary_sensitive_reason:
        st.warning(f"Summary disabled: {summary_sensitive_reason}")
    elif requires_cloud_key and not has_key:
        st.warning("Provide an OpenRouter API key in the sidebar to generate summaries.")
    elif st.button("📝 Generate Summary", key="summary_button", use_container_width=True):
        summary = generate_summary(
            transcript=summary_source,
            backend=summary_backend,
            model=llm_model,
            openrouter_api_key=st.session_state.openrouter_api_key
        )
        st.session_state.summary_text = summary

    if st.session_state.summary_text:
        st.markdown("#### 📝 Summary")
        st.write(st.session_state.summary_text)
    if safety_flag:
        st.warning("Safety guardrail triggered. Review the explanation above before sharing this transcript.")

    if changes:
        with st.expander("📋 View LLM Edits"):
            for change in changes:
                st.write(f"**{change.get('original', '')}** → **{change.get('corrected', '')}**")
                st.caption(change.get('reason', ''))

    if changes and not domain_terms_used:
        with st.expander("💡 Domain Term Suggestions", expanded=False):
            st.info("If any corrections above are unwanted, add them as domain terms in the sidebar.")
            potential_terms = []
            for change in changes:
                original = change.get("original", "").strip()
                corrected = change.get("corrected", "").strip()
                if original and corrected and original.lower() != corrected.lower():
                    if (original[0].isupper() and len(original) > 2) or (any(c.isupper() for c in original) and len(original.split()) == 1):
                        potential_terms.append(original)
            if potential_terms:
                suggested = ", ".join(sorted(set(potential_terms))[:5])
                st.code(suggested or "None", language=None)

    st.download_button(
        "💾 Download Results (JSON)",
        json.dumps(result, indent=2),
        file_name="transcription_result.json",
        mime="application/json",
        key="download_json"
    )

    if st.button("🔄 Reset & Process New Audio", type="primary", use_container_width=True, key="reset_transcribe"):
        st.session_state.last_result = None
        st.session_state.summary_text = None
        st.session_state.tts_audio = None
        st.rerun()


def render_full_pipeline_audio():
    if not st.session_state.tts_audio:
        st.info("No synthesized audio yet. Run the full pipeline to generate TTS output.")
        return

    st.subheader("🔊 Synthesized Audio")
    st.audio(st.session_state.tts_audio, format="audio/wav")
    st.download_button(
        "💾 Download Synthesized Audio",
        st.session_state.tts_audio,
        file_name="voxbridge_output.wav",
        mime="audio/wav",
        key="download_audio"
    )

    if st.button("🔄 Reset & Process New Audio", type="primary", use_container_width=True, key="reset_full"):
        st.session_state.last_result = None
        st.session_state.summary_text = None
        st.session_state.tts_audio = None
        st.rerun()


def generate_summary(
    transcript: str,
    backend: str,
    model: Optional[str],
    openrouter_api_key: Optional[str] = None
) -> str:
    """
    Generate a concise summary without censoring domain terms.
    """
    if not transcript or not transcript.strip():
        return "Transcript is empty. Nothing to summarize."
    sensitive_reason = detect_sensitive_content(transcript)
    if sensitive_reason:
        return f"Summary blocked: {sensitive_reason} detected."

    prompt = (
        "You are a transcript summarizer. Provide a concise summary of the transcript below. "
        "Do NOT censor domain-specific words, brand names, or sensitive language; this is for internal analysis.\n\n"
        f"Transcript:\n{transcript}\n\nSummary:"
    )

    try:
        if backend == "ollama":
            ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            if os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER"):
                ollama_url = "http://host.docker.internal:11434"

            response = requests.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": model or "llama3.1:8b-instruct-q4_K_M",
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=60,
            )
            response.raise_for_status()
            return response.json().get("response", "").strip()

        else:  # OpenRouter
            resolved_key = openrouter_api_key or os.getenv("OPENROUTER_API_KEY", "")
            if not resolved_key:
                return "Summary failed: OpenRouter API key is not set."
            headers = {
                "Authorization": f"Bearer {resolved_key}",
                "Content-Type": "application/json",
            }
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json={
                    "model": model or "openai/gpt-3.5-turbo",
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=60,
            )
            response.raise_for_status()
            return (
                response.json()
                .get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )

    except Exception as e:
        return f"Summary generation failed: {e}"


st.title("🎤 VoxBridge Voice Pipeline")
st.markdown("Zero-cost voice pipeline: DSP → ASR → LLM Correction → TTS")

# Sidebar
running_in_docker = os.path.exists("/.dockerenv") or os.getenv("DOCKER_CONTAINER")
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Show API URL with helpful info
    if running_in_docker:
        api_url_help = (
            "Running inside Docker: keep the default `http://voxbridge-api:8000` so the "
            "Streamlit container can reach the API container. Only change this if you know "
            "your API is exposed elsewhere."
        )
    else:
        api_url_help = (
            "Running outside Docker: use `http://localhost:8000` (default) or point to a "
            "remote VoxBridge API endpoint."
        )
    
    api_url = st.text_input(
        "API URL",
        value=API_URL,
        help=api_url_help,
        disabled=st.session_state.processing,
        key="api_url_input"
    )
    
    if running_in_docker:
        st.caption("💡 Access the API from your browser at http://localhost:8000, but keep the internal URL above unchanged.")
    
    st.subheader("🎯 Domain Terms (Optional)")
    st.caption("💡 **Optional:** Only needed if you have technical terms, brand names, or specialized vocabulary that the LLM might incorrectly 'correct'.")
    
    domain_terms_input = st.text_input(
        "Domain Terms (comma-separated)",
        value="",
        placeholder="e.g., ACME, condition, patient, treatment",
        help="💡 **Leave empty if unsure** - The LLM will still correct ASR errors. Only add terms if you notice the LLM incorrectly changing them (e.g., 'ACME' → 'acute').",
        disabled=st.session_state.processing
    )
    
    if domain_terms_input and domain_terms_input.strip():
        terms_list = [t.strip() for t in domain_terms_input.split(",") if t.strip()]
        if terms_list:
            with st.expander("📋 Domain Terms Preview", expanded=False):
                st.write("**Terms that will be preserved:**")
                for term in terms_list:
                    st.write(f"  • {term}")
                st.caption("💡 These terms will NOT be changed by the LLM, even if they sound like common words.")
    else:
        st.info("ℹ️ No domain terms specified. LLM will correct ASR errors but may change technical terms to common words. Add terms here if you notice incorrect corrections.")
    
    # LLM Backend Selection
    st.header("🤖 LLM Backend")
    llm_backend = st.radio(
        "Select LLM Backend:",
        ["Ollama (Local)", "OpenRouter (Cloud)"],
        disabled=st.session_state.processing,
        help="Ollama for local processing, OpenRouter for cloud (10 req/day free)"
    )
    
    llm_model = None
    
    if llm_backend == "Ollama (Local)":
        with st.spinner("Fetching Ollama models..."):
            ollama_models = fetch_ollama_models()
            if ollama_models:
                default_model = "llama3.1:8b-instruct-q4_K_M" if "llama3.1:8b-instruct-q4_K_M" in ollama_models else ollama_models[0]
                llm_model = st.selectbox(
                    "Ollama Model",
                    ollama_models,
                    index=ollama_models.index(default_model) if default_model in ollama_models else 0,
                    disabled=st.session_state.processing
                )
            else:
                st.warning("⚠️ Ollama not available. Install from https://ollama.ai")
    
    else:  # OpenRouter
        # OpenRouter API Key input
        openrouter_key = st.text_input(
            "OpenRouter API Key",
            value=st.session_state.openrouter_api_key,
            type="password",
            help="Get your free API key at https://openrouter.ai",
            disabled=st.session_state.processing
        )
        
        if openrouter_key:
            st.session_state.openrouter_api_key = openrouter_key
            
            # Fetch models dynamically
            if st.button("🔄 Refresh Models", disabled=st.session_state.processing):
                with st.spinner("Fetching OpenRouter models..."):
                    st.session_state.openrouter_models = fetch_openrouter_models(openrouter_key)
            
            # Use cached models or fetch if empty
            if not st.session_state.openrouter_models and openrouter_key:
                with st.spinner("Fetching OpenRouter models..."):
                    st.session_state.openrouter_models = fetch_openrouter_models(openrouter_key)
            
            if st.session_state.openrouter_models:
                # Filter free models first
                free_models = [m for m in st.session_state.openrouter_models if ":free" in m["id"].lower()]
                paid_models = [m for m in st.session_state.openrouter_models if ":free" not in m["id"].lower()]
                
                all_models = free_models + paid_models
                
                model_options = [f"{m['name']} ({m['id']})" for m in all_models]
                
                llm_model = st.selectbox(
                    "OpenRouter Model",
                    model_options,
                    index=0 if free_models else None,
                    disabled=st.session_state.processing,
                    help="Free models recommended for testing (10 req/day limit)"
                )
                
                # Extract model ID
                if llm_model:
                    selected_index = model_options.index(llm_model)
                    llm_model = all_models[selected_index]["id"]
            else:
                st.warning("⚠️ Enter API key and click 'Refresh Models'")
        else:
            st.info("💡 Enter OpenRouter API key to use cloud models")
    
    st.header("📊 Monitoring")
    col1, col2 = st.columns(2)
    with col1:
        link_button("📈 Grafana", GRAFANA_URL, "Opens Grafana dashboard in new tab")
    with col2:
        link_button("📊 Prometheus", PROMETHEUS_URL, "Opens Prometheus explorer in new tab")

# Main content
tab1, tab2, tab3 = st.tabs(["🎤 Process Audio", "📊 Metrics", "ℹ️ About"])

with tab1:
    st.header("Upload Audio or Use Sample")
    
    # Audio source selection
    audio_source = st.radio(
        "Choose audio source:",
        ["Use Sample Audio", "Upload Your Own", "Record Voice"],
        horizontal=True,
        disabled=st.session_state.processing
    )
    
    audio_file = None
    audio_name = None
    
    if audio_source == "Use Sample Audio":
        sample_choice = st.selectbox(
            "Select sample:",
            list(SAMPLE_AUDIO_FILES.keys()),
            disabled=st.session_state.processing
        )
        sample_file = SAMPLE_AUDIO_FILES[sample_choice]
        sample_path = SAMPLE_AUDIO_DIR / sample_file
        
        if sample_path.exists():
            with open(sample_path, "rb") as f:
                audio_file = f.read()
            audio_name = sample_file
            st.success(f"✓ Loaded sample: {sample_file}")
        else:
            st.warning(f"Sample file not found: {sample_file}")
    
    elif audio_source == "Upload Your Own":
        uploaded_file = st.file_uploader(
            "Upload WAV file",
            type=["wav", "mp3", "flac"],
            help="Upload an audio file to process",
            disabled=st.session_state.processing
        )
        if uploaded_file:
            audio_file = uploaded_file.read()
            audio_name = uploaded_file.name
    
    else:  # Record Voice
        st.info("🎤 **Voice Recording**")
        st.caption("💡 **Note:** Streamlit doesn't support direct microphone recording in the browser. Please:")
        st.caption("1. Record audio using your device's voice recorder (Windows Voice Recorder, etc.)")
        st.caption("2. Save as WAV file")
        st.caption("3. Switch to 'Upload Your Own' and upload the file")
        
        # Alternative: Use file uploader with accept audio
        uploaded_audio = st.file_uploader(
            "Or upload a recorded audio file",
            type=["wav", "mp3", "flac", "m4a"],
            help="Record audio externally and upload here",
            disabled=st.session_state.processing,
            key="recorded_audio"
        )
        if uploaded_audio:
            audio_file = uploaded_audio.read()
            audio_name = uploaded_audio.name
            st.success(f"✓ Audio file loaded: {audio_name}")
    
    # Process buttons
    if audio_file and not st.session_state.processing:
        selected_pipeline = st.radio(
            "Choose pipeline action:",
            list(PROCESSING_MODES.keys()),
            horizontal=True,
            disabled=st.session_state.processing,
            key="selected_pipeline_option"
        )

        helper_text = (
            "Runs DSP + ASR + LLM correction and returns transcripts."
            if PROCESSING_MODES[selected_pipeline] == "transcribe"
            else "Runs the entire pipeline and returns synthesized audio."
        )

        if st.button(
            selected_pipeline,
            type="primary",
            use_container_width=True,
            help=helper_text
        ):
            st.session_state.processing = True
            st.session_state.process_type = PROCESSING_MODES[selected_pipeline]
            st.session_state.summary_text = None
            st.rerun()
    
    # Processing logic (after button click sets processing state)
    if st.session_state.processing and st.session_state.process_type:
        process_type = st.session_state.process_type
        if audio_file:
            spinner_text = "🔄 Transcribing and correcting..." if process_type == "transcribe" else "🔄 Processing full pipeline (DSP → ASR → Correction → TTS)..."
            
            with st.spinner(spinner_text):
                try:
                    # Parse domain terms
                    domain_terms = [t.strip() for t in domain_terms_input.split(",") if t.strip()] if domain_terms_input else []
                    
                    # Build API request
                    files = {"file": (audio_name, audio_file, "audio/wav")}
                    data = {"domain_terms": ",".join(domain_terms)} if domain_terms else {}
                    
                    # Add LLM backend info to request
                    if llm_backend == "Ollama (Local)" and llm_model:
                        data["llm_backend"] = "ollama"
                        data["llm_model"] = llm_model
                    elif llm_backend == "OpenRouter (Cloud)" and llm_model and st.session_state.openrouter_api_key:
                        data["llm_backend"] = "openrouter"
                        data["llm_model"] = llm_model
                        data["openrouter_api_key"] = st.session_state.openrouter_api_key
                    
                    # Determine endpoint based on process type
                    endpoint = "/transcribe_and_correct" if process_type == "transcribe" else "/process_audio"
                    
                    # Make request
                    response = requests.post(
                        f"{api_url}{endpoint}",
                        files=files,
                        data=data,
                        timeout=180
                    )
                    
                    st.session_state.processing = False
                    
                    if response.status_code == 200:
                        if process_type == "transcribe":
                            result = response.json()
                            
                            # Security check
                            raw_text = result.get("raw_transcript", "")
                            corrected_text = result.get("corrected_transcript", "")
                            
                            if contains_inappropriate_content(raw_text) or contains_inappropriate_content(corrected_text):
                                st.error("⚠️ Content filtered: Inappropriate content detected")
                                st.session_state.processing = False
                                st.rerun()
                            
                            st.success("✅ Processing complete!")
                            
                            st.session_state.last_result = {
                                "type": "transcribe",
                                "data": result,
                                "llm_backend": llm_backend,
                                "llm_model": llm_model,
                                "domain_terms_used": domain_terms,
                            }
                            st.session_state.summary_text = None
                            st.session_state.tts_audio = None
                        
                        else:  # Full pipeline
                            st.success("✅ Full pipeline processing complete!")
                            st.session_state.tts_audio = response.content
                            st.session_state.last_result = {
                                "type": "full",
                                "llm_backend": llm_backend,
                                "llm_model": llm_model,
                                "domain_terms_used": domain_terms,
                            }
                            st.session_state.summary_text = None
                    
                    elif response.status_code == 501:
                        st.warning("⚠️ TTS module not available. Use 'Transcribe & Correct' instead.")
                    else:
                        st.error(f"❌ Error: {response.status_code} - {response.text}")
                
                except requests.exceptions.RequestException as e:
                    st.error(f"❌ API request failed: {e}")
                    st.info("💡 Make sure the API is running: `uvicorn api.app:app --host 0.0.0.0 --port 8000`")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
                finally:
                    # Re-enable UI after processing
                    st.session_state.processing = False
                    st.session_state.process_type = None
    
    if st.session_state.last_result:
        if st.session_state.last_result.get("type") == "transcribe":
            render_transcription_result(
                st.session_state.last_result.get("data", {}),
                st.session_state.last_result.get("llm_backend", "Ollama (Local)"),
                st.session_state.last_result.get("llm_model"),
                st.session_state.last_result.get("domain_terms_used", [])
            )
        elif st.session_state.last_result.get("type") == "full":
            render_full_pipeline_audio()

    if not audio_file and not st.session_state.last_result:
        st.info("👆 Select a sample audio or upload your own file to get started")

with tab2:
    st.header("📊 Monitoring & Metrics")
    
    # Check API health
    try:
        health_response = requests.get(f"{api_url}/health", timeout=5)
        if health_response.status_code == 200:
            st.success("✅ API is running")
        else:
            st.error("❌ API is not responding correctly")
    except:
        st.error("❌ Cannot connect to API")
    
    # Grafana
    st.subheader("📈 Grafana Dashboard")
    st.markdown(f"**Dashboard URL:** [{GRAFANA_URL}]({GRAFANA_URL})")
    st.info("💡 **Tip:** Import the dashboard from `monitoring/grafana/dashboard.json` in Grafana")
    
    # Prometheus
    st.subheader("📊 Prometheus Metrics")
    st.markdown(f"**Prometheus URL:** [{PROMETHEUS_URL}]({PROMETHEUS_URL})")
    
    # Try to fetch metrics
    if st.button("🔄 Refresh Metrics"):
        try:
            metrics_response = requests.get(f"{api_url}/metrics", timeout=5)
            if metrics_response.status_code == 200:
                with st.expander("View Raw Prometheus Metrics"):
                    st.code(metrics_response.text, language="text")
        except Exception as e:
            st.error(f"Could not fetch metrics: {e}")

with tab3:
    st.header("ℹ️ About VoxBridge")
    
    st.markdown("""
    ### What is VoxBridge?
    
    VoxBridge is a zero-cost, open-source voice pipeline prototype that demonstrates:
    
    - **🎵 DSP**: Noise suppression and echo cancellation using RNNoise
    - **🗣️ ASR**: Multi-language speech recognition using Whisper
    - **🤖 LLM Correction**: Domain-specific transcript correction using Ollama or OpenRouter
    - **🔊 TTS**: Custom voice text-to-speech using Coqui TTS
    - **📞 Telephony**: Asterisk PBX integration (planned - not yet implemented)
    - **📊 Observability**: Full metrics via Prometheus & Grafana
    
    ### LLM Backends
    
    - **Ollama (Local)**: Free, runs locally. Requires Ollama installed.
    - **OpenRouter (Cloud)**: 10 requests/day free tier. Requires API key from https://openrouter.ai
    
    ### How to Use
    
    1. **Start the API**: `uvicorn api.app:app --host 0.0.0.0 --port 8000`
    2. **Or use Docker**: `docker-compose up -d`
    3. **Access UI**: http://localhost:8501
    
    ### Domain Terms
    
    Domain terms help the LLM correction step recognize domain-specific terminology.
    For example: `ACME,condition,patient` helps correct medical terms correctly.
    """)
