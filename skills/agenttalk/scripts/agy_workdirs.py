# SPDX-License-Identifier: MIT
"""Print a JSON map of AGY conversation IDs to their working directories."""

import argparse
import asyncio
import json
import shutil
import sys
from pathlib import PurePosixPath, PureWindowsPath
from uuid import UUID


async def request(process, request_id, method, params):
    packet = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    process.stdin.write((json.dumps(packet) + "\n").encode("utf-8"))
    await process.stdin.drain()
    async for line in process.stdout:
        response = json.loads(line)
        if isinstance(response, dict) and response.get("id") == request_id and "method" not in response:
            if "error" in response:
                raise RuntimeError(response["error"].get("message", "AGY rejected the request"))
            result = response.get("result")
            if not isinstance(result, dict):
                raise ValueError(f"Invalid result for {method}")
            return result
    raise RuntimeError("AGY closed the connection before replying")


async def collect_directories(process, directories):
    initialized = await request(process, 1, "initialize", {
        "protocolVersion": 1,
        "clientCapabilities": {},
        "clientInfo": {"name": "agenttalk", "version": "1"},
    })
    capabilities = (initialized.get("agentCapabilities") or {}).get("sessionCapabilities") or {}
    if "list" not in capabilities:
        raise RuntimeError("This AGY version does not advertise session/list")

    pending = set(directories)
    request_id = 2
    params = {}
    seen_cursors = set()
    while pending:
        page = await request(process, request_id, "session/list", params)
        rows = page.get("sessions")
        if not isinstance(rows, list):
            raise ValueError("Invalid AGY session list")
        for row in rows:
            session_id = row.get("sessionId")
            cwd = row.get("cwd")
            if session_id not in pending or not isinstance(cwd, str):
                continue
            if PurePosixPath(cwd).is_absolute() or PureWindowsPath(cwd).is_absolute():
                directories[session_id] = cwd
                pending.remove(session_id)
        cursor = page.get("nextCursor")
        if not pending or not cursor:
            return
        if cursor in seen_cursors:
            raise RuntimeError("AGY returned a repeated page cursor")
        seen_cursors.add(cursor)
        params = {"cursor": cursor}
        request_id += 1


async def lookup(directories):
    agy = shutil.which("agy")
    if agy is None:
        raise RuntimeError("The agy CLI could not be found on PATH")
    process = await asyncio.create_subprocess_exec(
        agy, "acp", "--stdio",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=16 * 1024 * 1024,  # An ACP reply can list many saved sessions on one line.
    )
    try:
        await asyncio.wait_for(collect_directories(process, directories), timeout=30)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("conversation_ids", metavar="UUID", type=UUID, nargs="+", help="active conversation ID")
    directories = {str(session_id): None for session_id in parser.parse_args().conversation_ids}
    try:
        asyncio.run(lookup(directories))
    except asyncio.TimeoutError:
        print("Timed out reading AGY working directories.", file=sys.stderr)
        result = 1
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"AGY directory lookup unavailable: {error}", file=sys.stderr)
        result = 1
    else:
        result = 0
    print(json.dumps(directories))
    return result


if __name__ == "__main__":
    sys.exit(main())
