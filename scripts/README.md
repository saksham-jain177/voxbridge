# VoxBridge Utility Scripts

Helper scripts to make testing and setup easier.

## Quick Test Script

**`quick_test.py`** - Verify your setup is correct

```bash
python scripts/quick_test.py
```

This script checks:
- All dependencies are installed
- Required files exist
- Services are running (API, Prometheus, Grafana)
- Test audio files are available
- Ollama is configured (optional)

## Create Test Audio

**`create_test_audio.py`** - Generate test WAV files automatically

```bash
python scripts/create_test_audio.py
```

This script:
- Creates test audio files using system TTS (pyttsx3)
- Generates reference transcripts for WER testing
- Saves everything to `test_audio/` directory

**Requirements:**
- `pyttsx3` (installed automatically if missing)
- Or `soundfile` for tone generation fallback

## Test API (PowerShell)

**`test_api.ps1`** - Test all API endpoints on Windows

```powershell
# Basic usage
.\scripts\test_api.ps1

# With custom audio file
.\scripts\test_api.ps1 -AudioFile "test_audio\my_recording.wav"

# With custom domain terms
.\scripts\test_api.ps1 -DomainTerms "ACME,term1,term2"
```

This script:
- Checks if API is running
- Tests health endpoint
- Tests root endpoint
- Tests metrics endpoint
- Tests transcribe_and_correct endpoint
- Tests full pipeline endpoint
- Saves results to files

## Usage Examples

### Complete Testing Workflow

```bash
# 1. Verify setup
python scripts/quick_test.py

# 2. Create test audio
python scripts/create_test_audio.py

# 3. Start API (in separate terminal)
uvicorn api.app:app --host 0.0.0.0 --port 8000

# 4. Test API (in another terminal)
.\scripts\test_api.ps1
```

### Manual Testing

```bash
# Test health
curl http://localhost:8000/health

# Test transcription
curl -X POST -F "file=@test_audio/test_voice_1.wav" -F "domain_terms=ACME,condition" http://localhost:8000/transcribe_and_correct

# Test full pipeline
curl -X POST -F "file=@test_audio/test_voice_1.wav" -F "domain_terms=ACME,condition" http://localhost:8000/process_audio -o output.wav
```

## Troubleshooting

### Scripts won't run

**Error: "python is not recognized"**
- Make sure Python is in your PATH
- Or use: `py scripts/quick_test.py` (Windows)
- Or use full path: `C:\Python311\python.exe scripts/quick_test.py`

**Error: "ModuleNotFoundError"**
- Install dependencies: `pip install -r requirements.txt`
- Activate virtual environment first

### Test audio creation fails

**pyttsx3 not working:**
- Try installing: `pip install pyttsx3`
- Or use online TTS to create WAV files manually
- Or record your own voice using Windows Voice Recorder

### API tests fail

**"API is not running"**
- Start API first: `uvicorn api.app:app --host 0.0.0.0 --port 8000`
- Check if port 8000 is already in use
- Try different port: `--port 8001`

**"Audio file not found"**
- Run: `python scripts/create_test_audio.py`
- Or provide path to your own WAV file

## See Also

- **[TESTING_GUIDE.md](../TESTING_GUIDE.md)** - Complete step-by-step testing guide
- **[README.md](../README.md)** - Main project documentation

