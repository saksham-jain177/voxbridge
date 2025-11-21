"""
Quick test script to verify VoxBridge setup.
Run this to check if everything is configured correctly.
"""
import sys
import os
from pathlib import Path

def check_dependencies():
    """Check if all required dependencies are installed."""
    print("Checking dependencies...")
    required = {
        'fastapi': 'FastAPI',
        'uvicorn': 'Uvicorn',
        'prometheus_client': 'Prometheus Client',
        'whisper': 'OpenAI Whisper',
        'librosa': 'Librosa',
        'soundfile': 'SoundFile',
        'numpy': 'NumPy',
        'scipy': 'SciPy',
        'jiwer': 'JIWER (for WER)',
    }
    
    optional = {
        'TTS': 'Coqui TTS (optional)',
        'transformers': 'HuggingFace Transformers (optional)',
        'pyttsx3': 'pyttsx3 (optional, for fallback TTS)',
    }
    
    missing_required = []
    available_optional = []
    
    for module, name in required.items():
        try:
            __import__(module)
            print(f"  ✓ {name}")
        except ImportError:
            print(f"  ✗ {name} - MISSING")
            missing_required.append(name)
    
    for module, name in optional.items():
        try:
            __import__(module)
            print(f"  ✓ {name} (optional)")
            available_optional.append(name)
        except ImportError:
            print(f"  - {name} (optional, not installed)")
    
    return missing_required, available_optional


def check_files():
    """Check if required files exist."""
    print("\nChecking project files...")
    required_files = [
        'api/app.py',
        'api/metrics.py',
        'dsp/rnnoise_proc.py',
        'asr/whisper_wrapper.py',
        'correction/llm_corrector.py',
        'tts/synthesize.py',
        'requirements.txt',
        'docker-compose.yml',
    ]
    
    missing = []
    for file in required_files:
        if Path(file).exists():
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} - MISSING")
            missing.append(file)
    
    return missing


def check_services():
    """Check if services are accessible."""
    print("\nChecking services...")
    import requests
    
    services = {
        'API': 'http://localhost:8000/health',
        'Prometheus': 'http://localhost:9090/-/healthy',
        'Grafana': 'http://localhost:3000/api/health',
    }
    
    available = []
    unavailable = []
    
    for name, url in services.items():
        try:
            response = requests.get(url, timeout=2)
            if response.status_code in [200, 401]:  # 401 is OK for Grafana
                print(f"  ✓ {name} is running")
                available.append(name)
            else:
                print(f"  ✗ {name} returned status {response.status_code}")
                unavailable.append(name)
        except requests.exceptions.RequestException:
            print(f"  ✗ {name} is not running")
            unavailable.append(name)
    
    return available, unavailable


def check_test_audio():
    """Check if test audio files exist."""
    print("\nChecking test audio files...")
    test_dir = Path("test_audio")
    
    if not test_dir.exists():
        print("  ✗ test_audio/ directory does not exist")
        print("  → Run: python scripts/create_test_audio.py")
        return False
    
    wav_files = list(test_dir.glob("*.wav"))
    if wav_files:
        print(f"  ✓ Found {len(wav_files)} WAV file(s)")
        for f in wav_files[:3]:  # Show first 3
            print(f"    - {f.name}")
        return True
    else:
        print("  ✗ No WAV files found in test_audio/")
        print("  → Run: python scripts/create_test_audio.py")
        return False


def check_ollama():
    """Check if Ollama is available."""
    print("\nChecking Ollama...")
    try:
        # Add project root to path to allow imports
        import sys
        from pathlib import Path
        project_root = Path(__file__).parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        
        from correction.llm_corrector import check_ollama_available, list_ollama_models
        
        if check_ollama_available():
            models = list_ollama_models()
            print(f"  ✓ Ollama is running")
            if models:
                print(f"    Available models: {', '.join(models)}")
                # Check if user's preferred model is available
                preferred = "llama3.1:8b-instruct-q4_K_M"
                if preferred in models:
                    print(f"    ✓ Your preferred model '{preferred}' is available")
                else:
                    print(f"    ⚠ Your preferred model '{preferred}' not found in available models")
            else:
                print("    No models installed. Run: ollama pull llama3.1:8b-instruct-q4_K_M")
            return True
        else:
            print("  ✗ Ollama is not running")
            print("  → Install from: https://ollama.ai")
            print("  → Start service and run: ollama pull llama3.1:8b-instruct-q4_K_M")
            return False
    except ImportError as e:
        print(f"  ✗ Error importing correction module: {e}")
        print("  → Make sure you're running from project root directory")
        return False
    except Exception as e:
        print(f"  ✗ Error checking Ollama: {e}")
        return False


def main():
    """Run all checks."""
    print("=" * 60)
    print("VoxBridge Quick Test")
    print("=" * 60)
    print()
    
    # Check dependencies
    missing_req, available_opt = check_dependencies()
    
    # Check files
    missing_files = check_files()
    
    # Check services
    try:
        available_services, unavailable_services = check_services()
    except ImportError:
        print("\n⚠ requests not installed - skipping service checks")
        print("  Install with: pip install requests")
        available_services = []
        unavailable_services = []
    
    # Check test audio
    has_test_audio = check_test_audio()
    
    # Check Ollama
    has_ollama = check_ollama()
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    if missing_req:
        print(f"\n✗ Missing required dependencies: {', '.join(missing_req)}")
        print("  Install with: pip install -r requirements.txt")
    else:
        print("\n✓ All required dependencies installed")
    
    if available_opt:
        print(f"\n✓ Optional dependencies available: {', '.join(available_opt)}")
    
    if missing_files:
        print(f"\n✗ Missing files: {', '.join(missing_files)}")
    else:
        print("\n✓ All required files present")
    
    if unavailable_services:
        print(f"\n⚠ Services not running: {', '.join(unavailable_services)}")
        if 'API' in unavailable_services:
            print("  Start API: uvicorn api.app:app --host 0.0.0.0 --port 8000")
        if 'Prometheus' in unavailable_services or 'Grafana' in unavailable_services:
            print("  Start monitoring: docker-compose up -d prometheus grafana")
    else:
        print("\n✓ All services running")
    
    if not has_test_audio:
        print("\n⚠ No test audio files found")
        print("  Create them: python scripts/create_test_audio.py")
    else:
        print("\n✓ Test audio files available")
    
    if not has_ollama:
        print("\n⚠ Ollama not available (LLM correction will use fallback)")
    else:
        print("\n✓ Ollama available for LLM correction")
    
    print("\n" + "=" * 60)
    
    # Final recommendation
    if not missing_req and not missing_files:
        print("\n✓ Setup looks good! You can start testing.")
        print("\nNext steps:")
        print("1. Create test audio: python scripts/create_test_audio.py")
        print("2. Start API: uvicorn api.app:app --host 0.0.0.0 --port 8000")
        print("3. Test endpoint: curl http://localhost:8000/health")
    else:
        print("\n⚠ Please fix the issues above before testing.")


if __name__ == "__main__":
    main()

