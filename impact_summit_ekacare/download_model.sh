#!/usr/bin/env bash
# ============================================
# NV-Reason-CXR-3B Model Download Script
# ============================================
set -e

# Model directory (override with MODEL_DIR env var or use default)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export MODEL_DIR="${MODEL_DIR:-${SCRIPT_DIR}/models/CXR}"

echo "============================================"
echo "NV-Reason-CXR-3B Model Setup"
echo "============================================"
echo "Model directory: $MODEL_DIR"
echo ""

# Step 1: Create the directory
echo "[1/3] Creating model directory..."
mkdir -p "$MODEL_DIR"

# Step 2: Install huggingface_hub (if not installed)
echo "[2/3] Ensuring huggingface_hub is installed..."
pip install -q huggingface_hub

# Step 3: Download the model (using Python API - works regardless of CLI entry point)
echo "[3/3] Downloading nvidia/NV-Reason-CXR-3B (this may take a while)..."
python -c "
import os
from huggingface_hub import snapshot_download
snapshot_download(repo_id='nvidia/NV-Reason-CXR-3B', local_dir=os.environ['MODEL_DIR'])
"

# Write .env so docker-compose uses this path (absolute) regardless of cwd
echo "MODEL_DIR=$MODEL_DIR" > "$SCRIPT_DIR/.env"
echo ""
echo "============================================"
echo "Download complete. Model saved to: $MODEL_DIR"
echo "Run the server with: docker compose up -d"
echo "============================================"
