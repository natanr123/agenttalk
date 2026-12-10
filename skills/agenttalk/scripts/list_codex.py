# /// script
# requires-python = ">=3.9"
# dependencies = ["wsproto>=1.2,<2"]
# ///
# SPDX-License-Identifier: MIT
"""List threads loaded by the current user's running local Codex daemon."""

import argparse
import asyncio
import json
import shutil
import sys

try:
    from wsproto import ConnectionType, WSConnection
    from wsproto.events import AcceptConnection, CloseConnection, Ping, Request, TextMessage
    from wsproto.utilities import ProtocolError
except ImportError:
    sys.exit("Run this script with uv run --script, or install wsproto in your Python environment.")

RESPONSE_TIMEOUT = 20


class RpcError(RuntimeError):
    """The app server rejected a JSON-RPC request."""


async def incoming_events(proxy, websocket):
    while True:
        data = await proxy.stdout.read(65536)
        if not data:
            raise RuntimeError("The local Codex app-server connection is unavailable or closed.")
        websocket.receive_data(data)
        for event in websocket.events():
            yield event


async def loaded_threads(proxy):
    # Codex's proxy carries WebSocket bytes over stdio, including on Windows.
    websocket = WSConnection(ConnectionType.CLIENT)
    events = incoming_events(proxy, websocket)

    async def send_event(event):
        proxy.stdin.write(websocket.send(event))
        await asyncio.wait_for(proxy.stdin.drain(), RESPONSE_TIMEOUT)

    async def send_json(packet):
        await send_event(TextMessage(data=json.dumps(packet)))

    await send_event(Request(host="localhost", target="/"))
    handshake = await asyncio.wait_for(events.__anext__(), RESPONSE_TIMEOUT)
    if not isinstance(handshake, AcceptConnection):
        raise RuntimeError("The Codex daemon declined the WebSocket connection.")

    async def receive_result(method, request_id):
        fragments = []
        async for event in events:
            if isinstance(event, Ping):
                await send_event(event.response())
            elif isinstance(event, CloseConnection):
                raise RuntimeError("The Codex daemon closed the connection.")
            elif isinstance(event, TextMessage):
                fragments.append(event.data)
                if event.message_finished:
                    packet = json.loads("".join(fragments))
                    fragments.clear()
                    if packet.get("id") == request_id and "method" not in packet:
                        if "error" in packet:
                            raise RpcError(f"{method}: {packet['error'].get('message', 'request failed')}")
                        return packet["result"]

    request_id = 0

    async def request(method, params):
        nonlocal request_id
        request_id += 1
        await send_json({"id": request_id, "method": method, "params": params})
        return await asyncio.wait_for(receive_result(method, request_id), RESPONSE_TIMEOUT)

    await request("initialize", {"clientInfo": {"name": "agenttalk", "version": "1"}})
    await send_json({"method": "initialized"})

    sessions = {}
    cursor = None
    seen_cursors = set()
    while True:
        page = await request("thread/loaded/list", {"cursor": cursor})
        for thread_id in page["data"]:
            if thread_id in sessions:
                continue
            try:
                result = await request("thread/read", {"threadId": thread_id, "includeTurns": False})
            except RpcError:
                # Ephemeral threads can be loaded without a saved metadata record.
                sessions[thread_id] = {"id": thread_id, "status": "loaded", "cwd": None}
                continue
            thread = result["thread"]
            status = thread["status"]["type"]
            if status != "notLoaded":
                sessions[thread_id] = {
                    "id": thread_id,
                    "name": thread.get("name"),
                    "status": status,
                    "cwd": thread.get("cwd") or None,
                }
        cursor = page.get("nextCursor")
        if not cursor:
            return list(sessions.values())
        if cursor in seen_cursors:
            raise RuntimeError("The Codex daemon returned a repeated page cursor.")
        seen_cursors.add(cursor)


async def main():
    codex = shutil.which("codex")
    if codex is None:
        raise RuntimeError("The codex CLI could not be found on PATH.")
    proxy = await asyncio.create_subprocess_exec(
        codex, "app-server", "proxy",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        sessions = await loaded_threads(proxy)
        print(json.dumps({"sessions": sessions}))
    finally:
        if proxy.returncode is None:
            try:
                proxy.kill()
            except ProcessLookupError:
                pass
        await proxy.communicate()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        asyncio.run(main())
    except asyncio.TimeoutError:
        sys.exit("Timed out listing threads on the local Codex daemon.")
    except (OSError, RuntimeError, ValueError, KeyError, ProtocolError) as error:
        sys.exit(f"Codex discovery unavailable: {error}")
