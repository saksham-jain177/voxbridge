"""
Signal-to-Noise Ratio (SNR) computation for audio quality evaluation.
Compares clean reference audio with noisy/processed audio.
"""
import argparse
import sys
from pathlib import Path
import numpy as np
import librosa
import soundfile as sf


def compute_snr(
    reference_path: str,
    noisy_path: str,
    sample_rate: int = 16000
) -> float:
    """
    Compute Signal-to-Noise Ratio (SNR) in dB.
    
    Args:
        reference_path: Path to clean reference audio
        noisy_path: Path to noisy/processed audio
        sample_rate: Sample rate for loading audio
    
    Returns:
        SNR in dB
    """
    # Load audio files
    ref_audio, sr_ref = librosa.load(reference_path, sr=sample_rate, mono=True)
    noisy_audio, sr_noisy = librosa.load(noisy_path, sr=sample_rate, mono=True)
    
    # Ensure same length
    min_len = min(len(ref_audio), len(noisy_audio))
    ref_audio = ref_audio[:min_len]
    noisy_audio = noisy_audio[:min_len]
    
    # Compute noise (difference between noisy and reference)
    noise = noisy_audio - ref_audio
    
    # Compute power
    signal_power = np.mean(ref_audio ** 2)
    noise_power = np.mean(noise ** 2)
    
    if noise_power == 0:
        return float('inf')
    
    # Compute SNR in dB
    snr_db = 10 * np.log10(signal_power / noise_power)
    return snr_db


def compute_snr_improvement(
    original_snr: float,
    processed_snr: float
) -> float:
    """
    Compute SNR improvement (delta) in dB.
    
    Args:
        original_snr: SNR before processing (dB)
        processed_snr: SNR after processing (dB)
    
    Returns:
        SNR improvement in dB
    """
    return processed_snr - original_snr


def compute_snr_segmental(
    reference_path: str,
    noisy_path: str,
    segment_length: int = 1024,
    sample_rate: int = 16000
) -> Tuple[float, List[float]]:
    """
    Compute segmental SNR (average SNR over segments).
    
    Args:
        reference_path: Path to clean reference audio
        noisy_path: Path to noisy audio
        segment_length: Length of each segment in samples
        sample_rate: Sample rate
    
    Returns:
        Tuple of (average_SNR, list_of_segment_SNRs)
    """
    ref_audio, _ = librosa.load(reference_path, sr=sample_rate, mono=True)
    noisy_audio, _ = librosa.load(noisy_path, sr=sample_rate, mono=True)
    
    min_len = min(len(ref_audio), len(noisy_audio))
    ref_audio = ref_audio[:min_len]
    noisy_audio = noisy_audio[:min_len]
    
    noise = noisy_audio - ref_audio
    
    segment_snrs = []
    
    for i in range(0, min_len - segment_length, segment_length):
        ref_seg = ref_audio[i:i+segment_length]
        noise_seg = noise[i:i+segment_length]
        
        signal_power = np.mean(ref_seg ** 2)
        noise_power = np.mean(noise_seg ** 2)
        
        if noise_power > 0:
            snr = 10 * np.log10(signal_power / noise_power)
            segment_snrs.append(snr)
    
    avg_snr = np.mean(segment_snrs) if segment_snrs else 0.0
    
    return avg_snr, segment_snrs


def main():
    """CLI entry point for SNR computation."""
    parser = argparse.ArgumentParser(
        description="Compute Signal-to-Noise Ratio (SNR) between reference and noisy audio"
    )
    parser.add_argument(
        "--ref",
        required=True,
        help="Path to clean reference audio file"
    )
    parser.add_argument(
        "--noisy",
        required=True,
        help="Path to noisy/processed audio file"
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=16000,
        help="Sample rate for audio loading (default: 16000)"
    )
    parser.add_argument(
        "--segmental",
        action="store_true",
        help="Compute segmental SNR (average over segments)"
    )
    parser.add_argument(
        "--segment-length",
        type=int,
        default=1024,
        help="Segment length for segmental SNR (default: 1024 samples)"
    )
    
    args = parser.parse_args()
    
    # Check files exist
    if not Path(args.ref).exists():
        print(f"Error: Reference file not found: {args.ref}", file=sys.stderr)
        sys.exit(1)
    
    if not Path(args.noisy).exists():
        print(f"Error: Noisy file not found: {args.noisy}", file=sys.stderr)
        sys.exit(1)
    
    try:
        if args.segmental:
            avg_snr, segment_snrs = compute_snr_segmental(
                args.ref,
                args.noisy,
                args.segment_length,
                args.sample_rate
            )
            print(f"Segmental SNR: {avg_snr:.2f} dB")
            print(f"Number of segments: {len(segment_snrs)}")
            print(f"SNR range: {min(segment_snrs):.2f} - {max(segment_snrs):.2f} dB")
        else:
            snr = compute_snr(args.ref, args.noisy, args.sample_rate)
            if snr == float('inf'):
                print("SNR: ∞ dB (no noise detected)")
            else:
                print(f"SNR: {snr:.2f} dB")
    
    except Exception as e:
        print(f"Error computing SNR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    from typing import Tuple
    main()

