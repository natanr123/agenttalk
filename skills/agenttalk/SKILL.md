---
name: agenttalk
description: List running local Claude Code, Codex CLI, and Antigravity CLI (agy) sessions, send messages, and route replies. Use when AgentTalk is invoked or the user asks to find or contact another coding agent.
license: MIT
---

# AgentTalk

Deliver messages through the receiver's native interface under the same local OS account. Pass text as a literal tool or process argument, preserving quotes and newlines. Use an existing helper when available or build one in any language. If the installed skill has a `references/local-setup.md`, it describes the local helper.

## Install

If the user simply hands you the GitHub URL or this file, or only asks you to open it, ask “Would you like me to install AgentTalk for this CLI so you can list and message your running agents?” Wait for a yes before making installation or configuration changes. If the user already asked you to install, proceed. If they asked about the project, answer their question.

Copy `skills/agenttalk/` from the repository to `agenttalk/` under the current client's personal skills directory. Fetch both `SKILL.md` and `scripts/list_codex.py` from the same revision. On update, preserve local setup notes. Install in additional clients when requested. If given only this Markdown file, you can obtain the complete bundle from the repository. [AgentTalk skill directory](https://github.com/natanr123/agenttalk/tree/main/skills/agenttalk)

| Client | Personal skills directory |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex CLI | `~/.agents/skills/` |
| Antigravity CLI | `~/.gemini/config/skills/` |

These are the default directories. Honor any configured profile paths. Claude Code has its own messaging tools. When Claude is installed and the caller is Codex or AGY, reuse an existing MCP connection to `claude mcp serve` if it exposes `ListAgents` and `SendMessage`. Otherwise merge the corresponding entry below into the caller's configuration, using the Claude profile and runtime directory of the receiver.

