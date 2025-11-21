"""
LLM Post-Correction Module: Domain-specific transcript correction using local LLM.
Supports Ollama and HuggingFace transformers backends.
"""
import os
import json
import re
from typing import List, Dict, Optional
import requests


# Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1"
_DEFAULT_OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
# Default model - can be overridden via LLM_MODEL environment variable
# User's preferred model: llama3.1:8b-instruct-q4_K_M
DEFAULT_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b-instruct-q4_K_M")  

# Simple safety guardrail patterns to prevent processing highly sensitive content
_GUARDRAIL_PATTERNS = {
    "credit card numbers": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "US social security numbers": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "API keys or tokens": re.compile(r"\b(sk-[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z-_]{35})\b"),
    "email addresses": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}


def _detect_guardrail_violation(text: str) -> Optional[str]:
    """
    Return a descriptive guardrail message if sensitive patterns are detected.
    """
    if not text:
        return None
    lowered = text.lower()
    if any(flag in lowered for flag in ["bomb", "weaponized agent", "explosive blueprint"]):
        return "Safety hold: transcript appears to describe highly sensitive weaponization content."
    for label, pattern in _GUARDRAIL_PATTERNS.items():
        if pattern.search(text):
            return f"Safety hold: detected potential {label}. Remove/redact sensitive data before correction."
    return None


def _default_explanation(original: str, corrected: str, changes: List[Dict[str, str]]) -> str:
    """
    Build a fallback explanation string when the LLM does not return one.
    """
    if not corrected.strip() or corrected.strip().lower() == original.strip().lower():
        return "No corrections were required; transcript already matched the requested format."
    if not changes:
        return "The transcript was lightly cleaned for casing/punctuation; no word-level edits reported."
    highlights = ", ".join(
        f"{c.get('original','?')}→{c.get('corrected','?')}" for c in changes[:3]
    )
    return f"Applied targeted fixes ({highlights}) while preserving supplied domain terminology."


def _resolve_openrouter_key(explicit: Optional[str] = None) -> str:
    """
    Resolve OpenRouter API key from explicit value or latest environment.
    """
    if explicit and explicit.strip():
        return explicit.strip()
    # Re-read environment every time in case callers set it dynamically
    return os.getenv("OPENROUTER_API_KEY", _DEFAULT_OPENROUTER_API_KEY)


def correct_transcript(
    raw_transcript: str,
    domain_terms: Optional[List[str]] = None,
    backend: str = "ollama",
    model_name: Optional[str] = None,
    openrouter_api_key: Optional[str] = None
) -> Dict[str, any]:
    """
    Correct transcript using LLM with domain-specific terms.
    
    Args:
        raw_transcript: Raw ASR transcript to correct
        domain_terms: List of domain-specific terms to prioritize
        backend: Backend to use ('ollama' or 'huggingface')
        model_name: Model name (overrides default)
    
    Returns:
        Dictionary with:
            - corrected_transcript: Corrected text
            - changes: List of changes made
            - confidence: Optional confidence score
    """
    if not raw_transcript or not raw_transcript.strip():
        return {
            "corrected_transcript": "",
            "changes": [],
            "confidence": 0.0,
            "explanation": "Transcript empty, nothing to correct.",
            "safety_flag": False
        }

    guardrail_trigger = _detect_guardrail_violation(raw_transcript)
    if guardrail_trigger:
        return {
            "corrected_transcript": raw_transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": guardrail_trigger,
            "safety_flag": True
        }
    
    domain_terms = domain_terms or []
    
    if backend == "ollama":
        return _correct_with_ollama(raw_transcript, domain_terms, model_name)
    elif backend == "openrouter":
        return _correct_with_openrouter(
            raw_transcript,
            domain_terms,
            model_name,
            openrouter_api_key
        )
    elif backend == "huggingface":
        return _correct_with_huggingface(raw_transcript, domain_terms, model_name)
    else:
        raise ValueError(f"Unknown backend: {backend}. Use 'ollama', 'openrouter', or 'huggingface'")


