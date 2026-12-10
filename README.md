# AgentTalk

AgentTalk lets Claude Code, Codex CLI, and Antigravity CLI (AGY) exchange messages between existing conversations under the same local OS account. It ships as a single Markdown file in the Agent Skills format. [Agent Skills specification](https://agentskills.io/specification)

## Install

Download the raw skill file, give your agent the file or its local path, and ask it to install it. [AgentTalk skill file](skills/agenttalk/SKILL.md)

> Install this skill for the coding CLIs I use on this machine. Use their native messaging tools. If a helper is needed, reuse one or build it with tools I already have. Tell me which agents I can reach.

The same file works in all three clients. For manual installation, copy it to the personal skill directory listed for your client in the [installation instructions](skills/agenttalk/SKILL.md#install).

## Use it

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
