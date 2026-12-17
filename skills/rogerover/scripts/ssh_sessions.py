# SPDX-License-Identifier: MIT
"""Discover and address native sessions on the current computer."""

import asyncio
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from uuid import UUID

from agy_workdirs import lookup as agy_workdirs
from stdio_rpc import request, stdio_server, write_packet

SCRIPTS = Path(__file__).resolve().parent
PROVIDERS = ("claude", "codex", "agy")
PROVIDER_ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError, asyncio.TimeoutError)


def command(*args, body=None, timeout=35):
    executable = shutil.which(args[0])
    if not executable:
        raise RuntimeError(f"{args[0]} is unavailable on PATH")
    try:
        result = subprocess.run(
            [executable, *args[1:]],
            input=(body or "").encode("utf-8"),
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{args[0]} timed out") from None
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(detail[:400] or f"{args[0]} exited with status {result.returncode}")
    return result.stdout.decode("utf-8")


def codex_sessions():
    script = str(SCRIPTS / "list_codex.py")
    if importlib.util.find_spec("wsproto"):
        run = [sys.executable, script]
    else:
        run = ["uv", "run", "--offline", "--script", script]
    return json.loads(command(*run))["sessions"]


async def claude_tool(server, request_id, name, arguments):
    result = await request(server, request_id, "tools/call", {"name": name, "arguments": arguments})
    text = "\n".join(item["text"] for item in result.get("content", []) if item.get("type") == "text")
    if result.get("isError"):
        raise RuntimeError(text[:400] or f"Claude rejected {name}")
    data = result.get("structuredContent") or json.loads(text)
    if not isinstance(data, dict):
        raise TypeError(f"Invalid Claude {name} result")
    return data


async def claude_peers(server):
    rows = []
    arguments = {}
    seen = set()
    while True:
        page = await claude_tool(server, 2 + len(seen), "ListAgents", arguments)
        for section in page["sections"]:
            if section["kind"] == "sessions":
                rows.extend(section["rows"])
        cursor = page.get("nextCursor") or page.get("next_cursor")
        if not cursor:
            last = page.get("listing", "").strip().split("\n")[-1]
            # A session name can contain "cursor:". Only parse the pagination footer.
            match = None if " · " in last else re.search(
                r"""\bcursor["'\s]*[:=]\s*["']?([\w./+=-]+)""", last, re.IGNORECASE
            )
            cursor = match[1] if match else None
        if not cursor:
            return rows
        if cursor in seen:
            raise RuntimeError("Claude returned a repeated page cursor")
        seen.add(cursor)
        arguments = {"cursor": cursor}


def claude_rows(peers, metadata):
    # The short [ref] addresses messages. The resume UUID comes from sessionId.
    peer_counts = Counter(row["name"] for row in peers)
    counts = Counter(row.get("name") for row in metadata)
    by_name = {row["name"]: row for row in metadata if row.get("name") and counts[row["name"]] == 1}
    by_id = {row["sessionId"]: row for row in metadata if row.get("sessionId")}
    sessions = []
    for peer in peers:
        name = peer["name"]
        ref = peer.get("ref")
        session_id = peer.get("sessionId")
        info = by_id.get(session_id, {})
        if not session_id and peer_counts[name] == 1:
            info = by_name.get(name, {})
            session_id = info.get("sessionId")
        try:
            session_id = str(UUID(session_id)) if isinstance(session_id, str) else None
        except ValueError:
            session_id = None
        sessions.append({
            "id": session_id,
            "address": f"{name} [{ref}]" if ref else name,
            "name": name,
            "cwd": peer.get("cwd") or info.get("cwd"),
            "status": peer.get("status"),
        })
    return sessions


def claude_sessions():
    peers = asyncio.run(asyncio.wait_for(claude_rpc(), timeout=30))
    try:
        metadata = json.loads(command("claude", "agents", "--json"))
        if not isinstance(metadata, list) or not all(isinstance(row, dict) for row in metadata):
            metadata = []
    except PROVIDER_ERRORS:
        metadata = []
    return claude_rows(peers, metadata)


async def claude_rpc(recipient=None, body=None):
    claude = shutil.which("claude")
    if not claude:
        raise RuntimeError("claude is unavailable on PATH")
    async with stdio_server(claude, "mcp", "serve") as server:
        await request(server, 1, "initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "rogerover", "version": "1"},
        })
        await write_packet(server, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        if recipient is None:
            return await claude_peers(server)
        return await claude_tool(server, 2, "SendMessage", {"to": recipient, "message": body})


def agy_sessions():
    lines = command("agy", "conversations", "list", "--limit", "0").splitlines()
    header = next((line for line in lines if line.startswith("ID ") and "STATUS" in line), None)
    if not header:
        if any("Saved conversations: 0" in line or "No saved conversations" in line for line in lines):
            return []
        raise ValueError("AGY did not report active conversation status")
    start, end = header.index("STATUS"), header.index("TITLE")
    sessions = []
    for line in lines:
        if line[start:end].strip() == "active":
            sessions.append({
                "id": str(UUID(line.split()[0])),
                "name": line[end:].strip(),
                "status": "active",
            })
    if sessions:
        directories = dict.fromkeys(row["id"] for row in sessions)
        try:
            asyncio.run(agy_workdirs(directories))
        except PROVIDER_ERRORS:
            pass  # Directory lookup is optional for live conversations.
        for row in sessions:
            row["cwd"] = directories[row["id"]]
    return sessions


def sessions(provider):
    return {"claude": claude_sessions, "codex": codex_sessions, "agy": agy_sessions}[provider]()


def resolve(provider, target):
    if not isinstance(target, str) or not target:
        raise ValueError("Missing recipient")
    try:
        UUID(target)
        field = "id"
    except ValueError:
        field = "address"
    matches = [row for row in sessions(provider) if target == row.get(field)]
    if len(matches) != 1:
        raise ValueError(f"Expected one live {provider} recipient, found {len(matches)}. List again.")
    if provider == "agy":
        enrolled = json.loads(command("rogerover", "--json", "agy", "list"))
        if not any(item.get("conversation_id") == target for item in enrolled["sessions"]):
            raise RuntimeError("The receiving AGY conversation needs enrollment on this host")
    return matches[0]


def deliver(provider, target, body):
    row = resolve(provider, target)
    if provider == "claude":
        rpc = claude_rpc(row["address"], body)
        result = asyncio.run(asyncio.wait_for(rpc, timeout=30))
        if result.get("success") is not True:
            raise RuntimeError(result.get("message") or "Claude rejected the message")
        return {"status": "submitted", "message_id": result.get("msg_id")}
    if provider == "codex":
        receipt = command("codex", "queue", "--thread", row["id"], "--message=" + body)
        return {"status": "queued", "receipt": receipt.strip()}

    # The receiver's local adapter owns the registration and credentials.
    result = json.loads(command("rogerover", "--json", "agy", "send", row["id"], body=body))
    if result.get("success") is not True:
        raise RuntimeError("The AGY adapter did not confirm submission")
    return {"status": "submitted"}
