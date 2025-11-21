# ASR Module

Multi-language Automatic Speech Recognition using Whisper.

## Installation

```bash
pip install openai-whisper
```

For GPU support (optional):
```bash
pip install openai-whisper torch torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## Usage

### Basic Transcription

```python
from asr.whisper_wrapper import transcribe_audio, detect_language

# Transcribe with auto language detection
text = transcribe_audio("audio.wav", model_name="base")

# Detect language first
lang = detect_language("audio.wav")
print(f"Detected language: {lang}")

# Transcribe with specific language
text = transcribe_audio("audio.wav", language="en", model_name="base")
```

### With Metadata

```python
from asr.whisper_wrapper import transcribe_with_metadata

result = transcribe_with_metadata("audio.wav")
print(f"Text: {result['text']}")
print(f"Language: {result['language']}")
print(f"Segments: {result['segments']}")
```

## Model Sizes

- `tiny`: Fastest, lowest accuracy (~39M params)
- `base`: Balanced (default, ~74M params)
- `small`: Better accuracy (~244M params)
- `medium`: High accuracy (~769M params)
- `large`: Best accuracy (~1550M params)

## Language Support

Whisper supports 99 languages. Common codes:
- `en`: English
- `es`: Spanish
- `hi`: Hindi
- `fr`: French
- `de`: German
- `zh`: Chinese

See `get_supported_languages()` for full list.

## Alternatives

### VOSK

For offline, lightweight ASR:

```bash
pip install vosk
# Download model from https://alphacephei.com/vosk/models
```

```python
from asr.whisper_wrapper import transcribe_with_vosk
text = transcribe_with_vosk("audio.wav", model_path="./vosk-model-en-us-0.22")
```

### Wav2Vec2 (HuggingFace)

```python
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC
import torch
import soundfile as sf

processor = Wav2Vec2Processor.from_pretrained("facebook/wav2vec2-base-960h")
model = Wav2Vec2ForCTC.from_pretrained("facebook/wav2vec2-base-960h")

audio, sr = sf.read("audio.wav")
inputs = processor(audio, sampling_rate=sr, return_tensors="pt")
with torch.no_grad():
    logits = model(inputs.input_values).logits
predicted_ids = torch.argmax(logits, dim=-1)
transcription = processor.decode(predicted_ids[0])
```

## Notes

- Default sample rate: 16kHz (Whisper resamples automatically)
- Models are downloaded on first use (~500MB for base model)
- GPU acceleration recommended for larger models
- Language detection uses tiny model for speed

