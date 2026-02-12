# MCP Server for NV-Reason-CXR-3B

This [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server exposes your local vLLM CXR endpoint as **tools** for any MCP client. It has **no Cursor or IDE dependency**—only Python and the packages in `requirements.txt`.

Designed to run on **DGX Spark** (or any host) where the vLLM container is serving the model.

## Prerequisites

- vLLM container running with NV-Reason-CXR-3B (e.g. `docker compose up -d` in the parent directory).
- Python 3.10+.

## Dependencies

Only standard MCP and OpenAI client libraries:

```
mcp[cli]>=1.0.0
openai>=1.0.0
```

No Cursor, IDE, or editor packages are required.

## Install

From this directory:

```bash
pip install -r requirements.txt
```

Or from the project root with a venv:

```bash
cd /path/to/impact_summit_ekacare
source venv/bin/activate
pip install -r mcp_server/requirements.txt
```

## Check that the server is working

From the `mcp_server` directory:

```bash
python check_server.py
```

This spawns the server, connects via stdio, initializes, and lists tools. You should see:

- `1. Initialize: OK` and the server name
- `2. List tools: OK` and the tools (`cxr_complete`, `cxr_image_tool`, `cxr_image_tool_from_url`, `cxr_analyze_image`, `cxr_analyze_image_url`, `cxr_models`)

To also verify the vLLM backend is reachable (requires the vLLM container to be running):

```bash
python check_server.py --call
```

This calls the `cxr_models` tool and prints the model list from vLLM.

## Run

The server uses **stdio** by default (standard MCP transport):

```bash
python server.py
```

Or use the wrapper (picks up parent `venv` if present):

```bash
./run.sh
```

Any MCP client can start the server by running that command and communicating over stdin/stdout.

## MCP URL (HTTP) for ngrok / remote clients

To give **customers a URL** (e.g. for ngrok), run the server with **Streamable HTTP**:

```bash
./run_http.sh
```

Or:

```bash
export MCP_TRANSPORT=streamable-http
python server.py
```

- **Local MCP URL:** `http://localhost:8001/mcp`
- **On the host (for ngrok):** `http://0.0.0.0:8001/mcp` (listens on all interfaces)

**Port:** Default is `8001` (so it doesn’t conflict with vLLM on 8000). Override with `MCP_PORT`, e.g. `MCP_PORT=9000 ./run_http.sh`.

**With ngrok:** Forward port 8001, then give customers the ngrok URL with path `/mcp`:

```bash
ngrok http 8001
```

Customer MCP URL: **`https://<your-ngrok-domain>/mcp`**  
Example: `https://unpunctated-unwhimperingly-sandi.ngrok-free.dev/mcp`

Clients that support **Streamable HTTP** (or **SSE**) can connect to that URL; no stdio command is needed.

## Environment variables (optional)

| Variable | Default | Description |
|----------|---------|-------------|
| `CXR_VLLM_BASE_URL` | `http://localhost:8000/v1` | vLLM OpenAI-compatible API base URL. On DGX Spark you may set this to the actual host/port (e.g. `http://<host>:8000/v1`). |
| `CXR_MODEL_NAME` | *(auto)* | Model id used in API calls. If unset, the server uses the first model from vLLM `/v1/models` (avoids 404 when vLLM exposes a different id). Set explicitly to override. |
| `CXR_API_KEY` | `dummy` | API key (vLLM often ignores this). |
| `MCP_TRANSPORT` | `stdio` | Set to `streamable-http` to run with an HTTP URL (for ngrok). |
| `MCP_HOST` | `0.0.0.0` | Bind address for HTTP transport (use `0.0.0.0` for ngrok). |
| `MCP_PORT` | `8001` | Port for HTTP transport (avoid 8000 if vLLM uses it). |

## Tools exposed

- **`cxr_complete`** – Send a text prompt to the CXR model; returns the generated text.
- **`cxr_image_tool`** – `(image_base64, prompt, type, max_tokens)`. Use when the caller has base64 image data; runs the CXR model (fn1).
- **`cxr_image_tool_from_url`** – `(prompt, image_url, max_tokens)`. Use when the LLM has an image URL: downloads image (GET), converts to base64, then calls the same logic as `cxr_image_tool`.
- **`cxr_analyze_image`** – Same as `cxr_image_tool` with different parameter order (prompt, image_base64, image_media_type, max_tokens).
- **`cxr_analyze_image_url`** – Same as `cxr_image_tool_from_url` with parameter `url` instead of `image_url`.
- **`cxr_models`** – List models on the vLLM endpoint (useful to confirm the server and model name).

## Using with MCP clients

Attach this server to any MCP-compatible client by adding a **stdio** server with command:

```bash
/path/to/python /path/to/impact_summit_ekacare/mcp_server/server.py
```

Examples:

- **Claude Desktop** – Configure an MCP server with the above command.
- **Cursor** – Settings → Features → MCP → Add New MCP Server → Type: stdio, Command: (same as above).
- **Custom clients** – Spawn the process and speak MCP over stdin/stdout.

Ensure `CXR_VLLM_BASE_URL` points to your vLLM instance (e.g. on DGX Spark, the node and port where vLLM is listening).
