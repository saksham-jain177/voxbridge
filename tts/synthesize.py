"""
TTS Module: Text-to-Speech synthesis using Coqui TTS.
Supports voice cloning and multi-language synthesis.
"""
import os
import tempfile
from pathlib import Path
from typing import Optional
import warnings

warnings.filterwarnings("ignore")


def synthesize_text(
    text: str,
    language: str = "en",
    output_path: Optional[str] = None,
    voice_model_path: Optional[str] = None,
    speaker_id: Optional[str] = None
) -> str:
    """
    Synthesize text to speech using Coqui TTS.
    
    Args:
        text: Text to synthesize
        language: Language code (e.g., 'en', 'es', 'hi')
        output_path: Optional output WAV path. If None, creates temp file.
        voice_model_path: Path to custom voice model (if using voice cloning)
        speaker_id: Speaker ID for multi-speaker models
    
    Returns:
        Path to synthesized WAV file
    """
    if not text or not text.strip():
        raise ValueError("Text cannot be empty")
    
    try:
        # Try to use Coqui TTS
        return _synthesize_with_coqui(text, language, output_path, voice_model_path, speaker_id)
    except ImportError:
        # Fallback to lightweight TTS if Coqui is not installed
        warnings.warn(
            "Coqui TTS not installed. Falling back to pyttsx3/gTTS. "
            "Install Coqui with `pip install TTS` for higher quality synthesis."
        )
        return synthesize_with_fallback(text, output_path, language)
    except RuntimeError as e:
        warnings.warn(
            f"Coqui TTS failed ({e}). Falling back to pyttsx3/gTTS."
        )
        return synthesize_with_fallback(text, output_path, language)


def _synthesize_with_coqui(
    text: str,
    language: str,
    output_path: Optional[str],
    voice_model_path: Optional[str],
    speaker_id: Optional[str]
) -> str:
    """
    Synthesize using Coqui TTS library.
    """
    try:
        from TTS.api import TTS
        
        # Initialize TTS
        if voice_model_path and os.path.exists(voice_model_path):
            # Use custom voice model
            tts = TTS(model_path=voice_model_path)
        else:
            # Use pre-trained model based on language
            model_name = _get_model_for_language(language)
            tts = TTS(model_name=model_name)
        
        # Generate output path if not provided
        if not output_path:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                output_path = tmp.name
        
        # Synthesize
        if speaker_id:
            tts.tts_to_file(
                text=text,
                file_path=output_path,
                speaker=speaker_id
            )
        else:
            tts.tts_to_file(
                text=text,
                file_path=output_path
            )
        
        return output_path
    
    except ImportError as e:
        # Bubble up to caller so we can fall back gracefully
        raise ImportError(str(e))
    except Exception as e:
        raise RuntimeError(f"Coqui TTS synthesis failed: {e}")


def _get_model_for_language(language: str) -> str:
    """
    Get appropriate Coqui TTS model for language.
    
    Args:
        language: Language code
    
    Returns:
        Model name
    """
    # Map language codes to Coqui TTS models
    model_map = {
        "en": "tts_models/en/ljspeech/tacotron2-DDC",
        "es": "tts_models/es/mai/tacotron2-DDC",
        "fr": "tts_models/fr/mai/tacotron2-DDC",
        "de": "tts_models/de/thorsten/tacotron2-DDC",
        "it": "tts_models/it/mai_female/glow-tts",
        "pt": "tts_models/pt/cv/vits",
        "pl": "tts_models/pl/mai_female/vits",
        "zh": "tts_models/zh-CN/baker/tacotron2-DDC-GST",
        "ja": "tts_models/ja/kokoro/tacotron2-DDC",
        "hi": "tts_models/hi/fast_pitch",  # May need adjustment
    }
    
    return model_map.get(language, "tts_models/en/ljspeech/tacotron2-DDC")


def synthesize_with_fallback(
    text: str,
    output_path: Optional[str] = None,
    language: str = "en"
) -> str:
    """
    Fallback TTS using pyttsx3 (system TTS) or gTTS (Google TTS API).
    """
    if not output_path:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            output_path = tmp.name
    
    # Try pyttsx3 first (offline, system TTS)
    try:
        import pyttsx3
        
        engine = pyttsx3.init()
        engine.save_to_file(text, output_path)
        engine.runAndWait()
        return output_path
    
    except ImportError:
        pass
    
    # Try gTTS (requires internet)
    try:
        from gtts import gTTS
        import tempfile
        
        tts = gTTS(text=text, lang=language[:2])
        tts.save(output_path)
        return output_path
    
    except ImportError:
        raise ImportError(
            "No TTS backend available. Install one of:\n"
            "  - Coqui TTS: pip install TTS\n"
            "  - pyttsx3: pip install pyttsx3\n"
            "  - gTTS: pip install gtts"
        )


def list_available_models() -> list:
    """
    List available Coqui TTS models.
    """
    try:
        from TTS.api import TTS
        return TTS.list_models()
    except ImportError:
        return []


def get_model_info(model_name: str) -> dict:
    """
    Get information about a TTS model.
    """
    try:
        from TTS.api import TTS
        tts = TTS(model_name=model_name)
        return {
            "model_name": model_name,
            "language": getattr(tts, "language", "unknown"),
            "speakers": getattr(tts, "speakers", []),
        }
    except Exception as e:
        return {"error": str(e)}