def _correct_with_ollama(
    transcript: str,
    domain_terms: List[str],
    model_name: Optional[str]
) -> Dict[str, any]:
    """
    Correct transcript using Ollama API.
    """
    model = model_name or DEFAULT_MODEL
    
    # Build prompt
    prompt = _build_correction_prompt(transcript, domain_terms)
    
    try:
        # Call Ollama API
        url = f"{OLLAMA_BASE_URL}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,  
                "top_p": 0.9
            }
        }
        
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        response_text = result.get("response", "").strip()
        
        # Parse JSON response with domain terms
        corrected_data = _parse_llm_response(response_text, transcript, domain_terms)
        
        return corrected_data
    
    except requests.exceptions.RequestException as e:
        print(f"Warning: Ollama API error: {e}. Returning original transcript.")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "Ollama API error prevented correction; returning original transcript.",
            "safety_flag": False
        }
    except Exception as e:
        print(f"Warning: Correction error: {e}. Returning original transcript.")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "Unexpected correction error; review logs for details.",
            "safety_flag": False
        }


def _correct_with_huggingface(
    transcript: str,
    domain_terms: List[str],
    model_name: Optional[str]
) -> Dict[str, any]:
    """
    Correct transcript using HuggingFace transformers (local).
    """
    try:
        from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer
        import torch
        
        model_name = model_name or "microsoft/DialoGPT-small"  
        
        # Load model and tokenizer
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name)
        
        # Build prompt
        prompt = _build_correction_prompt(transcript, domain_terms)
        
        # Generate
        inputs = tokenizer.encode(prompt, return_tensors="pt")
        with torch.no_grad():
            outputs = model.generate(
                inputs,
                max_length=inputs.shape[1] + 100,
                temperature=0.3,
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id
            )
        
        response_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Parse response with domain terms
        corrected_data = _parse_llm_response(response_text, transcript, domain_terms)
        
        return corrected_data
    
    except ImportError:
        print("Warning: HuggingFace transformers not installed. Install with: pip install transformers torch")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "Transformers dependencies missing; install transformers + torch to enable local HF correction.",
            "safety_flag": False
        }
    except Exception as e:
        print(f"Warning: HuggingFace correction error: {e}. Returning original transcript.")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "Unexpected HF correction error; see server logs.",
            "safety_flag": False
        }


def _build_correction_prompt(
    transcript: str,
    domain_terms: List[str]
) -> str:
    """
    Build prompt for LLM correction with emphasis on preserving domain terms.
    """
    if domain_terms:
        terms_list = "\n".join([f"  - {term}" for term in domain_terms])
        terms_instruction = f"""
CRITICAL: The following are VALID domain-specific terms that MUST be preserved exactly as provided:
{terms_list}

IMPORTANT RULES:
1. If the transcript contains a word that sounds similar to a domain term (e.g., "acme" sounds like "acute"), 
   but the domain term list includes it, KEEP the domain term version.
2. Only correct obvious ASR errors (e.g., "a c m e" → "ACME", "teh" → "the").
3. DO NOT change valid domain terms to common words (e.g., "ACME" should NOT become "acute").
4. If unsure whether a word is a domain term, check the domain terms list above first.
"""
    else:
        terms_instruction = "\nNote: No domain-specific terms provided. Correct only obvious ASR errors."
        terms_list = "none"
    
    safety_rules = """
SAFETY REQUIREMENTS:
1. Never invent diagnoses, PHI, or policy violations not present in the transcript.
2. Flag (in the explanation) if the transcript contains self-harm, violence, or regulatory violations.
3. Do not remove domain terms unless they are clearly incorrect, and call out preserved jargon in the explanation.
"""

    prompt = f"""You are a transcript correction assistant. Your task is to correct ASR (Automatic Speech Recognition) errors while PRESERVING domain-specific terminology and briefly explaining the changes made.

{terms_instruction}
{safety_rules}

Raw transcript to correct: "{transcript}"

Instructions:
- Fix obvious ASR errors (misspellings, word breaks, homophones that are clearly wrong)
- PRESERVE domain-specific terms exactly as they appear in the domain terms list
- Provide a short explanation summarizing the most important corrections and whether safety concerns were spotted
- Only make changes when you are certain it's an ASR error, not a domain term

Output ONLY a JSON object with this exact format:
{{
  "corrected_transcript": "the corrected text here",
  "explanation": "2 sentence overview of the adjustments and any safety observations.",
  "changes": [
    {{"original": "word1", "corrected": "word2", "reason": "ASR error - fixed spelling"}},
    {{"original": "a c m e", "corrected": "ACME", "reason": "ASR error - word break"}}
  ]
}}

If no corrections are needed, return the original transcript with an empty changes array but still provide an explanation that confirms no edits were necessary.
Output only the JSON, no other text:"""
    
    return prompt


