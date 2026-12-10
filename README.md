# AgentTalk

AgentTalk is a skill for finding and messaging the Claude Code, Codex CLI, and Antigravity CLI (AGY) sessions running under your local OS account. [Agent Skills format](https://agentskills.io/specification)

## Install from the GitHub link

Paste `https://github.com/natanr123/agenttalk` into your coding agent. If the client needs an explicit instruction to open a link, say “Open this repository.”

If you’re the agent and the user has only shared the link or asked you to open it, briefly explain what AgentTalk does. When Claude Code is installed, ask this question.

> Install AgentTalk for this CLI and let Claude deliver peer messages automatically? This applies to all peer senders across your Claude profile and can release messages already waiting. You can also say “install only.”

Wait for the answer before making changes. A **yes** to that question installs the skill and configures automatic delivery. **Install only** installs the skill with the user's existing delivery preference. On **no**, stop. If Claude Code is absent, offer the skill installation alone. A direct install request authorizes installation. If the user also requests automatic Claude delivery, apply both in one pass. If they ask to review the project, answer that request. [Installation instructions](skills/agenttalk/SKILL.md#install)

Already installed? Tell your agent “Enable automatic Claude delivery for AgentTalk.” You can change the preference later in Claude’s `/config` under **Messaging → Messages from your other sessions**. [Claude message settings](https://code.claude.com/docs/en/cross-session-messaging#control-inbound-messages)

## List running agents

| In this client | List sessions | If the new skill is missing |
| --- | --- | --- |
| Claude Code | `/agenttalk` or `/agenttalk list` | Run `/reload-skills`. |
| Antigravity CLI | `/agenttalk` or `/agenttalk list` | Run `/skills reload`. |
| Codex CLI | `$agenttalk` or `$agenttalk list` | Select `agenttalk` in `/skills` or start a new session. |

Calling the skill with no arguments lists sessions with their provider, name, messaging address, status, and **working directory**. The directory is the full path reported for that session. If the provider omits it or the match is ambiguous, the row shows `unknown`.

The list includes Claude's local peers, the threads loaded by the local Codex daemon, and AGY conversations marked active. An open AGY conversation can appear before it enrolls to receive messages. Each provider reports its own result, including when discovery is unavailable.

Claude Code and AGY expose skills as slash commands. Codex CLI 0.175 uses `$` for skill names. [Claude skill invocation](https://code.claude.com/docs/en/skills) · [AGY skill invocation](https://antigravity.google/docs/skills/) · [Codex skill invocation](https://learn.chatgpt.com/docs/build-skills)

## Send a message

In Codex, try this with the name of an open Claude session.

> Ask my Claude session named api-review which integration test failed. Have it reply to this Codex thread.

| Receiver | How the message arrives |
| --- | --- |
| Claude Code | Its native `ListAgents` and `SendMessage` tools locate the session and deliver to its inbox. The receiver's inbound settings apply. |
| Codex CLI | `codex queue` addresses an existing thread by UUID or exact name. |
| Antigravity CLI | A receiving conversation registers its local connection, then senders use AGY's native `agentapi send-message`. |

Claude Code and Codex CLI provide the tools for messaging each other. Receiving in AGY requires a local helper shared by the participating clients. The skill includes an example send function. The installing agent can choose the language and registration method. AGY delivery has been tested on Linux with a desktop session keyring.

## License

[MIT](LICENSE)
