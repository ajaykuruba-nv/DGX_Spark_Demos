#!/usr/bin/env bash
# Run the CXR MCP server (stdio). Use this as the MCP "command" in Cursor if you prefer.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
# Prefer venv in parent directory if present
if [ -x "../venv/bin/python" ]; then
  exec "../venv/bin/python" server.py
fi
exec python server.py
