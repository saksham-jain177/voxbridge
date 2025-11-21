# DSP Module

Audio preprocessing module for noise suppression and echo cancellation.

## Dependencies

### RNNoise

RNNoise provides high-quality noise suppression. To use it:

1. **Build RNNoise from source:**
   ```bash
   git clone https://github.com/xiph/rnnoise.git
   cd rnnoise
   ./autogen.sh
   ./configure
   make
   ```
   
   The `rnnoise_demo` binary will be in the `examples/` directory.

2. **Or use pre-built binaries:**
   - Download from RNNoise releases
   - Place `rnnoise_demo` (or `rnnoise_demo.exe` on Windows) in your PATH or project root

3. **Python wrapper (alternative):**
   ```bash
   pip install rnnoise-python  # If available
   ```

### Python Libraries

```bash
pip install librosa soundfile scipy numpy
```

## Usage

```python
from dsp.rnnoise_proc import process_audio_dsp, compute_snr, generate_spectrogram

# Process audio
output_path = process_audio_dsp("input.wav", "output_clean.wav")

# Compute SNR improvement
snr_improvement = compute_snr("clean_ref.wav", "noisy.wav")

# Generate spectrogram
generate_spectrogram("input.wav", "spectrogram.png")
```

## Fallback

If RNNoise is not available, the module falls back to a simple high-pass filter for basic noise reduction.

## Notes

- Default sample rate: 16kHz (optimal for ASR)
- Supports mono audio only
- Output is normalized to prevent clipping

