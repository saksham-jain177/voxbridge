# LLM Correction Module

Domain-specific transcript correction using local LLM (Ollama or HuggingFace).

## Setup

### Option 1: Ollama (Recommended)

1. **Install Ollama:**
   - Download from https://ollama.ai
   - Or: `curl https://ollama.ai/install.sh | sh`

2. **Pull a model:**
   ```bash
   ollama pull llama2
   # or
   ollama pull mistral
   # or
   ollama pull phi
   ```

3. **Start Ollama (if not running as service):**
   ```bash
   ollama serve
   ```

4. **Set environment variable (optional):**
   ```bash
   export OLLAMA_BASE_URL=http://localhost:11434
   export LLM_MODEL=llama2
   ```

### Option 2: HuggingFace Transformers

```bash
pip install transformers torch
```

Note: Requires significant RAM/VRAM for larger models. Consider quantized models.

## Usage

### Basic Correction

```python
from correction.llm_corrector import correct_transcript

raw_text = "the patient has a c m e condition"
domain_terms = ["ACME", "condition"]

result = correct_transcript(
    raw_text,
    domain_terms=domain_terms,
    backend="ollama",
    model_name="llama2"
)

print(f"Corrected: {result['corrected_transcript']}")
print(f"Changes: {result['changes']}")
```

### Check Availability

```python
from correction.llm_corrector import check_ollama_available, list_ollama_models

if check_ollama_available():
    models = list_ollama_models()
    print(f"Available models: {models}")
```

### Simple Fallback

```python
from correction.llm_corrector import simple_correction

corrected = simple_correction("raw text", ["ACME", "termX"])
```

## Prompt Engineering

The module uses a structured prompt that:
1. Instructs the LLM to correct ASR errors
2. Prioritizes domain-specific terms
3. Requests JSON output with changes list

You can customize the prompt in `_build_correction_prompt()`.

## Model Recommendations

- **Small/CPU**: `phi`, `tinyllama`
- **Balanced**: `llama2:7b`, `mistral:7b`
- **Better quality**: `llama2:13b`, `mistral:13b`

## Notes

- Ollama is preferred for ease of use and local inference
- HuggingFace requires more setup but offers more control
- Temperature set to 0.3 for deterministic corrections
- Timeout set to 60 seconds for generation
- Falls back to original transcript on errors

