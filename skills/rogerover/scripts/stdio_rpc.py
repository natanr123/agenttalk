# SPDX-License-Identifier: MIT
"""Line-delimited JSON-RPC utilities shared by the ACP and MCP clients."""

import asyncio
import json
from contextlib import asynccontextmanager


async def write_packet(process, packet):
    process.stdin.write((json.dumps(packet) + "\n").encode("utf-8"))
    await process.stdin.drain()


async def request(process, request_id, method, params):
    packet = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    await write_packet(process, packet)
    async for line in process.stdout:
        response = json.loads(line)
        if isinstance(response, dict) and response.get("id") == request_id and "method" not in response:
            if "error" in response:
                raise RuntimeError(response["error"].get("message", f"{method} failed"))
            result = response.get("result")
            if not isinstance(result, dict):
                raise ValueError(f"Invalid result for {method}")
            return result
    raise RuntimeError(f"Server closed before replying to {method}")


@asynccontextmanager
async def stdio_server(*args):
    process = await asyncio.create_subprocess_exec(
        *args,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=16 * 1024 * 1024,  # One reply may hold the whole session inventory.
    )
    try:
        yield process
    finally:
        process.stdin.close()
        try:
            await asyncio.wait_for(process.communicate(), timeout=3)
        except asyncio.TimeoutError:
            if process.returncode is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            await process.communicate()
