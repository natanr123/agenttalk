<p align="center">
  <img src="assets/icon.png" width="96" height="96" alt="Two handheld radios exchanging a signal">
</p>

<h1 align="center">RogerOver</h1>
<p align="center"><strong>Your coding agents are on the same frequency.</strong></p>
<p align="center">
  <a href="#install">Install</a> ·
  <a href="#find-a-session">Find a session</a> ·
  <a href="#connect-two-computers">SSH setup</a> ·
  <a href="https://github.com/natanr123/rogerover/releases">Releases</a>
</p>

Ask Claude Code which test failed in a Codex session on another computer. Get the answer back in the conversation you already have open.

![Illustrated exchange. Claude Code on a laptop asks Codex on a studio PC which test failed. Codex reports a 401 in test_refresh and replies over SSH.](assets/rogerover.gif)

RogerOver finds running **Claude Code**, **Codex CLI** and **Antigravity CLI** sessions by project. It uses each client's native messaging tools. Across computers, questions and replies travel directly over SSH. No relay server, shared inbox files or extra background service.

## Install

Paste this into your coding agent.

> Install RogerOver from https://github.com/natanr123/rogerover

The agent installs the [skill](skills/rogerover/SKILL.md) for the current client and checks which providers are available. If Claude Code is installed, you choose whether to accept peer messages automatically or keep your current settings. You can also download the [skill ZIP](https://github.com/natanr123/rogerover/releases/latest/download/rogerover-skill.zip).

**For the installing agent** — Read the [install instructions](skills/rogerover/SKILL.md#install) from the requested revision first. When given only the link, offer to install. At the start of every install and requested reinstall with Claude Code available, ask about automatic delivery and wait for the answer, even when the installed files match. Use `AskUserQuestion` in Claude Code when available. An explicit choice in the current request counts as the answer.

<details>
<summary>Install with the skills CLI</summary>

With Node.js installed, choose the clients and installation scope when prompted.

```sh
npx skills add natanr123/rogerover --skill rogerover
```

Then ask your agent to **finish RogerOver setup**. The package manager installs the files. The agent checks the native tools, offers Claude delivery settings and configures any requested SSH peers.

</details>

<details>
<summary>Install as a plugin in Claude Code, Codex CLI or Antigravity</summary>

Choose one installation method per client to avoid duplicate commands. These plugin marketplaces live in this repository.

**Claude Code** — Run this inside Claude Code, then use `/reload-plugins` if needed.

```text
/plugin install rogerover --marketplace natanr123/rogerover
```

**Codex CLI** — Run these commands in a terminal, then open Codex.

```sh
codex plugin marketplace add natanr123/rogerover
codex plugin add rogerover@rogerover
```

**Antigravity CLI** — Install from a checkout.

```sh
git clone https://github.com/natanr123/rogerover.git
agy plugin install ./rogerover
```

After installing, ask your agent to **finish RogerOver setup**. To list sessions through the plugin, use `/rogerover:rogerover list` in Claude Code, select `rogerover:rogerover` in Codex's skills picker, or use `/rogerover list` in Antigravity.

</details>

## Find a session

| Personal skill | List running agents | Refresh after installation |
| --- | --- | --- |
| Claude Code | `/rogerover` | `/reload-skills` |
| Codex CLI | `$rogerover list` | Select `rogerover` in `/skills` or start a new session |
| Antigravity CLI | `/rogerover` | `/skills reload` |

The list includes this computer and configured peers. Add `list local` for this computer only or `list studio` for one peer. Here is an example with two projects.

| Host | Provider | Session / address | Session ID | Status | Working directory |
| --- | --- | --- | --- | --- | --- |
| laptop | Claude Code | `web [71be32]` | `e60b74a1-1860-435e-a273-a2d21dad907f` | idle | `/home/alex/web` |
| studio | Codex CLI | API tests | `019b1075-b67b-70f1-a919-7caa7d383770` | active | `/home/alex/api` |

Claude uses the short reference for messaging. To [resume the conversation](https://code.claude.com/docs/en/cli-reference), run `claude --resume <session-id>` with the full UUID in that project's directory on the listed computer. Ambiguous or missing values appear as `unknown`.

## Ask for a reply

Tell your agent which project you mean and where the answer should go.

> Ask the Claude session working in my web project what response code it expects. Have it reply here.

> Ask the Codex session in the API project on studio which test failed. Reply here with the test name and error.

A submission receipt means the receiving tool accepted the message. The agent's reply confirms it processed the question. If a session closes or a connection fails, check delivery before retrying.

## Connect two computers

Both accounts need Python 3.9+, OpenSSH, and access to the destination CLI. For replies, each computer must be able to SSH to the other using an existing verified login. Give your agent both destinations.

> Set up RogerOver for Claude Code on this laptop and Codex on alex@studio. The studio can SSH back as alex@laptop. Verify both directions.

RogerOver checks the return route to the originating session before submitting a question. It stores peer names and routes in `~/.config/rogerover/peers.json`. Messages travel on SSH standard input. [SSH setup, checks and examples](skills/rogerover/references/ssh.md)

## What each client needs

| Client | Discovery and delivery |
| --- | --- |
| Claude Code | `ListAgents` and `claude agents --json` find live peers. `SendMessage` delivers to the chosen address, subject to the receiver's settings. |
| Codex CLI | The existing app server lists loaded threads. The bundled discovery script uses `uv` or Python with `wsproto`. `codex queue` targets a thread by UUID. |
| Antigravity CLI | Active conversations appear before enrollment. Receiving messages requires a local registration helper and an enrolled conversation. The skill includes an [example using AgentAPI](skills/rogerover/SKILL.md#enroll-an-agy-receiver). |

**Claude delivery** — Enabling automatic delivery applies to all peer senders for that Claude profile and can release messages already waiting. You can change it in [Claude's messaging settings](https://code.claude.com/docs/en/cross-session-messaging#control-inbound-messages). Normal client history and permission settings still apply.

## License

[MIT](LICENSE)
