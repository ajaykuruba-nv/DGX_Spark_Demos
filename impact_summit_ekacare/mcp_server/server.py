#!/usr/bin/env python3
"""
MCP server for the NV-Reason-CXR-3B vLLM endpoint.

Exposes tools to query the CXR (chest X-ray) reasoning model running at
the configured vLLM OpenAI-compatible API (default http://localhost:8000/v1).

No Cursor or IDE dependency. Use with any MCP client (stdio transport).

Usage:
  python server.py   # stdio (default)
"""

import base64
import os
import re
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from openai import OpenAI
from mcp.server.fastmcp import FastMCP

# vLLM endpoint (OpenAI-compatible). Override with CXR_VLLM_BASE_URL env var.
BASE_URL = os.environ.get("CXR_VLLM_BASE_URL", "http://localhost:8000/v1")
# Model name: use CXR_MODEL_NAME if set, otherwise auto-detect from vLLM /v1/models (vLLM may expose a different id).
_MODEL_NAME_CACHE: str | None = None


def _model_name() -> str:
    """Return the model id to use: env CXR_MODEL_NAME, or first model from vLLM /v1/models."""
    global _MODEL_NAME_CACHE
    explicit = os.environ.get("CXR_MODEL_NAME", "").strip()
    if explicit:
        return explicit
    if _MODEL_NAME_CACHE is not None:
        return _MODEL_NAME_CACHE
    try:
        client = OpenAI(base_url=BASE_URL, api_key=os.environ.get("CXR_API_KEY", "dummy"))
        models = client.models.list()
        if models.data:
            _MODEL_NAME_CACHE = models.data[0].id
            return _MODEL_NAME_CACHE
    except Exception:
        pass
    # Fallback if /v1/models fails (e.g. endpoint not ready)
    return "NV-Reason-CXR-3B"

# HTTP transport: host/port for streamable-http (e.g. for ngrok). Default 0.0.0.0:8001.
MCP_HOST = os.environ.get("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.environ.get("MCP_PORT", "8001"))

mcp = FastMCP(
    "NV-Reason-CXR",
    json_response=True,
    host=MCP_HOST,
    port=MCP_PORT,
)


def _client() -> OpenAI:
    """OpenAI client pointing at the local vLLM server."""
    return OpenAI(
        base_url=BASE_URL,
        api_key=os.environ.get("CXR_API_KEY", "dummy"),
    )


def _fetch_image_from_url(url: str) -> tuple[bytes, str]:
    """Fetch image bytes from URL; return (bytes, media_type). Raises on error."""
    req = Request(url, headers={"User-Agent": "MCP-CXR-Server/1.0"})
    try:
        with urlopen(req, timeout=30) as resp:
            data = resp.read()
            content_type = resp.headers.get("Content-Type", "").strip()
            # Use first part of Content-Type (e.g. "image/jpeg" from "image/jpeg; charset=...")
            media_type = content_type.split(";")[0].strip().lower() if content_type else ""
            if not media_type or not media_type.startswith("image/"):
                # Infer from URL path
                path = url.split("?")[0]
                if re.search(r"\.(jpe?g|jfif)$", path, re.I):
                    media_type = "image/jpeg"
                elif re.search(r"\.png$", path, re.I):
                    media_type = "image/png"
                elif re.search(r"\.gif$", path, re.I):
                    media_type = "image/gif"
                elif re.search(r"\.webp$", path, re.I):
                    media_type = "image/webp"
                else:
                    media_type = "image/jpeg"
            return data, media_type
    except (URLError, HTTPError, OSError) as e:
        raise ValueError(f"Failed to fetch image from URL: {e}") from e


@mcp.tool()
def cxr_complete(prompt: str, max_tokens: int = 2048) -> str:
    """Send a text prompt to the NV-Reason-CXR-3B model and return the generated response.

    Use this for general questions or instructions to the CXR reasoning model.
    For image-based analysis, use cxr_analyze_image instead.

    Args:
        prompt: The text prompt or question to send to the model.
        max_tokens: Maximum tokens to generate (default 2048).

    Returns:
        The model's text response.
    """
    client = _client()
    resp = client.chat.completions.create(
        model=_model_name(),
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
    )
    if not resp.choices:
        return ""
    return resp.choices[0].message.content or ""


def _cxr_image_tool_impl(
    image_base64: str,
    prompt: str,
    image_media_type: str = "image/jpeg",
    max_tokens: int = 2048,
) -> str:
    """Internal: run CXR model on base64 image (fn1). Used by cxr_image_tool and cxr_image_tool_from_url."""
    client = _client()
    data_uri = f"data:{image_media_type};base64,{image_base64}"
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": data_uri}},
            ],
        }
    ]
    resp = client.chat.completions.create(
        model=_model_name(),
        messages=messages,
        max_tokens=max_tokens,
    )
    if not resp.choices:
        return ""
    return resp.choices[0].message.content or ""


