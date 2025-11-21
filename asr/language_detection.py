"""
Language detection utilities for ASR.
Provides additional language detection beyond Whisper's built-in detection.
"""
from typing import Optional, Dict
import whisper


def detect_language_whisper(
    audio_path: str,
    model_name: str = "tiny"
) -> Dict[str, float]:
    """
    Detect language using Whisper and return probabilities.
    
    Args:
        audio_path: Path to audio file
        model_name: Whisper model size (tiny is fastest)
    
    Returns:
        Dictionary mapping language codes to probabilities
    """
    try:
        model = whisper.load_model(model_name)
        audio = whisper.load_audio(audio_path)
        audio = whisper.pad_or_trim(audio)
        mel = whisper.log_mel_spectrogram(audio).to(model.device)
        
        _, probs = model.detect_language(mel)
        return probs
    
    except Exception as e:
        print(f"Language detection error: {e}")
        return {}


def get_primary_language(probs: Dict[str, float]) -> str:
    """
    Get primary language from probability dictionary.
    
    Args:
        probs: Dictionary of language codes to probabilities
    
    Returns:
        Language code with highest probability
    """
    if not probs:
        return "unknown"
    return max(probs, key=probs.get)


def is_language_confident(probs: Dict[str, float], threshold: float = 0.5) -> bool:
    """
    Check if language detection is confident.
    
    Args:
        probs: Dictionary of language codes to probabilities
        threshold: Minimum probability for confidence
    
    Returns:
        True if primary language probability >= threshold
    """
    if not probs:
        return False
    max_prob = max(probs.values())
    return max_prob >= threshold

