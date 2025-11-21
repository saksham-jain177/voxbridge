"""
VoxBridge FastAPI Application
Main API orchestrating the voice pipeline: DSP -> ASR -> LLM Correction -> TTS
"""
import os
import tempfile
import time
import hashlib
from pathlib import Path
from typing import Optional, List, Dict
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from dotenv import load_dotenv

from cachetools import TTLCache
from threading import Lock

load_dotenv()

from api.metrics import (
    requests_total,
    errors_total,
    request_latency_seconds,
    pipeline_stage_inference_seconds,
    wer_before,
    wer_after,
    snr_improvement_db,
    active_requests,
    get_metrics
)

# Import pipeline modules (will be created)
try:
    from dsp.rnnoise_proc import process_audio_dsp
except ImportError:
    process_audio_dsp = None

try:
    from asr.whisper_wrapper import transcribe_audio, detect_language
except ImportError:
    transcribe_audio = None
    detect_language = None

try:
    from correction.llm_corrector import correct_transcript
except ImportError:
    correct_transcript = None

try:
    from tts.synthesize import synthesize_text
except ImportError:
    synthesize_text = None

try:
    from eval.compute_wer import compute_wer
except ImportError:
    compute_wer = None


class CorrectionRequest(BaseModel):
    domain_terms: Optional[List[str]] = []


TRANSCRIPTION_CACHE: TTLCache = TTLCache(maxsize=64, ttl=600)
TTS_CACHE: TTLCache = TTLCache(maxsize=32, ttl=600)
CACHE_LOCK = Lock()


def _parse_domain_terms(terms: Optional[str]) -> List[str]:
    if not terms:
        return []
    return [t.strip() for t in terms.split(",") if t.strip()]


def _build_cache_key(
    audio_hash: str,
    domain_terms: List[str],
    llm_backend: Optional[str],
    llm_model: Optional[str]
) -> str:
    normalized_terms = ",".join(sorted({term.lower() for term in domain_terms})) if domain_terms else ""
    backend = (llm_backend or "ollama").lower()
    model = (llm_model or "").lower()
    return f"{audio_hash}|{backend}|{model}|{normalized_terms}"


def _resolve_openrouter_key(provided: Optional[str]) -> Optional[str]:
    """Resolve OpenRouter API key from explicit value, env var, or None."""
    return provided or os.getenv("OPENROUTER_API_KEY")


def _audio_response(audio_bytes: bytes, filename: str = "output.wav") -> Response:
    """Return WAV audio as HTTP response."""
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=audio_bytes, media_type="audio/wav", headers=headers)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    # Startup
    print("🚀 VoxBridge API starting up...")
    yield
    # Shutdown
    print("👋 VoxBridge API shutting down...")


