"""
Word Error Rate (WER) computation for transcript evaluation.
Compares reference transcripts with hypothesis transcripts.
"""
import argparse
import sys
from pathlib import Path
from typing import List, Tuple
import jiwer


def compute_wer(
    reference: str,
    hypothesis: str,
    normalize: bool = True
) -> Tuple[float, dict]:
    """
    Compute Word Error Rate between reference and hypothesis.
    
    Args:
        reference: Reference (ground truth) transcript
        hypothesis: Hypothesis (ASR output) transcript
        normalize: Whether to normalize text (default: True)
    
    Returns:
        Tuple of (WER, metrics_dict)
        metrics_dict contains: wer, substitutions, insertions, deletions, hits
    """
    if normalize:
        reference = jiwer.Compose([
            jiwer.ToLowerCase(),
            jiwer.RemovePunctuation(),
            jiwer.RemoveMultipleSpaces(),
            jiwer.Strip()
        ])(reference)
        
        hypothesis = jiwer.Compose([
            jiwer.ToLowerCase(),
            jiwer.RemovePunctuation(),
            jiwer.RemoveMultipleSpaces(),
            jiwer.Strip()
        ])(hypothesis)
    
    # Compute WER
    transformation = jiwer.Compose([
        jiwer.ToLowerCase(),
        jiwer.RemovePunctuation(),
        jiwer.RemoveMultipleSpaces(),
        jiwer.Strip()
    ])
    
    measures = jiwer.compute_measures(
        reference,
        hypothesis,
        truth_transform=transformation,
        hypothesis_transform=transformation
    )
    
    wer = measures['wer']
    
    metrics = {
        'wer': wer,
        'substitutions': measures['substitutions'],
        'insertions': measures['insertions'],
        'deletions': measures['deletions'],
        'hits': measures['hits'],
        'total_words': measures['substitutions'] + measures['deletions'] + measures['hits']
    }
    
    return wer, metrics


def compute_wer_from_files(
    reference_path: str,
    hypothesis_path: str,
    normalize: bool = True
) -> Tuple[float, dict]:
    """
    Compute WER from reference and hypothesis files.
    
    Args:
        reference_path: Path to reference transcript file
        hypothesis_path: Path to hypothesis transcript file
        normalize: Whether to normalize text
    
    Returns:
        Tuple of (WER, metrics_dict)
    """
    with open(reference_path, 'r', encoding='utf-8') as f:
        reference = f.read().strip()
    
    with open(hypothesis_path, 'r', encoding='utf-8') as f:
        hypothesis = f.read().strip()
    
    return compute_wer(reference, hypothesis, normalize)


def compute_wer_batch(
    reference_list: List[str],
    hypothesis_list: List[str],
    normalize: bool = True
) -> Tuple[float, List[dict]]:
    """
    Compute WER for a batch of transcripts.
    
    Args:
        reference_list: List of reference transcripts
        hypothesis_list: List of hypothesis transcripts
        normalize: Whether to normalize text
    
    Returns:
        Tuple of (average_WER, list_of_metrics_dicts)
    """
    if len(reference_list) != len(hypothesis_list):
        raise ValueError("Reference and hypothesis lists must have same length")
    
    all_metrics = []
    total_wer = 0.0
    
    for ref, hyp in zip(reference_list, hypothesis_list):
        wer, metrics = compute_wer(ref, hyp, normalize)
        all_metrics.append(metrics)
        total_wer += wer
    
    avg_wer = total_wer / len(reference_list) if reference_list else 0.0
    
    return avg_wer, all_metrics


def main():
    """CLI entry point for WER computation."""
    parser = argparse.ArgumentParser(
        description="Compute Word Error Rate (WER) between reference and hypothesis transcripts"
    )
    parser.add_argument(
        "--ref",
        required=True,
        help="Path to reference transcript file"
    )
    parser.add_argument(
        "--hyp",
        required=True,
        help="Path to hypothesis transcript file"
    )
    parser.add_argument(
        "--no-normalize",
        action="store_true",
        help="Disable text normalization"
    )
    parser.add_argument(
        "--output",
        help="Optional output file for detailed metrics (JSON)"
    )
    
    args = parser.parse_args()
    
    # Check files exist
    if not Path(args.ref).exists():
        print(f"Error: Reference file not found: {args.ref}", file=sys.stderr)
        sys.exit(1)
    
    if not Path(args.hyp).exists():
        print(f"Error: Hypothesis file not found: {args.hyp}", file=sys.stderr)
        sys.exit(1)
    
    # Compute WER
    try:
        wer, metrics = compute_wer_from_files(
            args.ref,
            args.hyp,
            normalize=not args.no_normalize
        )
        
        # Print results
        print(f"Word Error Rate (WER): {wer:.4f} ({wer*100:.2f}%)")
        print(f"\nDetailed Metrics:")
        print(f"  Substitutions: {metrics['substitutions']}")
        print(f"  Insertions: {metrics['insertions']}")
        print(f"  Deletions: {metrics['deletions']}")
        print(f"  Hits (correct): {metrics['hits']}")
        print(f"  Total words: {metrics['total_words']}")
        
        # Save to file if requested
        if args.output:
            import json
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump({
                    'wer': wer,
                    'metrics': metrics
                }, f, indent=2)
            print(f"\nMetrics saved to: {args.output}")
    
    except Exception as e:
        print(f"Error computing WER: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

