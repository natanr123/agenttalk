# SPDX-License-Identifier: MIT
"""Print a JSON map of AGY conversation IDs to their working directories."""

import argparse
import asyncio
import json
import shutil
import sys
from pathlib import PurePosixPath, PureWindowsPath
from uuid import UUID

from stdio_rpc import request, stdio_server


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
    async with stdio_server(agy, "acp", "--stdio") as process:
        await asyncio.wait_for(collect_directories(process, directories), timeout=30)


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
