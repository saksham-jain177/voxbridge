"""
Script to create test audio files for VoxBridge testing.
Run this to generate test WAV files without needing to record.
"""
import os
import sys
from pathlib import Path

def create_test_audio_with_pyttsx3():
    """Create test audio using pyttsx3 (system TTS)."""
    # Check if pyttsx3 is installed first
    try:
        import pyttsx3
    except ImportError:
        print("pyttsx3 not installed. Installing...")
        result = os.system(f"{sys.executable} -m pip install pyttsx3 --quiet")
        if result != 0:
            print("✗ Failed to install pyttsx3. Please install manually: pip install pyttsx3")
            return False
        # Try importing again after installation
        try:
            import pyttsx3
        except ImportError:
            print("✗ pyttsx3 installation failed. Please install manually: pip install pyttsx3")
            return False
    
    try:
        # Create output directory
        output_dir = Path("test_audio")
        output_dir.mkdir(exist_ok=True)
        
        # Test phrases
        test_phrases = [
            "The patient has an ACME condition and needs treatment.",
            "Hello, this is a test of the VoxBridge voice pipeline system.",
            "The doctor prescribed medication for the patient's condition."
        ]
        
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)  # Slower speech for clarity
        
        pending_outputs = []
        for i, phrase in enumerate(test_phrases, 1):
            output_path = output_dir / f"test_voice_{i}.wav"
            pending_outputs.append(output_path)
            print(f"Queuing: {output_path}")
            engine.save_to_file(phrase, str(output_path))
        
        # Process all queued synthesis tasks once
        engine.runAndWait()
        engine.stop()
        
        created_files = []
        for output_path in pending_outputs:
            if _wait_for_file(output_path):
                print(f"✓ Created: {output_path} ({output_path.stat().st_size} bytes)")
                created_files.append(output_path)
            else:
                print(f"✗ Failed to create: {output_path}")
        
        if created_files:
            print(f"\n✓ Created {len(created_files)} test audio file(s) in {output_dir}/")
            return True
        else:
            print(f"\n✗ No audio files were created")
            return False
        
    except Exception as e:
        print(f"✗ Error creating audio with pyttsx3: {e}")
        return False


def _wait_for_file(path: Path, timeout: int = 10) -> bool:
    """Wait for file to exist and have size > 0."""
    import time
    start = time.time()
    while time.time() - start < timeout:
        if path.exists() and path.stat().st_size > 0:
            return True
        time.sleep(0.2)
    return False


def create_test_audio_with_soundfile():
    """Create test audio using soundfile (sine wave tone)."""
    try:
        import numpy as np
        import soundfile as sf
        
        output_dir = Path("test_audio")
        output_dir.mkdir(exist_ok=True)
        
        sample_rate = 16000
        duration = 3  # seconds
        
        # Generate simple tone
        t = np.linspace(0, duration, sample_rate * duration)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)  # 440 Hz tone
        
        output_path = output_dir / "test_tone.wav"
        sf.write(str(output_path), audio, sample_rate)
        print(f"✓ Created tone: {output_path}")
        return True
        
    except ImportError:
        print("soundfile not installed. This is a fallback method.")
        return False
    except Exception as e:
        print(f"Error creating tone: {e}")
        return False


def create_reference_transcripts():
    """Create reference transcript files for WER testing."""
    output_dir = Path("test_audio")
    output_dir.mkdir(exist_ok=True)
    
    references = [
        "The patient has an ACME condition and needs treatment.",
        "Hello, this is a test of the VoxBridge voice pipeline system.",
        "The doctor prescribed medication for the patient's condition."
    ]
    
    for i, ref in enumerate(references, 1):
        ref_path = output_dir / f"reference_{i}.txt"
        with open(ref_path, 'w', encoding='utf-8') as f:
            f.write(ref)
        print(f"✓ Created reference: {ref_path}")
    
    # Create a simple hypothesis with errors for testing
    hypothesis = "the patient has a c m e condition and needs treatment"
    hyp_path = output_dir / "hypothesis_1.txt"
    with open(hyp_path, 'w', encoding='utf-8') as f:
        f.write(hypothesis)
    print(f"✓ Created hypothesis: {hyp_path}")


def main():
    """Main function to create all test files."""
    print("=" * 60)
    print("VoxBridge Test Audio Generator")
    print("=" * 60)
    print()
    
    # Try pyttsx3 first (better quality)
    print("Attempting to create test audio with pyttsx3...")
    success = create_test_audio_with_pyttsx3()
    
    if not success:
        print("\nFalling back to tone generation...")
        create_test_audio_with_soundfile()
    
    print("\nCreating reference transcripts...")
    create_reference_transcripts()
    
    print("\n" + "=" * 60)
    print("✓ Test files created successfully!")
    print("=" * 60)
    print("\nTest files location: test_audio/")
    
    # List created files
    test_dir = Path("test_audio")
    if test_dir.exists():
        wav_files = list(test_dir.glob("*.wav"))
        txt_files = list(test_dir.glob("*.txt"))
        if wav_files:
            print(f"\nCreated WAV files ({len(wav_files)}):")
            for f in wav_files:
                size = f.stat().st_size
                print(f"  - {f.name} ({size:,} bytes)")
        if txt_files:
            print(f"\nCreated transcript files ({len(txt_files)}):")
            for f in txt_files:
                print(f"  - {f.name}")
    
    print("\nNext steps:")
    print("1. Start API: uvicorn api.app:app --host 0.0.0.0 --port 8000")
    print("2. Test: curl -X POST -F \"file=@test_audio/test_voice_1.wav\" http://localhost:8000/transcribe_and_correct")
    print()


if __name__ == "__main__":
    main()

