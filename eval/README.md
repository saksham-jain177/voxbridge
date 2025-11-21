# Evaluation Module

Utilities for evaluating VoxBridge pipeline performance: WER and SNR computation.

## Word Error Rate (WER)

### Installation

```bash
pip install jiwer
```

### Usage

#### Command Line

```bash
# Basic usage
python eval/compute_wer.py --ref reference.txt --hyp hypothesis.txt

# Without normalization
python eval/compute_wer.py --ref reference.txt --hyp hypothesis.txt --no-normalize

# Save detailed metrics to JSON
python eval/compute_wer.py --ref reference.txt --hyp hypothesis.txt --output metrics.json
```

#### Python API

```python
from eval.compute_wer import compute_wer, compute_wer_from_files

# From strings
wer, metrics = compute_wer(
    reference="the patient has ACME condition",
    hypothesis="the patient has a c m e condition"
)
print(f"WER: {wer:.4f}")

# From files
wer, metrics = compute_wer_from_files("reference.txt", "hypothesis.txt")
print(f"WER: {wer:.4f}")
print(f"Substitutions: {metrics['substitutions']}")
print(f"Insertions: {metrics['insertions']}")
print(f"Deletions: {metrics['deletions']}")
```

### Output Format

```
Word Error Rate (WER): 0.2500 (25.00%)

Detailed Metrics:
  Substitutions: 2
  Insertions: 1
  Deletions: 0
  Hits (correct): 6
  Total words: 8
```

## Signal-to-Noise Ratio (SNR)

### Installation

```bash
pip install librosa soundfile numpy
```

### Usage

#### Command Line

```bash
# Basic SNR computation
python dsp/compute_snr.py --ref clean_audio.wav --noisy noisy_audio.wav

# With custom sample rate
python dsp/compute_snr.py --ref clean.wav --noisy noisy.wav --sample-rate 8000

# Segmental SNR (average over segments)
python dsp/compute_snr.py --ref clean.wav --noisy noisy.wav --segmental
```

#### Python API

```python
from dsp.compute_snr import compute_snr, compute_snr_improvement

# Compute SNR
snr = compute_snr("clean_ref.wav", "noisy.wav")
print(f"SNR: {snr:.2f} dB")

# Compute improvement
original_snr = 10.5
processed_snr = 18.2
improvement = compute_snr_improvement(original_snr, processed_snr)
print(f"SNR improvement: {improvement:.2f} dB")
```

### Output Format

```
SNR: 15.32 dB
```

## Evaluation Workflow

1. **Prepare test dataset:**
   - Collect audio samples with known transcripts
   - Include noisy samples for DSP evaluation
   - Include domain-specific terms for LLM correction

2. **Run pipeline:**
   ```bash
   # Process test audio
   curl -X POST -F "file=@test.wav" http://localhost:8000/transcribe_and_correct \
     -o result.json
   ```

3. **Compute metrics:**
   ```bash
   # Extract transcripts
   jq -r '.raw_transcript' result.json > raw.txt
   jq -r '.corrected_transcript' result.json > corrected.txt
   
   # Compute WER
   python eval/compute_wer.py --ref reference.txt --hyp raw.txt
   python eval/compute_wer.py --ref reference.txt --hyp corrected.txt
   
   # Compute SNR (if applicable)
   python dsp/compute_snr.py --ref clean.wav --noisy processed.wav
   ```

4. **Compare results:**
   - WER before vs after LLM correction
   - SNR before vs after DSP processing
   - Latency metrics from Prometheus/Grafana

## Sample Dataset Structure

```
eval/
├── sample_noisy/
│   ├── test1.wav
│   ├── test1_ref.txt
│   └── test2.wav
├── test.ref          # Reference transcripts
├── test.raw.hyp      # Raw ASR transcripts
└── test.corrected.hyp # Corrected transcripts
```

## Notes

- WER normalization: Converts to lowercase, removes punctuation
- SNR computation: Assumes same-length audio files
- Segmental SNR: Useful for non-stationary noise
- For production: Consider using more sophisticated metrics (e.g., BLEU, METEOR for semantic similarity)

