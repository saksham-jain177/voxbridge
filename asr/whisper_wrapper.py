"""
ASR Module: Multi-language speech recognition using Whisper.
Supports language detection and model selection.
"""
import os
import json
import tempfile
from pathlib import Path
from typing import Optional, Dict, Tuple
import shutil

import numpy as np
import soundfile as sf
import librosa
import whisper


# Whisper model cache
_model_cache: Dict[str, whisper.Whisper] = {}
FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None


def load_model(model_name: str = "base") -> whisper.Whisper:
    """
    Load Whisper model (with caching).
    
    Args:
        model_name: Whisper model size (tiny, base, small, medium, large)
    
    Returns:
        Loaded Whisper model
    """
    if model_name not in _model_cache:
        print(f"Loading Whisper model: {model_name}")
        _model_cache[model_name] = whisper.load_model(model_name)
    return _model_cache[model_name]


def transcribe_audio(
    audio_path: str,
    model_name: str = "base",
    language: Optional[str] = None,
    task: str = "transcribe"
) -> str:
    """
    Transcribe audio file using Whisper.
    
    Args:
        audio_path: Path to audio file (WAV, MP3, etc.)
        model_name: Whisper model size (tiny, base, small, medium, large)
        language: Optional language code (e.g., 'en', 'es', 'hi'). If None, auto-detect.
        task: 'transcribe' or 'translate'
    
    Returns:
        Transcribed text
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    try:
        model = load_model(model_name)
        audio_data = _load_audio_array(audio_path)
        result = model.transcribe(
            audio_data,
            language=language,
            task=task
        )
        return result["text"].strip()
    
    except Exception as e:
        raise RuntimeError(f"Whisper transcription failed: {e}")


def transcribe_with_metadata(
    audio_path: str,
    model_name: str = "base",
    language: Optional[str] = None
) -> Dict:
    """
    Transcribe audio and return full metadata including language detection.
    
    Args:
        audio_path: Path to audio file
        model_name: Whisper model size
        language: Optional language code
    
    Returns:
        Dictionary with 'text', 'language', 'segments', etc.
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    try:
        model = load_model(model_name)
        audio_data = _load_audio_array(audio_path)
        result = model.transcribe(
            audio_data,
            language=language,
            task="transcribe"
        )
        return result
    
    except Exception as e:
        raise RuntimeError(f"Whisper transcription failed: {e}")


def detect_language(
    audio_path: str,
    model_name: str = "base"
) -> str:
    """
    Detect language of audio file.
    
    Args:
        audio_path: Path to audio file
        model_name: Whisper model size (tiny is fastest for detection)
    
    Returns:
        Language code (e.g., 'en', 'es', 'hi', 'fr')
    """
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    try:
        model = load_model(model_name)
        
        # Load audio and detect language
        audio = _load_audio_array(audio_path)
        audio = whisper.pad_or_trim(audio)
        mel = whisper.log_mel_spectrogram(audio).to(model.device)
        
        # Detect language
        _, probs = model.detect_language(mel)
        detected_lang = max(probs, key=probs.get)
        
        return detected_lang
    
    except Exception as e:
        print(f"Warning: Language detection failed: {e}. Returning 'unknown'.")
        return "unknown"


def get_supported_languages() -> list:
    """
    Get list of supported language codes.
    
    Returns:
        List of language codes
    """
    return list(whisper.tokenizer.LANGUAGES.keys())


def get_language_name(code: str) -> str:
    """
    Get human-readable language name from code.
    
    Args:
        code: Language code (e.g., 'en', 'es')
    
    Returns:
        Language name (e.g., 'English', 'Spanish')
    """
    return whisper.tokenizer.LANGUAGES.get(code, "Unknown")


def save_transcript(
    transcript: str,
    output_path: str,
    metadata: Optional[Dict] = None
):
    """
    Save transcript to file (text or JSON).
    
    Args:
        transcript: Transcribed text
        output_path: Output file path
        metadata: Optional metadata to include in JSON
    """
    output_path = Path(output_path)
    
    if output_path.suffix == ".json":
        data = {"transcript": transcript}
        if metadata:
            data.update(metadata)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(transcript)


# Alternative: VOSK wrapper (if needed)
def transcribe_with_vosk(
    audio_path: str,
    model_path: Optional[str] = None
) -> str:
    """
    Transcribe using VOSK (alternative to Whisper).
    Requires VOSK model to be downloaded.
    
    Args:
        audio_path: Path to audio file
        model_path: Path to VOSK model directory
    
    Returns:
        Transcribed text
    """
    try:
        from vosk import Model, KaldiRecognizer
        import json
        
        if not model_path:
            raise ValueError("VOSK model_path required")
        
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"VOSK model not found: {model_path}")
        
        model = Model(model_path)
        rec = KaldiRecognizer(model, 16000)
        rec.SetWords(True)
        
        import wave
        wf = wave.open(audio_path, "rb")
        
        results = []
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                if "text" in result:
                    results.append(result["text"])
        
        final_result = json.loads(rec.FinalResult())
        if "text" in final_result:
            results.append(final_result["text"])
        
        wf.close()
        return " ".join(results)
    
    except ImportError:
        raise ImportError("VOSK not installed. Install with: pip install vosk")
    except Exception as e:
        raise RuntimeError(f"VOSK transcription failed: {e}")


def _load_audio_array(
    audio_path: str,
    target_sr: int = 16000
) -> np.ndarray:
    """
    Load audio as numpy array. Attempts to avoid external ffmpeg dependency
    by using soundfile/librosa when possible. Falls back to whisper loader.
    """
    try:
        if FFMPEG_AVAILABLE:
            return whisper.load_audio(audio_path)
        
        # Prefer native loading for WAV/FLAC/OGG
        audio, sr = sf.read(audio_path, dtype="float32", always_2d=False)
        if isinstance(audio, tuple):
            audio = audio[0]
        if audio.ndim > 1:
            audio = librosa.to_mono(audio.T)
        if sr != target_sr:
            audio = librosa.resample(audio, orig_sr=sr, target_sr=target_sr)
        return np.array(audio, dtype=np.float32)
    except FileNotFoundError:
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    except Exception as e:
        # Fallback to whisper loader if available
        if FFMPEG_AVAILABLE:
            return whisper.load_audio(audio_path)
        raise RuntimeError(
            "Failed to load audio. Install ffmpeg or ensure the file is a valid WAV.\n"
            f"Details: {e}"
        )

