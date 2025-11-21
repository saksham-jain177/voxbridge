# Monitoring

Prometheus and Grafana configuration for VoxBridge observability.

## Quick Start

1. **Start monitoring stack:**
   ```bash
   docker-compose up -d prometheus grafana
   ```

2. **Access Grafana:**
   - URL: http://localhost:3000
   - Default credentials: `admin` / `admin` (change on first login)

3. **Import dashboard:**
   - Go to Dashboards → Import
   - Upload `monitoring/grafana/dashboard.json`
   - Or paste JSON content

4. **Verify Prometheus:**
   - URL: http://localhost:9090
   - Check targets: http://localhost:9090/targets
   - Verify `voxbridge-api` target is UP

## Configuration

### Prometheus

Edit `monitoring/prometheus.yml` to:
- Adjust scrape intervals
- Add alerting rules
- Configure additional targets

### Grafana

1. **Datasource:**
   - Automatically configured via `datasource.yml`
   - Manual setup: Configuration → Data Sources → Add Prometheus
   - URL: `http://prometheus:9090`

2. **Dashboard:**
   - Pre-configured dashboard: `dashboard.json`
   - Customize panels as needed
   - Export updated dashboard JSON

## Metrics Exposed

### Request Metrics
- `voxbridge_requests_total`: Total requests by endpoint
- `voxbridge_request_latency_seconds`: Request latency histogram
- `voxbridge_errors_total`: Error count by type

### Pipeline Metrics
- `voxbridge_pipeline_stage_inference_seconds`: Per-stage inference time
  - Stages: `dsp`, `asr`, `llm`, `tts`

### Quality Metrics
- `voxbridge_wer_before`: Word Error Rate before correction
- `voxbridge_wer_after`: Word Error Rate after correction
- `voxbridge_snr_improvement_db`: SNR improvement after DSP

### System Metrics
- `voxbridge_queue_length`: Current queue length
- `voxbridge_active_requests`: Active request count

## Alerts (Optional)

Create `monitoring/alerts.yml`:

```yaml
groups:
  - name: voxbridge_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(voxbridge_errors_total[5m]) > 0.1
        for: 5m
        annotations:
          summary: "High error rate detected"
      
      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(voxbridge_request_latency_seconds_bucket[5m])) > 10
        for: 5m
        annotations:
          summary: "High latency detected"
```

Configure Alertmanager to send notifications.

## Troubleshooting

### Prometheus Can't Scrape API

- Check API is running: `curl http://localhost:8000/metrics`
- Verify network connectivity from Docker
- Use `host.docker.internal` for Docker Desktop
- Use `host` network mode if needed

### Grafana Shows No Data

- Verify Prometheus datasource is connected
- Check time range in dashboard
- Verify metrics are being exported: `curl http://localhost:8000/metrics`

### Metrics Not Appearing

- Check API logs for errors
- Verify `prometheus_client` is installed
- Check metric names match dashboard queries

## Production Considerations

1. **Persistent Storage:**
   - Add volumes for Prometheus data
   - Backup Grafana dashboards

2. **Authentication:**
   - Enable Grafana authentication
   - Use reverse proxy (nginx) with auth

3. **Scaling:**
   - Use Prometheus federation for multiple instances
   - Consider Thanos for long-term storage

4. **Alerting:**
   - Configure Alertmanager
   - Set up notification channels (email, Slack, etc.)

