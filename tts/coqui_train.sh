#!/bin/bash
# Coqui TTS Voice Cloning Training Script
# Usage: ./coqui_train.sh --samples ./voice_samples --out ./models/voice_model

set -e

SAMPLES_DIR=""
OUTPUT_DIR="./models"
EPOCHS=100
BATCH_SIZE=16

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --samples)
            SAMPLES_DIR="$2"
            shift 2
            ;;
        --out)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --epochs)
            EPOCHS="$2"
            shift 2
            ;;
        --batch-size)
            BATCH_SIZE="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

if [ -z "$SAMPLES_DIR" ]; then
    echo "Error: --samples directory required"
    echo "Usage: ./coqui_train.sh --samples ./voice_samples --out ./models/voice_model"
    exit 1
fi

if [ ! -d "$SAMPLES_DIR" ]; then
    echo "Error: Samples directory not found: $SAMPLES_DIR"
    exit 1
fi

echo "Starting Coqui TTS voice cloning training..."
echo "Samples directory: $SAMPLES_DIR"
echo "Output directory: $OUTPUT_DIR"
echo "Epochs: $EPOCHS"
echo "Batch size: $BATCH_SIZE"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Check if TTS is installed
if ! python -c "import TTS" 2>/dev/null; then
    echo "Error: Coqui TTS not installed. Install with: pip install TTS"
    exit 1
fi

# Run training using Coqui TTS CLI
# Note: This is a simplified script. Actual training requires:
# 1. Dataset preparation (metadata.csv)
# 2. Config file
# 3. Pre-trained base model

echo ""
echo "For full voice cloning, use Coqui TTS training commands:"
echo ""
echo "1. Prepare dataset:"
echo "   python -m TTS.bin.preprocess --dataset_path $SAMPLES_DIR"
echo ""
echo "2. Train model:"
echo "   python -m TTS.bin.train --config_path config.json"
echo ""
echo "See Coqui TTS documentation for detailed training instructions:"
echo "https://github.com/coqui-ai/TTS"
echo ""
echo "For quick voice cloning (few-shot), use:"
echo "   python -m TTS.bin.voice_conversion --source_wav <source.wav> --target_wav <target.wav>"