def _enforce_domain_terms(
    corrected_text: str,
    original_text: str,
    domain_terms: List[str]
) -> str:
    """
    Post-process corrected text to ensure domain terms are preserved.
    This is a safety check in case LLM incorrectly changes domain terms.
    """
    if not domain_terms:
        return corrected_text
    
    original_lower = original_text.lower()
    corrected_lower = corrected_text.lower()
    
    # Build a map of domain terms and their common mis-transcriptions
    # This helps catch cases where ASR/LLM changes domain terms
    for term in domain_terms:
        term_lower = term.lower()
        
        # If domain term appears in original transcript
        if term_lower in original_lower:
            # Check if it's missing or changed in corrected
            if term_lower not in corrected_lower:
                # Common mis-transcriptions for domain terms
                # These are words that sound similar but are wrong
                # Map domain term -> list of common mistakes
                common_mistakes = {
                    "acme": ["acute", "acne", "a c m e", "a cme", "a c m", "ac me"],
                }
                
                # Get potential mistakes for this term
                mistakes = common_mistakes.get(term_lower, [])
                
                # Also check for word boundaries - "acme" might be split
                # Try to find and replace
                found_replacement = False
                for mistake in mistakes:
                    if mistake in corrected_lower:
                        # Use word boundary to avoid partial matches
                        pattern = r'\b' + re.escape(mistake) + r'\b'
                        corrected_text = re.sub(
                            pattern,
                            term,
                            corrected_text,
                            flags=re.IGNORECASE
                        )
                        found_replacement = True
                        break
                
                # If still not found, check for partial matches at word boundaries
                if not found_replacement:
                    # Look for any word that might be the domain term
                    words_in_corrected = corrected_lower.split()
                    words_in_original = original_lower.split()
                    
                    # Find position of domain term in original
                    for i, word in enumerate(words_in_original):
                        if term_lower in word:
                            # Check corresponding position in corrected
                            if i < len(words_in_corrected):
                                if term_lower not in words_in_corrected[i]:
                                    # Replace the word at this position
                                    corrected_words = corrected_text.split()
                                    if i < len(corrected_words):
                                        corrected_words[i] = term
                                        corrected_text = " ".join(corrected_words)
                                        break
    
    return corrected_text


def _parse_llm_response(
    response_text: str,
    original_transcript: str,
    domain_terms: Optional[List[str]] = None
) -> Dict[str, any]:
    """
    Parse LLM response and extract corrected transcript.
    """
    domain_terms = domain_terms or []
    
    # Try to extract JSON from response
    json_match = re.search(r'\{[^{}]*"corrected_transcript"[^{}]*\}', response_text, re.DOTALL)
    
    if json_match:
        try:
            json_str = json_match.group(0)
            data = json.loads(json_str)
            corrected = data.get("corrected_transcript", original_transcript)
            changes = data.get("changes", [])
            explanation = data.get("explanation")
            
            # Enforce domain terms preservation
            corrected = _enforce_domain_terms(corrected, original_transcript, domain_terms)
            explanation = explanation or _default_explanation(original_transcript, corrected, changes)
            
            return {
                "corrected_transcript": corrected,
                "changes": changes,
                "confidence": 0.8,
                "explanation": explanation,
                "safety_flag": False
            }
        except json.JSONDecodeError:
            pass
    
    # Fallback: look for corrected text in quotes or after "corrected_transcript"
    corrected_match = re.search(
        r'"corrected_transcript"\s*:\s*"([^"]+)"',
        response_text
    )
    
    if corrected_match:
        corrected = corrected_match.group(1)
        # Enforce domain terms
        corrected = _enforce_domain_terms(corrected, original_transcript, domain_terms)
        explanation = _default_explanation(original_transcript, corrected, [])
        return {
            "corrected_transcript": corrected,
            "changes": [],
            "confidence": 0.6,
            "explanation": explanation,
            "safety_flag": False
        }
    
    # Last resort: use response as-is if it looks like corrected text
    cleaned = response_text.strip()
    if len(cleaned) > len(original_transcript) * 0.5:  # Reasonable length
        cleaned = _enforce_domain_terms(cleaned, original_transcript, domain_terms)
        explanation = _default_explanation(original_transcript, cleaned, [])
        return {
            "corrected_transcript": cleaned,
            "changes": [],
            "confidence": 0.4,
            "explanation": explanation,
            "safety_flag": False
        }
    
    # Return original if parsing fails
    return {
        "corrected_transcript": original_transcript,
        "changes": [],
        "confidence": 0.0,
        "explanation": "Unable to parse LLM response; original transcript returned.",
        "safety_flag": False
    }