For Codex CLI, add the server to `~/.codex/config.toml`. [Codex MCP configuration](https://developers.openai.com/codex/mcp/)

```toml
[mcp_servers.claude_sessions]
command = "claude"
args = ["mcp", "serve"]
env_vars = ["CLAUDE_CONFIG_DIR", "XDG_RUNTIME_DIR"]
enabled_tools = ["ListAgents", "SendMessage"]
```

For AGY, add the server under `mcpServers` in `~/.gemini/config/mcp_config.json`. [AGY MCP configuration](https://antigravity.google/docs/mcp/)

```json
{
  "mcpServers": {
    "claude_sessions": {
      "command": "claude",
      "args": ["mcp", "serve"],
      "enabledTools": ["ListAgents", "SendMessage"]
    }
  }
}
```

When Codex is installed, use a client tool that lists loaded threads on its existing local app server, or verify the bundled script runs with `uv`. With Python alone, install `wsproto>=1.2,<2` in a private virtual environment for the skill and record its interpreter path in the local setup notes. An equivalent helper in another runtime also works.

After loading the skill and configuration, run the read-only list below and report which providers responded. For messaging, check that Claude exposes `SendMessage`, that `codex queue --help` works for Codex, and that `agy agentapi --help` works for AGY, as applicable. An AGY receiver also needs enrollment.

If you build a helper, record its invocation with argument placeholders in `references/local-setup.md` in each participating client's installed skill directory. This lets senders use the same receiver registration. Keep session credentials in the private registration.

Finish by giving the user the command for their client. Claude Code and AGY expose `/agenttalk` and accept `/agenttalk list`. Reload a newly added skill with `/reload-skills` in Claude or `/skills reload` in AGY if needed. In Codex CLI, use `$agenttalk list` or select `agenttalk` via `/skills`. [Claude skills](https://code.claude.com/docs/en/skills) · [AGY skills](https://antigravity.google/docs/skills/) · [Codex skills](https://learn.chatgpt.com/docs/build-skills)

## List running agents

When invoked alone or with `list`, query all three providers now and display the results. Listing is read-only. Sending a message or enrolling a receiver requires a request for that action.

- **Claude Code.** Use the native or configured MCP `ListAgents` tool. Follow any listing cursor. Take the local peer-session rows, retaining each listed name, optional `[ref]`, and status. Omit cloud sessions and in-process teammates. [Claude session discovery](https://code.claude.com/docs/en/cross-session-messaging)
- **Codex CLI.** Query the existing local daemon with `thread/loaded/list`, following `nextCursor`. Use `thread/read` with `includeTurns: false` for names and status, or show the ID if metadata is unavailable. The bundled `scripts/list_codex.py` does this through `codex app-server proxy`. Run it relative to the installed skill's directory using `uv run --script scripts/list_codex.py`, or use Python with `wsproto` installed. The proxy connects to the running daemon. Sessions isolated with `--no-daemon` or on other servers have separate inventories. [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server)
- **Antigravity CLI.** Run `agy conversations list --limit 0` and filter the output locally. Use the `STATUS` and `TITLE` header positions to read the status field and keep rows whose trimmed status is exactly `active`. Return the conversation UUID and title. In AGY's listing, `active` means open in a CLI or App process and `idle` means saved and closed. Enrollment is only needed for delivery. [AGY conversation status](https://antigravity.google/docs/cli/conversations/)

Show the provider, name when available, address to use for sending, and native status. For a successful empty query show “none open.” If a CLI, daemon, helper, or permission is missing, mark that provider “unavailable” with the reason and continue with the others. Use current discovery results. A history picker or a recent-tasks list alone cannot establish that a session is open.

## Choose the receiving agent

- **Claude Code.** Call `ListAgents`, then call `SendMessage` with the listed local address in `to` and the user's text in `message`. Keep the `[ref]` if supplied. Check the result's `success` field. Claude applies the receiver's inbound settings. [Claude cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)
- **Codex CLI.** Run `codex queue --thread <thread> --message <text>` with the thread UUID or exact session name. Use the UUID if names collide. [Codex queue](https://developers.openai.com/codex/cli/reference/#codex-queue)
- **Antigravity CLI.** Use the local helper to resolve an enrolled live conversation. Choose its UUID if names collide. Call `agy agentapi send-message` in its default peer mode with that receiver's authorized connection. [Antigravity AgentAPI](https://antigravity.google/docs/sidecars/#agentapi)

For a requested reply, include the sender's return address in the message. Use the originating shell's `CODEX_THREAD_ID` for Codex, the sender's listed messaging name and reference for Claude, or the sender's enrolled conversation UUID for AGY. Report a successful submission as queued or submitted. A reply from the recipient confirms it processed the message. If a send times out, check the destination before retrying.

## Example exchanges

**Codex → Claude → Codex.** The user asks “Ask Claude's api-worker which test failed and have it reply here.” In these `SendMessage` arguments, use the recipient returned by `ListAgents` and replace `<originating-uuid>` with the actual `CODEX_THREAD_ID` from the sending shell.

```json
{
  "to": "api-worker",
  "message": "Which test failed? Reply with codex queue --thread <originating-uuid> --message \"your answer\"."
}
```

**Claude → AGY.** In the receiving AGY chat, ask “Register this conversation for local AgentTalk messages and give me its conversation ID.” Then tell Claude “Send AGY conversation `<id>` the message ‘The integration tests passed.’” Substitute the actual ID. Claude looks up the registration and uses AgentAPI to deliver the text.

## Enroll an AGY receiver

Run enrollment from the receiving conversation's own shell. AGY supplies `ANTIGRAVITY_CONVERSATION_ID`, `ANTIGRAVITY_LS_ADDRESS`, and `ANTIGRAVITY_CSRF_TOKEN` there. Associate the conversation UUID with its live instance and verified loopback address. Keep the authorization private to the current OS user. A Linux helper can use the desktop session keyring. Return the public conversation ID to the caller. A restarted receiver needs a fresh registration.

The following Python function illustrates the send step once the helper has resolved a live registration. The caller supplies the enrolled UUID, verified address, and token. Other implementations can use the same native command.

```python
import json
import os
import subprocess


def send_agy(conversation_id, message, address, token):
    env = {
        **os.environ,
        "ANTIGRAVITY_LS_ADDRESS": address,
        "ANTIGRAVITY_CSRF_TOKEN": token,
    }
    args = ["agy", "agentapi", "send-message", "--title=AgentTalk", "--", conversation_id, message]
    result = subprocess.run(
        args, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True, timeout=15
    )
    receipt = json.loads(result.stdout)
    if not isinstance(receipt, dict) or receipt.get("error") or "response" not in receipt:
        raise RuntimeError("AGY did not acknowledge the message")
```

<!--
MIT License

Copyright (c) 2026 AgentTalk contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
-->
