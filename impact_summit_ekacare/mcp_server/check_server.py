#!/usr/bin/env python3
"""
Check that the CXR MCP server is working: connect via stdio, list tools, and
optionally call cxr_models to verify the vLLM backend is reachable.

Usage:
  cd mcp_server && python check_server.py           # MCP only
  cd mcp_server && python check_server.py --call   # MCP + call cxr_models
"""

import argparse
import sys
from pathlib import Path

# MCP client uses anyio for transport
try:
    import anyio
except ImportError:
    anyio = None

try:
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
except ImportError as e:
    print("Error: MCP client not installed. Run: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)


def get_server_command() -> tuple[str, list[str]]:
    """Return (command, args) to run the MCP server (prefer same Python + server.py in this dir)."""
    script_dir = Path(__file__).resolve().parent
    server_py = script_dir / "server.py"
    if not server_py.exists():
        print(f"Error: server.py not found at {server_py}", file=sys.stderr)
        sys.exit(1)
    return sys.executable, [str(server_py)]


async def run_check(call_tool: bool) -> None:
    command, args = get_server_command()
    server_params = StdioServerParameters(command=command, args=args, cwd=Path(__file__).resolve().parent)

    print("Spawning MCP server:", command, *args)
    print()

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            # Initialize
            init_result = await session.initialize()
            print("1. Initialize: OK")
            server_name = getattr(getattr(init_result, "serverInfo", None), "name", "?")
            print(f"   Server: {server_name}")
            print()

            # List tools
            list_result = await session.list_tools()
            tools = getattr(list_result, "tools", []) or []
            if not tools:
                print("2. List tools: FAIL (no tools returned)")
                return
            print("2. List tools: OK")
            for t in tools:
                name = getattr(t, "name", str(t))
                print(f"   - {name}")
            print()

            if not call_tool:
                print("Skipping tool call (use --call to test cxr_models).")
                return

            # Call cxr_models (hits vLLM endpoint)
            print("3. Call tool cxr_models (checks vLLM backend)...")
            try:
                result = await session.call_tool("cxr_models", None)
            except Exception as e:
                print(f"   FAIL: {e}")
                return

            if getattr(result, "isError", False):
                msg = getattr(result, "message", str(result))
                print(f"   FAIL: {msg}")
                return

            # Print content (text parts)
            content = getattr(result, "content", None) or []
            if content:
                for part in content:
                    if hasattr(part, "text"):
                        print(f"   {part.text}")
                    else:
                        print(f"   {part}")
            else:
                print("   (no content)")
            print()
            print("All checks passed. MCP server and vLLM backend are OK.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check CXR MCP server (and optionally vLLM backend).")
    parser.add_argument("--call", action="store_true", help="Call cxr_models tool to verify vLLM is reachable")
    args = parser.parse_args()

    if anyio is None:
        print("Error: anyio required for MCP client. Run: pip install -r requirements.txt", file=sys.stderr)
        sys.exit(1)

    call_tool = args.call

    async def _run() -> None:
        await run_check(call_tool)

    try:
        anyio.run(_run, backend="asyncio")
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
