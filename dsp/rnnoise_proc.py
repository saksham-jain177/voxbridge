"""
DSP Module: Noise suppression using RNNoise.
Provides audio preprocessing: noise suppression and optional echo cancellation.
"""
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
import numpy as np
import soundfile as sf
import librosa


def process_audio_dsp(
    input_path: str,
    output_path: Optional[str] = None,
    use_rnnoise: bool = True,
    sample_rate: int = 16000
) -> str:
    """
    Process audio through DSP pipeline (noise suppression).
    
    Args:
        input_path: Path to input WAV file
        output_path: Optional output path. If None, creates temp file.
        use_rnnoise: Whether to use RNNoise (requires rnnoise_demo binary)
        sample_rate: Target sample rate (default 16kHz)
    
    Returns:
        Path to processed output WAV file
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input audio file not found: {input_path}")
    
    # Load and resample if needed
    audio, sr = librosa.load(input_path, sr=sample_rate, mono=True)
    
    if use_rnnoise:
        # Try to use RNNoise if available
        output_path = _process_with_rnnoise(input_path, output_path, audio, sr)
    else:
        # Fallback: simple high-pass filter (basic noise reduction)
        output_path = _process_simple_filter(audio, sr, output_path)
    
    return output_path


def _process_with_rnnoise(
    input_path: str,
    output_path: Optional[str],
    audio: np.ndarray,
    sample_rate: int
) -> str:
    """
    Process audio using RNNoise binary (rnnoise_demo).
    Falls back to simple filter if RNNoise not available.
    """
    # Check if rnnoise_demo is available
    rnnoise_binary = _find_rnnoise_binary()
    
    if rnnoise_binary:
        try:
            # Save audio to temp file for RNNoise
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_in:
                sf.write(tmp_in.name, audio, sample_rate)
                tmp_input = tmp_in.name
            
            if not output_path:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_out:
                    output_path = tmp_out.name
            
            # Run RNNoise
            cmd = [rnnoise_binary, tmp_input, output_path]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and os.path.exists(output_path):
                # Cleanup temp input
                if os.path.exists(tmp_input):
                    os.unlink(tmp_input)
                return output_path
            else:
                print(f"Warning: RNNoise failed: {result.stderr}. Using fallback.")
                if os.path.exists(tmp_input):
                    os.unlink(tmp_input)
        
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            print(f"Warning: RNNoise processing failed: {e}. Using fallback.")
    
    # Fallback to simple filter
    return _process_simple_filter(audio, sample_rate, output_path)


def _process_simple_filter(
    audio: np.ndarray,
    sample_rate: int,
    output_path: Optional[str]
) -> str:
    """
    Simple high-pass filter as fallback when RNNoise is not available.
    """
    from scipy import signal
    
    # High-pass filter to remove low-frequency noise
    nyquist = sample_rate / 2
    cutoff = 80  # Hz
    b, a = signal.butter(4, cutoff / nyquist, btype='high')
    filtered_audio = signal.filtfilt(b, a, audio)
    
    # Normalize to prevent clipping
    max_val = np.max(np.abs(filtered_audio))
    if max_val > 0:
        filtered_audio = filtered_audio / max_val * 0.95
    
    if not output_path:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            output_path = tmp.name
    
    sf.write(output_path, filtered_audio, sample_rate)
    return output_path


def _find_rnnoise_binary() -> Optional[str]:
    """
    Find RNNoise binary (rnnoise_demo) in common locations.
    """
    possible_paths = [
        "rnnoise_demo",
        "rnnoise_demo.exe",
        "./rnnoise/rnnoise_demo",
        "/usr/local/bin/rnnoise_demo",
        "/usr/bin/rnnoise_demo",
    ]
    
    for path in possible_paths:
        if os.path.exists(path) or _command_exists(path):
            return path
    
    return None


def _command_exists(cmd: str) -> bool:
    """Check if a command exists in PATH."""
    try:
        subprocess.run(
            [cmd, "--help"],
            capture_output=True,
            timeout=2
        )
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def compute_snr(
    reference_path: str,
    noisy_path: str,
    sample_rate: int = 16000
) -> float:
    """
    Compute Signal-to-Noise Ratio (SNR) in dB.
    
    Args:
        reference_path: Path to clean reference audio
        noisy_path: Path to noisy audio
        sample_rate: Sample rate for loading audio
    
    Returns:
        SNR in dB
    """
    ref_audio, _ = librosa.load(reference_path, sr=sample_rate, mono=True)
    noisy_audio, _ = librosa.load(noisy_path, sr=sample_rate, mono=True)
    
    # Ensure same length
    min_len = min(len(ref_audio), len(noisy_audio))
    ref_audio = ref_audio[:min_len]
    noisy_audio = noisy_audio[:min_len]
    
    # Compute noise (difference)
    noise = noisy_audio - ref_audio
    
    # Compute power
    signal_power = np.mean(ref_audio ** 2)
    noise_power = np.mean(noise ** 2)
    
    if noise_power == 0:
        return float('inf')
    
    snr_db = 10 * np.log10(signal_power / noise_power)
    return snr_db


def generate_spectrogram(
    audio_path: str,
    output_path: str,
    sample_rate: int = 16000
):
    """
    Generate and save spectrogram image.
    
    Args:
        audio_path: Path to audio file
        output_path: Path to save spectrogram image
        sample_rate: Sample rate for loading
    """
    try:
        import matplotlib.pyplot as plt
        
        audio, sr = librosa.load(audio_path, sr=sample_rate, mono=True)
        
        # Compute spectrogram
        D = librosa.stft(audio)
        S_db = librosa.amplitude_to_db(np.abs(D), ref=np.max)
        
        # Plot
        plt.figure(figsize=(12, 6))
        librosa.display.specshow(
            S_db,
            x_axis='time',
            y_axis='hz',
            sr=sr
        )
        plt.colorbar(format='%+2.0f dB')
        plt.title(f'Spectrogram: {Path(audio_path).name}')
        plt.tight_layout()
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
        
    except ImportError:
        print("Warning: matplotlib not available. Cannot generate spectrogram.")
    except Exception as e:
        print(f"Error generating spectrogram: {e}")

