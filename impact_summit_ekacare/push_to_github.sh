#!/usr/bin/env bash
# Push impact_summit_ekacare to GitHub (no model weights or venv).
# Run from project root: ./push_to_github.sh

set -e
REPO_URL="https://github.com/ajaykuruba-nv/DGX_Spark_Demos.git"
REPO_DIR="$HOME/Desktop/DGX_Spark_Demos"
PROJECT_DIR="$HOME/Desktop/impact_summit_ekacare"

echo "=== Clean start: remove old clone if present ==="
rm -rf "$REPO_DIR"

echo "=== Clone repo ==="
cd "$HOME/Desktop"
git clone "$REPO_URL"
cd "$REPO_DIR"

echo "=== Copy impact_summit_ekacare (excluding venv and models) ==="
rsync -a --exclude='venv' --exclude='models' "$PROJECT_DIR/" impact_summit_ekacare/

echo "=== .gitignore (ensure we never add models or venv) ==="
cat > .gitignore << 'EOF'
impact_summit_ekacare/models/
impact_summit_ekacare/venv/
EOF

echo "=== Add, commit, push ==="
git add .gitignore impact_summit_ekacare
git status
git commit -m "Add impact_summit_ekacare demo (NV-Reason-CXR, vLLM, MCP)"
git branch -M main
git push -u origin main

echo "=== Done. Repo: $REPO_URL ==="