app = FastAPI(
    title="VoxBridge API",
    description="Zero-cost voice pipeline: DSP -> ASR -> LLM Correction -> TTS",
    version="0.1.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "VoxBridge",
        "version": "0.1.0",
        "status": "running",
        "endpoints": {
            "/process_audio": "POST - Full pipeline (DSP -> ASR -> Correction -> TTS)",
            "/transcribe_and_correct": "POST - ASR + LLM correction only",
            "/metrics": "GET - Prometheus metrics"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return get_metrics()


@app.post("/process_audio")
async def process_audio(
    file: UploadFile = File(...),
    domain_terms: Optional[str] = Form(None),
    llm_backend: Optional[str] = Form(None),
    llm_model: Optional[str] = Form(None),
    openrouter_api_key: Optional[str] = Form(None)
):
    """
    Full pipeline: Accepts audio file, processes through DSP -> ASR -> LLM Correction -> TTS.
    Returns synthesized audio file.
    """
    start_time = time.time()
    requests_total.labels(endpoint="/process_audio", method="POST").inc()
    active_requests.inc()

    try:
        content = await file.read()
        audio_hash = hashlib.sha256(content).hexdigest()
        terms = _parse_domain_terms(domain_terms)
        backend = (llm_backend or "ollama").lower()
        model = llm_model
        cache_key = _build_cache_key(audio_hash, terms, backend, model)

        with CACHE_LOCK:
            cached_audio = TTS_CACHE.get(cache_key)
        if cached_audio:
            latency = time.time() - start_time
            request_latency_seconds.labels(endpoint="/process_audio").observe(latency)
            active_requests.dec()
            return _audio_response(cached_audio)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_input:
            tmp_input.write(content)
            tmp_input_path = tmp_input.name

        output_path = None
        try:
            with CACHE_LOCK:
                cached_transcription = TRANSCRIPTION_CACHE.get(cache_key)

            if cached_transcription:
                transcription_payload = cached_transcription
                raw_transcript = transcription_payload.get("raw_transcript", "")
                corrected_transcript = transcription_payload.get("corrected_transcript", raw_transcript)
                detected_lang = transcription_payload.get("detected_language", "unknown")
            else:
                # Stage 1: DSP
                if process_audio_dsp:
                    stage_start = time.time()
                    dsp_output = process_audio_dsp(tmp_input_path)
                    pipeline_stage_inference_seconds.labels(stage="dsp").observe(
                        time.time() - stage_start
                    )
                    audio_path = dsp_output
                else:
                    audio_path = tmp_input_path

                # Stage 2: ASR
                if transcribe_audio:
                    stage_start = time.time()
                    raw_transcript = transcribe_audio(audio_path)
                    pipeline_stage_inference_seconds.labels(stage="asr").observe(
                        time.time() - stage_start
                    )
                else:
                    raw_transcript = "[ASR module not available]"

                # Stage 3: Language Detection
                if detect_language:
                    detected_lang = detect_language(audio_path)
                else:
                    detected_lang = "unknown"

                # Stage 4: LLM Correction
                if correct_transcript:
                    stage_start = time.time()
                    resolved_key = _resolve_openrouter_key(openrouter_api_key)
                    if backend == "openrouter" and not resolved_key:
                        raise HTTPException(
                            status_code=400,
                            detail="OPENROUTER_API_KEY is required for OpenRouter requests"
                        )

                    corrected_result = correct_transcript(
                        raw_transcript,
                        terms,
                        backend=backend,
                        model_name=model,
                        openrouter_api_key=resolved_key if backend == "openrouter" else None
                    )
                    pipeline_stage_inference_seconds.labels(stage="llm").observe(
                        time.time() - stage_start
                    )
                    corrected_transcript = corrected_result.get("corrected_transcript", raw_transcript)
                else:
                    corrected_result = {}
                    corrected_transcript = raw_transcript

                transcription_payload = {
                    "raw_transcript": raw_transcript,
                    "corrected_transcript": corrected_transcript,
                    "detected_language": detected_lang,
                    "changes": corrected_result.get("changes", []),
                    "explanation": corrected_result.get("explanation", ""),
                    "safety_flag": corrected_result.get("safety_flag", False)
                }

                with CACHE_LOCK:
                    TRANSCRIPTION_CACHE[cache_key] = transcription_payload

            # Stage 5: TTS
            if synthesize_text:
                stage_start = time.time()
                output_path = synthesize_text(corrected_transcript, transcription_payload.get("detected_language", "unknown"))
                pipeline_stage_inference_seconds.labels(stage="tts").observe(
                    time.time() - stage_start
                )
            else:
                raise HTTPException(
                    status_code=501,
                    detail="TTS module not available"
                )

            # Return synthesized audio
            if output_path and os.path.exists(output_path):
                with open(output_path, "rb") as audio_file:
                    audio_bytes = audio_file.read()
                with CACHE_LOCK:
                    TTS_CACHE[cache_key] = audio_bytes
                latency = time.time() - start_time
                request_latency_seconds.labels(endpoint="/process_audio").observe(latency)
                active_requests.dec()
                return _audio_response(audio_bytes)
            else:
                raise HTTPException(status_code=500, detail="TTS output not generated")

        finally:
            # Cleanup temp files
            if os.path.exists(tmp_input_path):
                os.unlink(tmp_input_path)

    except Exception as e:
        errors_total.labels(endpoint="/process_audio", error_type=type(e).__name__).inc()
        active_requests.dec()
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")


@app.post("/transcribe_and_correct")
async def transcribe_and_correct(
    file: UploadFile = File(...),
    domain_terms: Optional[str] = Form(None),
    llm_backend: Optional[str] = Form(None),
    llm_model: Optional[str] = Form(None),
    openrouter_api_key: Optional[str] = Form(None)
):
    """
    ASR + LLM Correction only. Returns JSON with raw transcript, corrected transcript, and metrics.
    """
    start_time = time.time()
    requests_total.labels(endpoint="/transcribe_and_correct", method="POST").inc()
    active_requests.inc()

    try:
        content = await file.read()
        audio_hash = hashlib.sha256(content).hexdigest()
        terms = _parse_domain_terms(domain_terms)
        backend = (llm_backend or "ollama").lower()
        model = llm_model
        cache_key = _build_cache_key(audio_hash, terms, backend, model)

        with CACHE_LOCK:
            cached_transcription = TRANSCRIPTION_CACHE.get(cache_key)
        if cached_transcription:
            latency = time.time() - start_time
            request_latency_seconds.labels(endpoint="/transcribe_and_correct").observe(latency)
            active_requests.dec()
            response_payload = {
                **cached_transcription,
                "wer_before": None,
                "wer_after": None,
                "latency_seconds": latency,
                "cache_hit": True
            }
            return JSONResponse(response_payload)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_input:
            tmp_input.write(content)
            tmp_input_path = tmp_input.name

        try:
            # Optional: DSP preprocessing
            if process_audio_dsp:
                stage_start = time.time()
                audio_path = process_audio_dsp(tmp_input_path)
                pipeline_stage_inference_seconds.labels(stage="dsp").observe(
                    time.time() - stage_start
                )
            else:
                audio_path = tmp_input_path

            # ASR
            if not transcribe_audio:
                raise HTTPException(status_code=501, detail="ASR module not available")

            stage_start = time.time()
            raw_transcript = transcribe_audio(audio_path)
            pipeline_stage_inference_seconds.labels(stage="asr").observe(
                time.time() - stage_start
            )

            # Language detection
            detected_lang = detect_language(audio_path) if detect_language else "unknown"

            # LLM Correction
            if not correct_transcript:
                raise HTTPException(status_code=501, detail="LLM correction module not available")

            stage_start = time.time()
            backend = (llm_backend or "ollama").lower()
            model = llm_model
            resolved_key = _resolve_openrouter_key(openrouter_api_key)
            if backend == "openrouter" and not resolved_key:
                raise HTTPException(
                    status_code=400,
                    detail="OPENROUTER_API_KEY is required for OpenRouter requests"
                )

            corrected_result = correct_transcript(
                raw_transcript,
                terms,
                backend=backend,
                model_name=model,
                openrouter_api_key=resolved_key if backend == "openrouter" else None
            )
            pipeline_stage_inference_seconds.labels(stage="llm").observe(
                time.time() - stage_start
            )
            corrected_transcript = corrected_result.get("corrected_transcript", raw_transcript)
            changes = corrected_result.get("changes", [])
            explanation = corrected_result.get("explanation", "")
            safety_flag = corrected_result.get("safety_flag", False)

            # Compute WER if reference available (optional)
            wer_before_val = None
            wer_after_val = None
            if compute_wer:
                # For demo purposes, we'd need a reference transcript
                # This is a placeholder - in real usage, you'd pass a reference
                pass

            latency = time.time() - start_time
            request_latency_seconds.labels(endpoint="/transcribe_and_correct").observe(latency)
            active_requests.dec()

            response_payload = {
                "raw_transcript": raw_transcript,
                "corrected_transcript": corrected_transcript,
                "detected_language": detected_lang,
                "changes": changes,
                "explanation": explanation,
                "safety_flag": safety_flag,
                "wer_before": wer_before_val,
                "wer_after": wer_after_val,
                "latency_seconds": latency,
                "cache_hit": False
            }

            with CACHE_LOCK:
                TRANSCRIPTION_CACHE[cache_key] = response_payload

            return JSONResponse(response_payload)

        finally:
            if os.path.exists(tmp_input_path):
                os.unlink(tmp_input_path)

    except HTTPException:
        raise
    except Exception as e:
        errors_total.labels(
            endpoint="/transcribe_and_correct",
            error_type=type(e).__name__
        ).inc()
        active_requests.dec()
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
