# SPDX-License-Identifier: MIT
"""List, contact, and reply to live RogerOver sessions on configured SSH peers."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import UUID

from ssh_sessions import PROVIDER_ERRORS, PROVIDERS, deliver, resolve, sessions

CONFIG = Path.home() / ".config" / "rogerover" / "peers.json"
CLIENT_DIRS = {
    "claude": ".claude/skills",
    "codex": ".agents/skills",
    "agy": ".gemini/config/skills",
    "plugin": ".config",  # stable scripts shared across versioned plugin caches
}
SESSION_VARS = {
    "claude": "CLAUDE_CODE_SESSION_ID",
    "codex": "CODEX_THREAD_ID",
    "agy": "ANTIGRAVITY_CONVERSATION_ID",
}
PROTOCOL = "rogerover-ssh/1"


def peer_name(value):
    if not isinstance(value, str) or value == "local" or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}", value):
        raise ValueError("Use a configured peer name, such as workstation")
    return value


def configured_peers():
    if not CONFIG.exists():
        return {}
    peers = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    if not isinstance(peers, dict):
        raise TypeError(f"Expected an object in {CONFIG}")
    for name in peers:
        peer_name(name)
    return peers


def validate_peer(name, peer):
    peer_name(name)
    if not isinstance(peer, dict):
        raise TypeError(f"Unknown SSH peer {name!r}. Check {CONFIG}")
    host = peer.get("host")
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@:\[\]-]*", host):
        raise ValueError(f"Invalid SSH destination for {name}. Use an SSH alias or user@host")
    if peer.get("client") not in CLIENT_DIRS or peer.get("python", "python3") not in ("python", "python3"):
        raise ValueError(f"Check the destination client and Python command for {name}")
    if "return_as" in peer:
        peer_name(peer["return_as"])
    return peer


def peer_config(name):
    return validate_peer(name, configured_peers().get(name))


def configure(args):
    peer = {"host": args.host, "client": args.client}
    if args.return_as:
        peer["return_as"] = args.return_as
    if args.python != "python3":
        peer["python"] = args.python
    validate_peer(args.peer, peer)
    peers = configured_peers()
    if args.peer in peers:
        if peers[args.peer] != peer:
            raise ValueError(f"{args.peer} already points to a different route. Review {CONFIG}")
        return {"peer": args.peer, "changed": False}
    if CONFIG.is_symlink():
        raise ValueError(f"Edit the linked configuration directly: {CONFIG}")
    peers[args.peer] = peer
    CONFIG.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CONFIG.parent, delete=False) as temp:
        temp.write((json.dumps(peers, indent=2) + "\n").encode("utf-8"))
    try:
        os.replace(temp.name, CONFIG)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return {"peer": args.peer, "changed": True}


def return_name(peer):
    if not peer.get("return_as"):
        raise ValueError(f"This route needs a return_as peer in {CONFIG} for replies")
    return peer_name(peer["return_as"])


def exchange(name, packet):
    peer = peer_config(name)
    # Only fixed arguments reach the remote shell. All session data travels over stdin.
    folder = CLIENT_DIRS[peer["client"]]
    ssh = shutil.which("ssh")
    if not ssh:
        raise RuntimeError("OpenSSH is required to contact a peer")
    args = [
        ssh, "-T", "-a", "-x", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
        "-o", "ClearAllForwardings=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=8",
        "--", peer["host"], peer.get("python", "python3"), "-B",
        f"{folder}/rogerover/scripts/ssh_peer.py", "receive",
    ]
    data = json.dumps({"protocol": PROTOCOL, **packet}).encode("ascii")
    try:
        result = subprocess.run(args, input=data, capture_output=True, timeout=150, check=False)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"SSH to {name} timed out") from None
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"{name}: {detail[:500] or 'SSH command failed'}")
    try:
        response = json.loads(result.stdout)
    except ValueError as error:
        raise RuntimeError(f"Invalid response from {name}. Check for extra output on SSH stdout") from error
    if not isinstance(response, dict) or response.get("protocol") != PROTOCOL:
        raise ValueError(f"Unexpected response from {name}. Check the remote RogerOver version")
    if "error" in response:
        raise RuntimeError(f"{name}: {response['error']}")
    return response["result"]


def list_sessions(provider):
    inventories = {}
    for current in (provider,) if provider else PROVIDERS:
        try:
            inventories[current] = {"sessions": sessions(current)}
        except PROVIDER_ERRORS as error:
            inventories[current] = {"unavailable": str(error) or type(error).__name__}
    return inventories


def reply_instructions(route):
    peer = peer_name(route["peer"])
    provider = route["provider"]
    if provider not in PROVIDERS:
        raise ValueError("Unknown reply provider")
    if not isinstance(route["id"], str):
        raise TypeError("Expected a full session UUID for replies")
    session_id = str(UUID(route["id"]))
    # Confirm that the actual source session is reachable from this machine.
    try:
        exchange(peer, {"action": "resolve", "provider": provider, "target": session_id})
    except PROVIDER_ERRORS as error:
        raise RuntimeError(f"Reply route failed before submission: {error}") from error
    python = "python3" if shutil.which("python3") else "python"
    script = "scripts/ssh_peer.py"
    for folder in CLIENT_DIRS.values():
        relative = f"{folder}/rogerover/scripts/ssh_peer.py"
        if Path(__file__).absolute() == Path.home() / relative:
            script = ("$HOME/" if os.name == "nt" else "~/") + relative
            break
    return (
        "[RogerOver SSH reply requested] Use the installed RogerOver skill. "
        "Pipe your answer as UTF-8 on stdin to this command.\n"
        f"{python} {script} reply {peer} {provider} {session_id}\n"
        "Send one direct reply over SSH without a reply file.\n\n"
    )


def receive(packet):
    if not isinstance(packet, dict) or packet.get("protocol") != PROTOCOL:
        raise ValueError("Update RogerOver on both machines to use the same SSH protocol")
    action = packet["action"]
    if action == "ping":
        return {"ready": True}
    if action == "check":
        return exchange(peer_name(packet["return_as"]), {"action": "ping"})
    provider = packet.get("provider")
    if action == "list":
        if provider is not None and provider not in PROVIDERS:
            raise ValueError("Unknown provider")
        return list_sessions(provider)
    if provider not in PROVIDERS:
        raise ValueError("Unknown provider")
    if action == "resolve":
        resolve(provider, packet["target"])
        return {"ready": True}
    if action != "send":
        raise ValueError("Unknown RogerOver operation")
    body = packet["message"]
    if not isinstance(body, str) or not body.strip() or "\x00" in body:
        raise ValueError("Supply a nonempty text message without NUL bytes")
    if "reply" in packet:
        body = reply_instructions(packet["reply"]) + body
    return deliver(provider, packet["target"], body)


def receive_once():
    # Non-interactive SSH often omits per-user tools, including Claude and Codex.
    search = [str(Path.home() / ".local" / "bin")]
    if os.name == "posix":
        search.extend(["/opt/homebrew/bin", "/usr/local/bin"])
    os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", os.defpath), *search])
    try:
        result = receive(json.load(sys.stdin.buffer))
        response = {"result": result}
    except PROVIDER_ERRORS as error:
        response = {"error": str(error) or type(error).__name__}
    return {"protocol": PROTOCOL, **response}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("peers", help="List configured peer names without connecting")
    setup = actions.add_parser("configure", help="Register a named SSH destination for this account")
    setup.add_argument("peer", help="Local name for the other computer")
    setup.add_argument("host", help="SSH alias or user@host")
    setup.add_argument("client", choices=CLIENT_DIRS, help="Skill installation on the other computer")
    setup.add_argument("--return-as", help="Name the other computer uses for this one")
    setup.add_argument("--python", choices=("python3", "python"), default="python3")
    actions.add_parser("check", help="Check both SSH directions without messaging an agent").add_argument("peer")
    listing = actions.add_parser("list", help="Discover live sessions here or on a peer")
    listing.add_argument("peer", help="local or a configured SSH peer name")
    listing.add_argument("provider", nargs="?", choices=PROVIDERS)
    for action in ("send", "reply"):
        sender = actions.add_parser(action, help=f"{action.capitalize()} with UTF-8 text on stdin")
        sender.add_argument("peer")
        sender.add_argument("provider", choices=PROVIDERS)
        sender.add_argument("target", help="Live session UUID or exact Claude messaging address")
        if action == "send":
            sender.add_argument("--reply-to", choices=PROVIDERS, help="Originating CLI to receive a reply")
    actions.add_parser("receive", help="Process one RogerOver request over SSH stdio")
    return parser.parse_args()


def main(args):
    if args.action == "receive":
        return receive_once()
    if args.action == "peers":
        return {"peers": sorted(configured_peers())}
    if args.action == "configure":
        return configure(args)
    if args.action == "list" and args.peer == "local":
        return list_sessions(args.provider)
    peer = peer_config(args.peer)
    if args.action == "check":
        return exchange(args.peer, {"action": "check", "return_as": return_name(peer)})
    if args.action == "list":
        return exchange(args.peer, {"action": "list", "provider": args.provider})
    if sys.stdin.isatty():
        raise ValueError("Pipe the message on stdin")
    message = sys.stdin.buffer.read().decode("utf-8")
    packet = {"action": "send", "target": args.target, "provider": args.provider, "message": message}
    if args.action == "send" and args.reply_to:
        variable = SESSION_VARS[args.reply_to]
        if not os.environ.get(variable):
            raise ValueError(f"Run from the originating {args.reply_to} session with {variable} set")
        packet["reply"] = {
            "peer": return_name(peer),
            "provider": args.reply_to,
            "id": str(UUID(os.environ[variable])),
        }
    return exchange(args.peer, packet)


if __name__ == "__main__":
    arguments = parse_args()
    try:
        print(json.dumps(main(arguments)))
    except PROVIDER_ERRORS as error:
        print(f"RogerOver: {error}", file=sys.stderr)
        if arguments.action in ("send", "reply"):
            print("Check delivery before retrying. No automatic retry was made.", file=sys.stderr)
        sys.exit(1)
