# VoxBridge – Voice-Pipeline Prototype  
A zero-cost, open-source voice-pipeline meant to showcase: noise-suppression & echo cancellation, multi-language ASR, domain-specific transcript correction, custom-voice TTS, telephony integration, and full observability.  

## 🧭 What this project does  
This prototype glues together the following capabilities:  
- Accepts live **telephony input** (via a local Asterisk PBX + soft-phone) or uploaded audio file.  
- Applies **audio DSP** (noise suppression, echo cancellation) for cleaner audio.  
- Performs **multi-language ASR** (e.g., English / Hindi / Spanish) using open-source models.  
- Performs a **domain-specific transcript correction** step using a locally-hosted LLM (e.g., via Ollama or Hugging Face).  
- Generates **custom-voice TTS** (via e.g., Coqui TTS) in the same or multiple languages.  
- Returns audio output either into the telephony loop or as a downloadable file.  
- Exposes **metrics** (latency, throughput, error rates, model inference times) via Prometheus & displays in Grafana.  


## 🏗 Architecture Overview  
    
    Audio Source (Softphone / File)
    ↓
    Asterisk PBX (SIP) → AGI / REST hook
    ↓
    DSP Module (Noise suppression + Echo cancel)
    ↓
    ASR Module (multi-language) → Transcript
    ↓
    Language Detection (branching if needed)
    ↓
    LLM Post-Correction Module (domain adaptation)
    ↓
    TTS Module (custom voice) → Output Audio
    ↓
    Return to Asterisk / File Download

Additionally:  
- Metrics export at each stage (latency, model inference time, errors) → scraped by Prometheus → visualised in Grafana.  
- Configuration allowing alternative back-ends (e.g., swapped ASR model or cloud telephony) if scaled later.  

## 🧰 Tech Stack & Alternatives  
- **ASR**: Whisper (via `whisper.cpp` or `openai/whisper` locally) or VOSK / Wav2Vec2 (Hugging Face).  
- **LLM post-correction**: Ollama (local), or Hugging Face small Llama-style model.  
- **TTS / custom voice**: Coqui TTS (voice cloning recipe).  
- **DSP**: RNNoise + optional WebRTC-AEC.  
- **Telephony**: Asterisk (local). Example soft-phone: Zoiper / Linphone. Alternative: Twilio (cloud) if you want to mention.  
- **Backend API**: FastAPI + Uvicorn (Python).  
- **Metrics**: `prometheus_client` (Python) → Prometheus + Grafana (Docker Compose).  
- **Containerisation / orchestration**: Docker / Docker-Compose optional but recommended for consistency.  

## 🚀 Quick Start Checklist

1. **Sanity check the environment**
   ```bash
   python scripts/quick_test.py
   ```
   This script verifies Python deps, running services (API / Prometheus / Grafana) and ensures Ollama + models are reachable.

2. **Generate sample audio (or record your own)**
   ```bash
   python scripts/create_test_audio.py
   ```
   The script drops `test_voice_*.wav` and matching reference transcripts under `test_audio/`.

3. **Start the monitoring stack (one time)**
   ```bash
   docker-compose up -d prometheus grafana
   ```
   Grafana: http://localhost:3000 (admin / admin). Prometheus: http://localhost:9090.

4. **Launch services (choose one):**
   
   **Option A: Docker Compose (recommended - everything containerized)**
   ```bash
   docker-compose up -d
   ```
   This starts: API (localhost:8000), Streamlit UI (localhost:8501), Prometheus (9090), Grafana (3000).  
   > 🔎 Note: Service names like `voxbridge-api` are only resolvable *inside* the Docker network. When using your browser or curl from the host, always use `http://localhost:<port>`.
   
   **Option B: Manual**
   ```bash
   # Terminal 1: API
   uvicorn api.app:app --host 0.0.0.0 --port 8000
   # Terminal 2: Monitoring (if not using docker-compose for full stack)
   docker-compose up -d prometheus grafana
   # Terminal 3: Streamlit UI
   streamlit run streamlit_app.py
   ```

5. **Open Streamlit UI:** http://localhost:8501
   - Upload audio or use sample files
   - View transcripts and metrics
   - Access Grafana/Prometheus links

6. **Follow the detailed walkthrough**
   - **[TESTING_GUIDE.md](TESTING_GUIDE.md)** covers every step (audio prep, curl commands, Grafana import, troubleshooting).

## 🚀 How to Run the MVP  
1. Clone this repository.  
   ```bash
   git clone https://github.com/your-org/voxbridge.git
   cd voxbridge

2. Install prerequisites (Python, docker, Asterisk, models etc).
   ```bash    
    pip install -r requirements.txt