@mcp.tool()
def cxr_image_tool(
    image_base64: str,
    prompt: str,
    type: str = "image/jpeg",
    max_tokens: int = 2048,
) -> str:
    """Analyze a chest X-ray (or other image) with the CXR model when you have base64 image data.

    Use this when the caller has base64-encoded image data. For image URLs use cxr_image_tool_from_url instead.

    Args:
        image_base64: Base64-encoded image data (no data URL prefix).
        prompt: Question or instruction about the image (e.g. "What are the findings?").
        type: MIME type of the image, e.g. image/jpeg or image/png (default image/jpeg).
        max_tokens: Maximum tokens to generate (default 2048).

    Returns:
        The model's analysis or response.
    """
    return _cxr_image_tool_impl(
        image_base64=image_base64,
        prompt=prompt,
        image_media_type=type,
        max_tokens=max_tokens,
    )


@mcp.tool()
def cxr_analyze_image(
    prompt: str,
    image_base64: str,
    image_media_type: str = "image/jpeg",
    max_tokens: int = 2048,
) -> str:
    """Analyze a chest X-ray (or other image) with the NV-Reason-CXR-3B vision model.

    Provide the image as base64-encoded data and a text prompt (e.g. "Describe findings" or "Is there cardiomegaly?").

    Args:
        prompt: Question or instruction about the image (e.g. "What are the findings?").
        image_base64: Base64-encoded image data (no data URL prefix).
        image_media_type: MIME type of the image, e.g. image/jpeg or image/png (default image/jpeg).
        max_tokens: Maximum tokens to generate (default 2048).

    Returns:
        The model's analysis or response.
    """
    return _cxr_image_tool_impl(
        image_base64=image_base64,
        prompt=prompt,
        image_media_type=image_media_type,
        max_tokens=max_tokens,
    )


@mcp.tool()
def cxr_image_tool_from_url(
    prompt: str,
    image_url: str,
    max_tokens: int = 2048,
) -> str:
    """Analyze an image from a URL with the CXR model. Use when the LLM has an image URL.

    Downloads the image from the URL (GET), converts to base64, then runs the same CXR analysis as cxr_image_tool.

    Args:
        prompt: Question or instruction about the image (e.g. "What are the findings?").
        image_url: Full URL to the image (e.g. https://example.com/xray.jpg).
        max_tokens: Maximum tokens to generate (default 2048).

    Returns:
        The model's analysis or response. On fetch error, returns an error message.
    """
    try:
        image_bytes, image_media_type = _fetch_image_from_url(image_url)
    except ValueError as e:
        return str(e)
    image_base64 = base64.standard_b64encode(image_bytes).decode("ascii")
    return _cxr_image_tool_impl(
        image_base64=image_base64,
        prompt=prompt,
        image_media_type=image_media_type,
        max_tokens=max_tokens,
    )


@mcp.tool()
def cxr_analyze_image_url(
    url: str,
    prompt: str = "Describe the findings in this image.",
    max_tokens: int = 2048,
) -> str:
    """Analyze an image from a URL with the NV-Reason-CXR-3B vision model.

    Fetches the image from the given URL, then runs the CXR model on it.
    Use for chest X-rays or other images hosted at a public URL.

    Args:
        url: Full URL to the image (e.g. https://example.com/xray.jpg).
        prompt: Question or instruction about the image (default: describe findings).
        max_tokens: Maximum tokens to generate (default 2048).

    Returns:
        The model's analysis or response. On fetch error, returns an error message.
    """
    try:
        image_bytes, image_media_type = _fetch_image_from_url(url)
    except ValueError as e:
        return str(e)
    image_base64 = base64.standard_b64encode(image_bytes).decode("ascii")
    return cxr_analyze_image(
        prompt=prompt,
        image_base64=image_base64,
        image_media_type=image_media_type,
        max_tokens=max_tokens,
    )


@mcp.tool()
def cxr_models() -> str:
    """List models available on the vLLM CXR endpoint (for debugging)."""
    try:
        client = _client()
        models = client.models.list()
        names = [m.id for m in models.data]
        return "\n".join(names) if names else "No models listed."
    except Exception as e:
        return f"Error listing models: {e}"


if __name__ == "__main__":
    # Transport: stdio (default) or streamable-http (for URL/ngrok). Set MCP_TRANSPORT=streamable-http for HTTP.
    transport = os.environ.get("MCP_TRANSPORT", "stdio")
    mcp.run(transport=transport)
