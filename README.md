# AgentTalk

AgentTalk is a skill for finding and messaging the Claude Code, Codex CLI, and Antigravity CLI (AGY) sessions running under your local OS account. [Agent Skills format](https://agentskills.io/specification)

## Install from the GitHub link

Paste `https://github.com/natanr123/agenttalk` into your coding agent. If it needs a prompt to open the link, say “Open this repository.” For a reinstall, send this message.

> Reinstall AgentTalk from https://github.com/natanr123/agenttalk

Use the install instructions from the requested revision. When Claude Code is available, ask the user the following question at the **start of each install and every requested reinstall**. Ask even if the installed files already match GitHub or a previous install recorded a delivery preference.

> Should AgentTalk enable automatic message delivery for this Claude profile? This applies to all peer senders and can release messages already waiting.

For an explicit install or reinstall, offer **Enable automatic delivery** and **Keep my current settings**. In Claude Code, use the `AskUserQuestion` dialog when available. Otherwise ask directly in chat. Wait for the answer before continuing setup or reporting completion. An explicit delivery choice in the current request already answers the question.

If the user shared only the link or asked to open it, briefly explain AgentTalk and offer **Install and enable**, **Install only**, and **Cancel** in one question. If Claude Code is absent, offer just the skill installation. For a request to review the repository, answer the review request. [Installation instructions](skills/agenttalk/SKILL.md#install)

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