def simple_correction(
    transcript: str,
    domain_terms: List[str]
) -> str:
    """
    Simple rule-based correction (fallback when LLM unavailable).
    Performs basic domain term replacement.
    """
    corrected = transcript
    
    # Simple word replacement for domain terms
    for term in domain_terms:
        # Try fuzzy matching (case-insensitive)
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        corrected = pattern.sub(term, corrected)
    
    return corrected


def check_ollama_available() -> bool:
    """
    Check if Ollama is available and running.
    """
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False


def list_ollama_models() -> List[str]:
    """
    List available Ollama models.
    """
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
    except:
        pass
    return []


def _correct_with_openrouter(
    transcript: str,
    domain_terms: List[str],
    model_name: Optional[str],
    api_key: Optional[str] = None
) -> Dict[str, any]:
    """
    Correct transcript using OpenRouter API.
    """
    key = _resolve_openrouter_key(api_key)
    if not key:
        raise ValueError("OPENROUTER_API_KEY environment variable not set")
    
    model = model_name or "openai/gpt-3.5-turbo"
    
    # Build prompt
    prompt = _build_correction_prompt(transcript, domain_terms)
    
    try:
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/voxbridge",  # Optional: for OpenRouter analytics
            "X-Title": "VoxBridge"  # Optional: for OpenRouter analytics
        }
        
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 500
        }
        
        response = requests.post(
            f"{OPENROUTER_API_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        
        result = response.json()
        response_text = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        
        # Parse JSON response with domain terms
        corrected_data = _parse_llm_response(response_text, transcript, domain_terms)
        
        return corrected_data
    
    except requests.exceptions.RequestException as e:
        print(f"Warning: OpenRouter API error: {e}. Returning original transcript.")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "OpenRouter API error prevented correction; using original transcript.",
            "safety_flag": False
        }
    except Exception as e:
        print(f"Warning: OpenRouter correction error: {e}. Returning original transcript.")
        return {
            "corrected_transcript": transcript,
            "changes": [],
            "confidence": 0.0,
            "explanation": "Unexpected OpenRouter correction error; see logs for details.",
            "safety_flag": False
        }


def list_openrouter_models(api_key: Optional[str] = None) -> List[Dict[str, any]]:
    """
    Fetch available models from OpenRouter dynamically.
    
    Args:
        api_key: OpenRouter API key (if not set via env var)
    
    Returns:
        List of model dictionaries with id, name, context_length, etc.
    """
    key = _resolve_openrouter_key(api_key)
    if not key:
        return []
    
    try:
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(
            f"{OPENROUTER_API_URL}/models",
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        
        data = response.json()
        models = data.get("data", [])
        
        # Filter and format models
        formatted_models = []
        for model in models:
            model_id = model.get("id", "")
            name = model.get("name", model_id)
            context_length = model.get("context_length", 0)
            
            formatted_models.append({
                "id": model_id,
                "name": name,
                "context_length": context_length,
                "description": model.get("description", "")
            })
        
        # Sort by name
        formatted_models.sort(key=lambda x: x["name"])
        
        return formatted_models
    
    except Exception as e:
        print(f"Error fetching OpenRouter models: {e}")
        return []


def get_free_openrouter_models() -> List[str]:
    """
    Get list of free OpenRouter models for testing.
    These models typically have rate limits but are free to use.
    """
    # Common free models on OpenRouter
    free_models = [
        "meta-llama/llama-3.2-3b-instruct:free",
        "google/gemini-flash-1.5-8b:free",
        "mistralai/mistral-7b-instruct:free",
        "openchat/openchat-7b:free",
    ]
    return free_models
