# VoxBridge Complete Testing Guide

This guide walks you through testing every component of VoxBridge step-by-step.

## Prerequisites Checklist

Before testing, ensure you have:

- [ ] Python 3.10+ installed
- [ ] Docker and Docker Compose installed
- [ ] Git repository cloned
- [ ] Virtual environment created (optional but recommended)

## Step 1: Install Python Dependencies

```bash
# Navigate to project directory
cd F:\Projects\voxbridge

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Windows CMD:
venv\Scripts\activate.bat

# Install all dependencies
pip install -r requirements.txt
```

**Verify installation:**
```bash
python -c "import fastapi, whisper, prometheus_client; print('Dependencies OK')"
```

## Step 2: Start Monitoring Stack

Since you've already pulled Prometheus and Grafana images, start them:

```bash
# Start Prometheus and Grafana
docker-compose up -d prometheus grafana

# Verify they're running
docker ps
# You should see voxbridge-prometheus and voxbridge-grafana containers

# Check Prometheus is accessible
# Open browser: http://localhost:9090

# Check Grafana is accessible
# Open browser: http://localhost:3000
# Default login: admin / admin (you'll be prompted to change password)
```

**Wait 30 seconds** for services to fully start, then verify:
- Prometheus: http://localhost:9090/targets (should show voxbridge-api as DOWN - that's OK, API isn't running yet)
- Grafana: http://localhost:3000 (login and you should see the dashboard)

## Step 3: Get or Create Test Audio File

### Option A: Record Your Own Voice (Recommended for Testing)

1. **Open Windows Voice Recorder:**
   - Press `Win + S` and search for "Voice Recorder"
   - Or open: `C:\Windows\System32\SoundRecorder.exe`

2. **Record a test phrase:**
   - Click the record button (red circle)
   - Say clearly: **"The patient has an ACME condition and needs treatment"**
   - Speak slowly and clearly
   - Click stop after 5-10 seconds
   - Save the recording

3. **Convert to WAV format (if needed):**
   - Windows Voice Recorder saves as `.m4a` by default
   - You need `.wav` format
   - Use online converter: https://cloudconvert.com/m4a-to-wav
   - Or use FFmpeg (if installed): `ffmpeg -i recording.m4a recording.wav`

4. **Save to project directory:**
   ```bash
   # Create test directory
   mkdir test_audio
   
   # Copy your recording here
   # Name it: test_audio.wav
   ```

### Option B: Download Sample Audio

1. **Download a sample WAV file:**
   ```bash
   # Create test directory
   mkdir test_audio
   
   # Option 1: Use curl to download a test file
   # (You'll need to find a public WAV file or use the one below)
   ```

2. **Create a simple test WAV using Python:**
   ```bash
   # Create a test script
   python -c "
   import numpy as np
   import soundfile as sf
   
   # Generate 3 seconds of test tone
   sample_rate = 16000
   duration = 3
   t = np.linspace(0, duration, sample_rate * duration)
   # Simple sine wave
   audio = 0.3 * np.sin(2 * np.pi * 440 * t)
   
   sf.write('test_audio/test_tone.wav', audio, sample_rate)
   print('Test audio created: test_audio/test_tone.wav')
   "
   ```

### Option C: Use Text-to-Speech to Generate Test Audio

```bash
# Install pyttsx3 for system TTS
pip install pyttsx3

# Create test audio
python -c "
import pyttsx3
import os

os.makedirs('test_audio', exist_ok=True)

engine = pyttsx3.init()
engine.setProperty('rate', 150)  # Slower speech
engine.save_to_file('The patient has an ACME condition and needs treatment', 'test_audio/test_voice.wav')
engine.runAndWait()
print('Test audio created: test_audio/test_voice.wav')
"
```

**Verify your test file exists:**
```bash
# Check file exists
dir test_audio
# or
ls test_audio
```

## Step 4: Start the VoxBridge API

```bash
# Make sure you're in the project directory
cd F:\Projects\voxbridge

# Activate virtual environment if not already active
.\venv\Scripts\Activate.ps1

# Start the API server
uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload
```

**You should see output like:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
🚀 VoxBridge API starting up...
INFO:     Application startup complete.
```

**Keep this terminal window open!** The API needs to keep running.

## Step 5: Verify API is Running

Open a **new terminal window** (keep API running in the first one):

```bash
# Test health endpoint
curl http://localhost:8000/health

# Or use PowerShell
Invoke-WebRequest -Uri http://localhost:8000/health

# Test root endpoint
curl http://localhost:8000/

