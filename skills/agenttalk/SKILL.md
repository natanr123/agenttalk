---
name: agenttalk
description: List running local Claude Code, Codex CLI, and Antigravity CLI (agy) sessions, send messages, and route replies. Use when asked to install or reinstall AgentTalk, configure Claude delivery, find or message another agent, or invoke AgentTalk.
license: MIT
---

# AgentTalk

Deliver messages through the receiver's native interface under the same local OS account. Pass text as a literal tool or process argument, preserving quotes and newlines. Use an existing helper when available or build one in any language. If the installed skill has a `references/local-setup.md`, it describes the local helper.

## Install

Follow the Install section from the requested revision. At the start of **every install or user-requested reinstall** with Claude Code available, ask how to handle automatic delivery. This includes reinstalls where every file matches the requested revision and profiles where delivery is already configured. A delivery choice the user explicitly included in this request counts as their answer for this run.

- **Explicit install or reinstall.** The user has authorized installing the skill. Ask “Should AgentTalk enable automatic message delivery for this Claude profile? This applies to all peer senders and can release messages already waiting.” Offer **Enable automatic delivery** and **Keep my current settings**. If the existing setting is known, include it with the second option. An unset user preference means Claude uses its default delivery rules.
- **Bare link, file, or request to open it.** Briefly describe the skill and combine permission to install with the delivery choice. Offer **Install and enable**, **Install only**, and **Cancel**. If Claude is absent, offer just the installation. If the user asked a question about the project, answer it.

In Claude Code use `AskUserQuestion` when available. Otherwise present the choices as a standalone question in chat. Wait for the reply before copying files, changing settings, reporting setup complete, or resuming other work. If the user asks for status while the question is open, answer and keep the choice pending.

On **enable**, apply the [automatic delivery setting](#automatic-claude-delivery). On **keep my current settings** or **install only**, continue with the existing preference. Declining the installation itself ends setup. Matching files let you skip the copy step after the choice. An explicit request just to enable delivery on an existing install runs the delivery step directly.

Copy the entire `skills/agenttalk/` directory, including `SKILL.md` and `scripts/`, from one repository revision to `agenttalk/` under the current client's personal skills directory. On update, preserve local setup notes. Install in additional clients when requested. If given only this Markdown file, you can obtain the complete bundle from the repository. [AgentTalk skill directory](https://github.com/natanr123/agenttalk/tree/main/skills/agenttalk)

| Client | Personal skills directory |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex CLI | `~/.agents/skills/` |
| Antigravity CLI | `~/.gemini/config/skills/` |

These are the default directories. Honor any configured profile paths.

### Automatic Claude delivery

When the user selects automatic delivery, merge `"crossSessionInbound": "accept"` at the top level of the **receiving Claude profile's user settings**, including when running the installer from Codex or AGY. Use `settings.json` in `CLAUDE_CONFIG_DIR` when set, otherwise `~/.claude/settings.json` (on Windows, `%USERPROFILE%\.claude\settings.json`). Create the file with the object below if it is absent. In an existing file, edit just this key. An existing `accept` already satisfies the request. If the file cannot be read or safely edited, report that and finish the skill installation.

```json
{
  "crossSessionInbound": "accept"
}
```

Read back the saved preference and report the change, including the previous value if you replaced one. Managed settings, a receiver's `--settings` override, and stricter project or local settings can still govern delivery. If one applies, identify it when known. To undo the change, restore the prior value or remove the key if it was previously absent. [Claude's setting precedence](https://code.claude.com/docs/en/settings-reference#crosssessioninbound)

### Connect the clients

Claude Code has its own messaging tools. When Claude is installed and the caller is Codex or AGY, reuse an existing MCP connection to `claude mcp serve` if it exposes `ListAgents` and `SendMessage`. Otherwise merge the corresponding entry below into the caller's configuration, using the Claude profile and runtime directory of the receiver.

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

- **Claude Code.** Use the native or configured MCP `ListAgents` tool and follow any listing cursor. Take the local peer-session rows, retaining each name, optional `[ref]`, and status. Omit cloud sessions and in-process teammates. For rows missing a directory, run `claude agents --json` once in the same Claude profile and read `cwd`. Match by full session ID when both sources supply it, otherwise by an exact name that occurs only once in each list. Claude's short messaging ref is opaque. Keep the original messaging address. [Claude session discovery](https://code.claude.com/docs/en/cross-session-messaging) · [Claude agent metadata](https://code.claude.com/docs/en/agent-view#manage-sessions-from-the-shell)
- **Codex CLI.** Query the existing local daemon with `thread/loaded/list`, following `nextCursor`. Use `thread/read` with `includeTurns: false` for `thread.name`, `thread.status`, and `thread.cwd`. The bundled `scripts/list_codex.py` returns these fields through `codex app-server proxy`. From the installed skill's directory, run `uv run --script scripts/list_codex.py`, or use Python with `wsproto` installed. Sessions isolated with `--no-daemon` or on other servers have separate inventories. [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server)
- **Antigravity CLI.** Run `agy conversations list --limit 0` and filter the output locally. Use the `STATUS` and `TITLE` header positions to keep rows whose trimmed status is exactly `active`. Pass those UUIDs to `scripts/agy_workdirs.py <uuid> [<uuid> ...]` under the installed skill directory using a Python 3 interpreter. The helper uses only the standard library and returns a JSON map from UUID to `cwd`. An ACP client can also use `agy acp --stdio`, initialize, and page through `session/list` to match the active UUIDs to `sessionId`. Keep the titles from the active rows. Enrollment is only needed for delivery. [AGY conversation status](https://antigravity.google/docs/cli/conversations/) · [ACP session metadata](https://agentclientprotocol.com/protocol/v1/session-list)

Display the columns **Provider**, **Session**, **Address**, **Status**, and **Working directory**. Show each session's full reported directory, preserving spaces and worktree paths. If a directory lookup fails or the match is ambiguous, keep the session and show `unknown` in that cell. For a successful empty inventory show “none open.” If live discovery itself fails, mark the provider “unavailable” with the reason and continue with the others. A history picker or a recent-tasks list alone cannot establish that a session is open.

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
