#!/usr/bin/env bash
# Run the MCP server with Streamable HTTP so it has a URL (for ngrok or remote clients).
# MCP URL: http://<host>:<port>/mcp   (default http://0.0.0.0:8001/mcp)
# If port 8001 is in use: MCP_PORT=8002 ./run_http.sh
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
export MCP_TRANSPORT=streamable-http
export MCP_HOST="${MCP_HOST:-0.0.0.0}"
export MCP_PORT="${MCP_PORT:-8001}"
if [ -x "../venv/bin/python" ]; then
  exec "../venv/bin/python" server.py
fi
exec python3 server.py
