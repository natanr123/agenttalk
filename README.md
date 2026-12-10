# AgentTalk

AgentTalk is a skill for finding and messaging the Claude Code, Codex CLI, and Antigravity CLI (AGY) sessions running under your local OS account. [Agent Skills format](https://agentskills.io/specification)

## Install from the GitHub link

Paste `https://github.com/natanr123/agenttalk` into your coding agent. If the client needs an explicit instruction to open a link, say “Open this repository.”

If you’re the agent and the user has only shared the link or asked you to open it, briefly explain what AgentTalk does and ask this question.

> Would you like me to install AgentTalk for this CLI so you can list and message your running agents?

Wait for the answer before copying files, installing dependencies, or changing configuration. On yes, install for the current client or the clients the user names. On no, stop. A direct request to install already supplies confirmation. If the user asks to review or explain the project, answer that request. [Installation instructions](skills/agenttalk/SKILL.md#install)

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
