---
name: agenttalk
description: Send messages and route replies between local Claude Code, Codex CLI, and Antigravity CLI (agy) sessions. Use when asked to contact another coding agent, find a recipient, or set up local agent messaging.
license: MIT
---

# AgentTalk

Deliver messages through the receiver's native interface under the same local OS account. Pass text as a literal tool or process argument, preserving quotes and newlines. Use an existing helper when available or build one in any language. If the installed skill has a `references/local-setup.md`, it describes the local helper.

## Install

On an installation request, copy this file intact to `agenttalk/SKILL.md` under each requested client's personal skills directory.

| Client | Personal skills directory |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex CLI | `~/.agents/skills/` |
| Antigravity CLI | `~/.gemini/config/skills/` |

Claude Code has its own messaging tools. To call them from Codex or AGY, reuse an existing MCP connection to `claude mcp serve` if it exposes `ListAgents` and `SendMessage`. Otherwise merge the corresponding entry below into the caller's configuration, using the Claude profile and runtime directory of the receiver.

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

After loading the configuration, check that both messaging tools appear. For a Codex destination, check `codex queue --help`. For an AGY destination, check `agy agentapi --help` and whether the receiver has enrolled.

If you build a helper, record its invocation with argument placeholders in `references/local-setup.md` in each participating client's installed skill directory. This lets senders use the same receiver registration. Keep session credentials in the private registration.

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