# Test metrics endpoint
curl http://localhost:8000/metrics
```

**Expected responses:**
- `/health` should return: `{"status":"healthy"}`
- `/` should return API information
- `/metrics` should return Prometheus metrics (lots of text)

## Step 6: Test the Full Pipeline

### Test 1: Transcribe and Correct (No TTS Required)

```bash
# From project root directory
curl -X POST `
  -F "file=@test_audio/test_voice.wav" `
  -F "domain_terms=ACME,condition,patient,treatment" `
  http://localhost:8000/transcribe_and_correct

# Or using PowerShell Invoke-WebRequest
$form = @{
    file = Get-Item -Path "test_audio\test_voice.wav"
    domain_terms = "ACME,condition,patient,treatment"
}
Invoke-WebRequest -Uri http://localhost:8000/transcribe_and_correct -Method POST -Form $form
```

**Expected response (JSON):**
```json
{
  "raw_transcript": "...",
  "corrected_transcript": "...",
  "detected_language": "en",
  "changes": [...],
  "wer_before": null,
  "wer_after": null,
  "latency_seconds": 2.5
}
```

### Test 2: Full Pipeline (DSP → ASR → Correction → TTS)

```bash
# This requires TTS to be installed
curl -X POST `
  -F "file=@test_audio/test_voice.wav" `
  -F "domain_terms=ACME,condition,patient,treatment" `
  http://localhost:8000/process_audio `
  -o test_audio/output.wav

# Or PowerShell
$form = @{
    file = Get-Item -Path "test_audio\test_voice.wav"
    domain_terms = "ACME,condition,patient,treatment"
}
Invoke-WebRequest -Uri http://localhost:8000/process_audio -Method POST -Form $form -OutFile "test_audio\output.wav"
```

**Check if output file was created:**
```bash
dir test_audio\output.wav
```

**Play the output:**
- Double-click `test_audio\output.wav` in Windows Explorer
- Or use: `start test_audio\output.wav`

## Step 7: Verify Metrics in Prometheus

1. **Open Prometheus:** http://localhost:9090

2. **Check targets:**
   - Go to: Status → Targets
   - `voxbridge-api` should show as **UP** (green)

3. **Query metrics:**
   - Go to: Graph tab
   - Try these queries:
     ```
     voxbridge_requests_total
     rate(voxbridge_requests_total[5m])
     voxbridge_request_latency_seconds
     ```

4. **Verify data:**
   - After making API calls, refresh Prometheus
   - You should see metric values increasing

## Step 8: Verify Grafana Dashboard

1. **Open Grafana:** http://localhost:3000
   - Login: `admin` / `admin` (or your changed password)

2. **Import dashboard:**
   - Click: "+" → Import
   - Click: "Upload JSON file"
   - Select: `monitoring\grafana\dashboard.json`
   - Click: Import

3. **View dashboard:**
   - You should see panels for:
     - Request Rate
     - Request Latency
     - Pipeline Stage Times
     - Error Rate
     - WER metrics
     - SNR improvement

4. **Verify data:**
   - After making API calls, refresh dashboard
   - You should see graphs updating

## Step 9: Test Individual Components

### Test DSP Module

```bash
python -c "
from dsp.rnnoise_proc import process_audio_dsp
import os

input_file = 'test_audio/test_voice.wav'
output_file = 'test_audio/cleaned.wav'

if os.path.exists(input_file):
    result = process_audio_dsp(input_file, output_file)
    print(f'DSP processing complete: {result}')
    print(f'Output file exists: {os.path.exists(result)}')
else:
    print(f'Input file not found: {input_file}')
"
```

### Test ASR Module

```bash
python -c "
from asr.whisper_wrapper import transcribe_audio, detect_language
import os

audio_file = 'test_audio/test_voice.wav'

if os.path.exists(audio_file):
    print('Detecting language...')
    lang = detect_language(audio_file)
    print(f'Detected language: {lang}')
    
    print('Transcribing...')
    transcript = transcribe_audio(audio_file, model_name='base')
    print(f'Transcript: {transcript}')
else:
    print(f'Audio file not found: {audio_file}')
"
```

**Note:** First run will download Whisper model (~500MB for base model). Be patient!

### Test LLM Correction (Requires Ollama)

```bash
# First, check if Ollama is available
python -c "
from correction.llm_corrector import check_ollama_available, list_ollama_models

if check_ollama_available():
    models = list_ollama_models()
    print(f'Ollama is available. Models: {models}')
