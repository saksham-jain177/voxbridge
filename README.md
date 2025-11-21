# VoxBridge

VoxBridge is a reference voice pipeline that keeps the full stack local: clean the audio, run ASR, fix
domain-specific terms, synthesize speech again, and monitor every stage. The system is intentionally
modular so each block (DSP/ASR/LLM/TTS) can be swapped without rewriting the API surface.

## Capabilities

- Telephony input (Asterisk PBX or file uploads) with optional DSP preprocessing (RNNoise).
- Multilingual speech recognition via Whisper with language detection hooks.
- Transcript correction through Ollama (local) or OpenRouter (cloud) models.
- Text-to-speech through Coqui TTS with automatic fallback to lighter engines.
- Prometheus/Grafana metrics for latency, accuracy, and per-stage timing.

## Architecture

```
Softphone / File → Asterisk (SIP) → DSP → ASR → LLM Correction → TTS → Output Audio
                                               ↘ metrics → Prometheus → Grafana
```

All stages execute inside `api/app.py`. DSP/ASR/LLM/TTS live in their respective modules and are
imported dynamically, so missing dependencies degrade gracefully.

## Quick Start

1. Create a Python environment and install deps:
   ```bash
   python -m venv venv && source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. (Optional) Run health checks & sample generation:
   ```bash
   python scripts/quick_test.py
   python scripts/create_test_audio.py
   ```
3. Start the stack: `docker compose up -d` (API @ 8000, Streamlit @ 8501, Prometheus @ 9090, Grafana @ 3000).
   - Manual alternative: run `uvicorn api.app:app`, `streamlit run streamlit_app.py`, and `docker compose up -d prometheus grafana`.
4. Open the UI at http://localhost:8501, upload audio, pick a pipeline action, and inspect results in Grafana.

## Telephony / Asterisk

`asterisk/` contains a sample dialplan (`extensions.conf`) and helper script (`agi_bridge.py`).

1. Install Asterisk locally and configure a SIP extension (e.g., 100).
2. Point the extension’s AGI/REST call to `http://localhost:8000/process_audio`.
3. Use a softphone such as Zoiper or Linphone to dial the extension. The call audio is sent through the
   VoxBridge pipeline and the synthesized audio is played back into the call.

You can swap Asterisk for cloud telephony (Twilio, etc.) by hitting the same REST endpoints.

## Observability

- Prometheus target: `http://localhost:8000/metrics`
- Grafana dashboard: `monitoring/grafana/dashboard.json`
- Metrics exported: request counts, latency histograms, per-stage timings, WER/SNR placeholders.

## Project Layout

```
api/          FastAPI app + metrics registry
asr/          Whisper + language detection helpers
asterisk/     Dialplan samples and AGI bridge
correction/   LLM correction adapters
dsp/          Noise suppression utilities
tts/          Coqui + fallback TTS implementations
monitoring/   Prometheus & Grafana configuration
scripts/      Utility scripts (quick test, sample audio)
streamlit_app.py  Self-serve UI
```

## Next Steps

- Swap model backends (e.g., Whisper size, Hugging Face ASR, different LLMs) by editing the respective
  module and updating environment variables.
- Introduce queuing/background workers if telephony concurrency is required.
- Extend Prometheus metrics with WER/SNR calculations once reference transcripts are supplied.

## License

MIT License. Contributions are welcome.
