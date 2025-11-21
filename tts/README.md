# TTS Module

Text-to-Speech synthesis using Coqui TTS with voice cloning support.

## Installation

### Coqui TTS (Recommended)

```bash
pip install TTS
```

For GPU support:
```bash
pip install TTS torch torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Alternative: System TTS (Fallback)

```bash
pip install pyttsx3  # Offline, uses system TTS
# or
pip install gtts  # Online, uses Google TTS API
```

## Usage

### Basic Synthesis

```python
from tts.synthesize import synthesize_text

output_path = synthesize_text(
    "Hello, this is a test.",
    language="en"
)
print(f"Audio saved to: {output_path}")
```

### With Custom Voice Model

```python
output_path = synthesize_text(
    "Hello world",
    language="en",
    voice_model_path="./models/my_voice_model.pth"
)
```

### Multi-Language

```python
# Spanish
output_path = synthesize_text("Hola mundo", language="es")

# French
output_path = synthesize_text("Bonjour le monde", language="fr")
```

### Fallback TTS

```python
from tts.synthesize import synthesize_with_fallback

output_path = synthesize_with_fallback(
    "Hello world",
    language="en"
)
```

## Voice Cloning

### Quick Start (Few-Shot)

1. **Collect voice samples:**
   - 1-5 minutes of clean audio
   - Single speaker
   - 16kHz sample rate recommended

2. **Use Coqui TTS voice cloning:**
   ```bash
   python -m TTS.bin.voice_conversion \
       --source_wav voice_sample.wav \
       --target_wav target_voice.wav
   ```

### Full Training

1. **Prepare dataset:**
   ```bash
   # Create metadata.csv with format:
   # audio_path|text|speaker_name
   # voice1.wav|Hello world|speaker1
   ```

2. **Run training script:**
   ```bash
   bash tts/coqui_train.sh --samples ./voice_samples --out ./models
   ```

3. **Or use Coqui TTS training directly:**
   ```bash
   python -m TTS.bin.train --config_path config.json
   ```

See Coqui TTS documentation for detailed training: https://github.com/coqui-ai/TTS

## Supported Languages

Coqui TTS supports many languages. Common ones:
- `en`: English
- `es`: Spanish
- `fr`: French
- `de`: German
- `it`: Italian
- `pt`: Portuguese
- `zh`: Chinese
- `ja`: Japanese
- `hi`: Hindi

## Model Selection

The module automatically selects appropriate models based on language. You can override by specifying `voice_model_path`.

## Notes

- Default sample rate: 22.05kHz (Coqui TTS standard)
- Models are downloaded on first use
- GPU recommended for faster synthesis
- Voice cloning requires 1-5 minutes of training audio minimum
- For production, consider fine-tuning on domain-specific data

## Alternatives

### Cloud TTS Services

- **Google Cloud TTS**: High quality, many voices
- **AWS Polly**: Good quality, pay-per-use
- **Azure TTS**: Neural voices, good quality
- **ElevenLabs**: High-quality voice cloning (paid)

### Local Alternatives

- **Festival**: Open-source, older
- **eSpeak**: Lightweight, many languages
- **Mimic3**: Mycroft's TTS engine