else:
    print('Ollama is not available. Install from https://ollama.ai')
"

# If Ollama is available, test correction
python -c "
from correction.llm_corrector import correct_transcript

raw = 'the patient has a c m e condition'
terms = ['ACME', 'condition', 'patient']

result = correct_transcript(raw, domain_terms=terms, backend='ollama')
print(f'Original: {raw}')
print(f'Corrected: {result[\"corrected_transcript\"]}')
print(f'Changes: {result[\"changes\"]}')
"
```

### Test TTS Module

```bash
# Test with Coqui TTS (if installed)
python -c "
from tts.synthesize import synthesize_text
import os

text = 'Hello, this is a test of the TTS system.'
output = synthesize_text(text, language='en', output_path='test_audio/tts_output.wav')
print(f'TTS output saved to: {output}')
print(f'File exists: {os.path.exists(output)}')
"

# Or test with fallback
python -c "
from tts.synthesize import synthesize_with_fallback
import os

text = 'Hello world'
output = synthesize_with_fallback(text, output_path='test_audio/tts_fallback.wav')
print(f'Fallback TTS output: {output}')
"
```

## Step 10: Test Evaluation Utilities

### Test WER Computation

First, create test files:

```bash
# Create reference transcript
echo "The patient has an ACME condition and needs treatment" > test_audio/reference.txt

# Create hypothesis transcript (with errors)
echo "the patient has a c m e condition and needs treatment" > test_audio/hypothesis.txt
```

Then compute WER:

```bash
python eval/compute_wer.py --ref test_audio/reference.txt --hyp test_audio/hypothesis.txt
```

### Test SNR Computation

```bash
# If you have both clean and noisy versions
python dsp/compute_snr.py --ref test_audio/clean.wav --noisy test_audio/noisy.wav
```

## Troubleshooting

### API Not Starting

**Error: `ModuleNotFoundError`**
```bash
# Make sure all dependencies are installed
pip install -r requirements.txt
```

**Error: `Address already in use`**
```bash
# Port 8000 is already in use
# Change port:
uvicorn api.app:app --host 0.0.0.0 --port 8001
# Then update Prometheus config to use port 8001
```

### Prometheus Can't Scrape API

**Check Prometheus targets:**
- Go to: http://localhost:9090/targets
- If `voxbridge-api` shows DOWN:
  - Verify API is running: `curl http://localhost:8000/health`
  - Check Prometheus config: `monitoring/prometheus.yml`
  - On Windows Docker, may need to use `host.docker.internal` instead of `localhost`

**Fix Prometheus config for Windows:**
```yaml
# In monitoring/prometheus.yml, change:
- targets: ['host.docker.internal:8000']
```

### No Audio Output

**Check if TTS is installed:**
```bash
python -c "import TTS; print('Coqui TTS installed')"
```

**Use fallback TTS:**
- The API will use fallback if Coqui TTS not available
- Install: `pip install pyttsx3` for system TTS

### Whisper Model Download Slow

**First run downloads model:**
- Base model: ~500MB
- Small model: ~1GB
- Be patient on first run
- Models are cached in: `~/.cache/whisper/`

### Ollama Not Available

**Install Ollama:**
1. Download: https://ollama.ai
2. Install and start service
3. Pull a model: `ollama pull llama2`
4. Test: `ollama run llama2`

**Or skip LLM correction:**
- API will return original transcript if Ollama unavailable
- Still testable without LLM correction

## Complete Test Checklist

- [ ] Dependencies installed
- [ ] Prometheus running (http://localhost:9090)
- [ ] Grafana running (http://localhost:3000)
- [ ] API server running (http://localhost:8000)
- [ ] Test audio file created
- [ ] `/health` endpoint responds
- [ ] `/metrics` endpoint returns data
- [ ] `/transcribe_and_correct` works
- [ ] `/process_audio` works (or shows appropriate error)
- [ ] Prometheus shows API as UP
- [ ] Grafana dashboard shows metrics
- [ ] Individual modules testable
- [ ] Evaluation utilities work

## Next Steps After Testing

1. **Record real audio** with domain-specific terms
2. **Fine-tune models** for your use case
3. **Set up Asterisk** for telephony testing (optional)
4. **Collect evaluation data** for WER/SNR metrics
5. **Customize prompts** for LLM correction
6. **Train custom voice** for TTS

## Getting Help

If something doesn't work:
1. Check the error message in the terminal
2. Verify all prerequisites are installed
3. Check module-specific README files
4. Review logs in Prometheus/Grafana
5. Test individual components separately