3. Start metrics stack (optional but recommended).
   ```bash
   docker-compose up -d prometheus grafana

4. Configure and start Asterisk PBX locally (see asterisk/README.md). Define extension (e.g., 100) which calls AGI or REST to http://localhost:8000/process_audio.

5. Run the FastAPI server (see quick-start step 4).

6. Use your soft-phone to call the configured extension (100), or send curl requests as below:
   ```bash
   # Health
   curl http://localhost:8000/health

   # Transcribe + correct. domain_terms is optional and helps the LLM bias toward jargon.
   curl -X POST \
        -F "file=@test_audio/test_voice_1.wav" \
        -F "domain_terms=ACME,condition" \
        http://localhost:8000/transcribe_and_correct

   # Full pipeline (returns synthesized WAV)
   curl -X POST \
        -F "file=@test_audio/test_voice_1.wav" \
        -F "domain_terms=ACME,condition" \
        http://localhost:8000/process_audio \
        -o test_audio/output.wav
   ```

7. Open Grafana (http://localhost:3000) → “+” → **Import** → select `monitoring/grafana/dashboard.json`, pick the `Prometheus` datasource and you should immediately see request, latency, stage timing, WER and SNR panels update. Use Prometheus targets page to confirm `voxbridge-api` is **UP**.

> 📘 `domain_terms` is a comma-separated list (no spaces needed) of phrases you want the correction model to treat as authoritative (product names, drug names, acronyms, etc.). Leave it blank if you do not need custom vocab.

📦 Directory Structure (high-level)

    ├── asterisk/
    │   ├── extensions.conf
    │   └── agi_bridge.py
    ├── dsp/
    │   ├── rnnoise_proc.py
    │   └── before_after_examples/
    ├── asr/
    │   ├── whisper_wrapper.py
    │   └── language_detection.py
    ├── correction/
    │   ├── llm_corrector.py
    │   └── test_data/
    ├── tts/
    │   ├── coqui_train.sh
    │   └── synthesize.py
    ├── api/
    │   ├── app.py
    │   └── metrics.py
    ├── monitoring/
    │   ├── prometheus.yml
    │   └── grafana/dashboard.json
    ├── README.md
    └── docker-compose.yml

## 🔧 Where to go next?

- **CLI today, UI tomorrow:** the fastest path is curl / PowerShell (`scripts/test_api.ps1`). For a lightweight UI, add a small FastAPI/Streamlit/Next.js front-end that lets users upload WAVs, choose a `domain_terms` preset, and play the synthesized reply directly in the browser.
- **Model flexibility:** swap Whisper size via `model_name` arguments, point `LLM_MODEL` env var to a different Ollama model, or fall back to VOSK / Transformers depending on hardware.
- **Queueing & background jobs:** wrap pipeline invocation with Celery/RQ if you need to handle concurrent telephony calls or long-running DSP jobs.
- **Telemetry:** current dashboard tracks latency, WER and SNR. Extend Prometheus with per-language labels, pipeline success/error ratios, and Alertmanager rules for SLA breaches.
- **Data retention:** store transcripts + audio blobs under `storage/` or external object store, then surface them in Grafana or a simple admin UI for audits.

## 📋 Evaluation & Demo Notes

- Choose a short **noisy audio sample** with **domain-specific terminology**.  
- Capture the following outputs for evaluation:  
  1. **Raw transcript** (ASR output before correction)  
  2. **Corrected transcript** (after LLM domain correction)  
  3. **Synthesized custom voice audio** (from TTS)  
  4. **Metrics screenshot** (from Prometheus/Grafana dashboard)  

- Include **spectrograms (before vs after DSP)** to visualize noise suppression results.  
- Compute simple **WER (Word Error Rate)** before and after LLM correction to quantify improvement.  
- Provide a concise **“How to Demo” script**:  
  - Initiate a soft-phone call or upload a file  
  - Speak a predefined phrase containing domain terms  
  - Observe: DSP → ASR → LLM correction → TTS → playback  
  - Display Grafana metrics panel for latency and accuracy  

---

## 🌐 Hosting & Deployment

### Grafana/Prometheus Hosting Options

**Free Options:**
- **Grafana Cloud (Free Tier):** 10,000 metrics, 50GB logs, 14-day retention
  - Sign up at https://grafana.com/auth/sign-up/create-user
  - Replace local Prometheus with Grafana Cloud endpoint
  - Update `monitoring/prometheus.yml` to use remote_write
- **Self-hosted:** Deploy docker-compose stack to cloud (Railway, Render, Fly.io)
  - Expose Grafana port publicly (use authentication!)
  - Or embed Grafana iframe in Streamlit UI (requires public access)

**For Production:**
- Use Grafana Cloud for managed metrics
- Or deploy self-hosted Prometheus + Grafana with proper auth
- Embed Grafana dashboards in your UI using iframe (requires public Grafana URL)

### Streamlit Cloud Hosting (Free)

Deploy Streamlit UI to Streamlit Cloud:
1. Push code to GitHub
2. Connect repo at https://share.streamlit.io
3. Set environment variables:
   - `VOXBRIDGE_API_URL`: Your deployed API URL
   - `GRAFANA_URL`: Your Grafana URL (if public)
   - `PROMETHEUS_URL`: Your Prometheus URL (if public)

## 🎯 Alternatives & Scaling Notes

- **Telephony:** Replace local Asterisk with **Twilio** for cloud-based telephony integration *(note: adds minor cost)*.  
- **ASR:** Replace **local Whisper** with **commercial APIs** (e.g., Deepgram, AssemblyAI) for improved accuracy.  
- **LLM:** Use **Hugging Face Inference API** or a **cloud-hosted backend** if local resources are insufficient.  
- **TTS:** Substitute **Coqui TTS** with **Google, AWS, or Azure TTS** for faster, multi-voice options.  
- **Metrics:** Integrate **Prometheus Alertmanager** for alerts and **ELK (Elasticsearch + Logstash + Kibana)** for richer log analysis in production setups.  

---

## 📄 License

**MIT License** — free for personal and commercial use.  
Contributions, forks, and extensions are welcome.  
