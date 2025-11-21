"""
Prometheus metrics for VoxBridge pipeline.
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from prometheus_client import CONTENT_TYPE_LATEST
from fastapi import Response

# Request metrics
requests_total = Counter(
    'voxbridge_requests_total',
    'Total number of requests',
    ['endpoint', 'method']
)

errors_total = Counter(
    'voxbridge_errors_total',
    'Total number of errors',
    ['endpoint', 'error_type']
)

# Latency metrics
request_latency_seconds = Histogram(
    'voxbridge_request_latency_seconds',
    'Request latency in seconds',
    ['endpoint'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
)

# Pipeline stage metrics
pipeline_stage_inference_seconds = Histogram(
    'voxbridge_pipeline_stage_inference_seconds',
    'Inference time per pipeline stage',
    ['stage'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
)

# Quality metrics
wer_before = Histogram(
    'voxbridge_wer_before',
    'Word Error Rate before LLM correction',
    buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

wer_after = Histogram(
    'voxbridge_wer_after',
    'Word Error Rate after LLM correction',
    buckets=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

snr_improvement_db = Histogram(
    'voxbridge_snr_improvement_db',
    'SNR improvement after DSP processing (dB)',
    buckets=[0, 2, 5, 10, 15, 20, 25, 30]
)

# Queue and system metrics
queue_length = Gauge(
    'voxbridge_queue_length',
    'Current queue length'
)

active_requests = Gauge(
    'voxbridge_active_requests',
    'Number of active requests being processed'
)


def get_metrics() -> Response:
    """Return Prometheus metrics endpoint response."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

