# Contributing to VoxBridge

Thank you for your interest in contributing to VoxBridge! This document provides guidelines and instructions for contributing.

## Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/voxbridge.git
   cd voxbridge
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install development dependencies:**
   ```bash
   pip install pytest pytest-cov black flake8 mypy
   ```

## Code Style

- **Python:** Follow PEP 8
- **Formatting:** Use `black` for code formatting
- **Linting:** Use `flake8` for linting
- **Type hints:** Use type hints where appropriate

```bash
# Format code
black .

# Lint code
flake8 .

# Type checking
mypy .
```

## Project Structure

```
voxbridge/
├── api/           # FastAPI application
├── dsp/           # Audio DSP module
├── asr/           # Speech recognition module
├── correction/    # LLM correction module
├── tts/           # Text-to-speech module
├── asterisk/      # Telephony integration
├── monitoring/    # Prometheus/Grafana configs
├── eval/          # Evaluation utilities
└── demo/          # Demo assets
```

## Making Changes

1. **Create a branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes:**
   - Write clear, documented code
   - Add tests for new functionality
   - Update documentation as needed

3. **Test your changes:**
   ```bash
   # Run tests
   pytest
   
   # Test API
   uvicorn api.app:app --reload
   ```

4. **Commit your changes:**
   ```bash
   git add .
   git commit -m "Description of changes"
   ```

5. **Push and create PR:**
   ```bash
   git push origin feature/your-feature-name
   ```

## Pull Request Checklist

Before submitting a PR, ensure:

- [ ] Code follows style guidelines
- [ ] Tests pass locally
- [ ] Documentation updated
- [ ] No linter errors
- [ ] Commit messages are clear
- [ ] PR description explains changes

## Testing

### Unit Tests

```bash
pytest tests/
```

### Integration Tests

```bash
# Test API endpoints
pytest tests/integration/

# Test pipeline end-to-end
python -m pytest tests/test_pipeline.py
```

### Manual Testing

1. Start API: `uvicorn api.app:app --reload`
2. Test endpoints with `curl` or Postman
3. Verify metrics in Prometheus
4. Check Grafana dashboard

## Adding New Features

### New Pipeline Stage

1. Create module in appropriate directory
2. Implement interface matching existing stages
3. Add to `api/app.py` pipeline
4. Add metrics in `api/metrics.py`
5. Update README

### New ASR/TTS Backend

1. Add wrapper in `asr/` or `tts/`
2. Support fallback if unavailable
3. Document installation steps
4. Add to README alternatives section

## Documentation

- Update README.md for user-facing changes
- Add module-specific README.md for new modules
- Update docstrings for new functions/classes
- Add examples in demo/ directory

## Reporting Issues

When reporting issues, include:

- Description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Environment (OS, Python version, etc.)
- Relevant logs/error messages

## Questions?

- Open an issue for questions
- Check existing issues/PRs
- Review README and module docs

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

