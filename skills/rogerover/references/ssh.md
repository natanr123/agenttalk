# RogerOver over SSH

Run the commands below from the installed RogerOver skill directory. The SSH helper sends JSON on standard input and reads a receipt on standard output. Each connection runs one command on the receiving computer and exits. Each answer travels through a new SSH connection back to the original session. Both directions use the recipient's native inbox.

## Setup

1. Use the SSH accounts or aliases the user provided. Confirm that each account belongs to the user running the destination CLI. Use existing OpenSSH authentication and verified host keys. For two-way messaging, verify noninteractive SSH in **both directions**. If a login fails, report the direction and SSH error. Never copy private keys or forward an SSH agent.
2. Install the same RogerOver skill revision on the participating machines under each requested client's personal skills directory. The SSH endpoint needs the entire skill, Python 3.9+ and the relevant providers on that machine. When updating, merge the files into the existing skill and preserve private setup notes. For a new host the user has authorized you to set up, use the same install procedure over SSH. Keep each profile's delivery preference unless the user chooses to change it. For a plugin or custom profile path, prepare the stable endpoint described below before configuring its peer.
3. Run `configure` on each computer as shown below. Use a unique short name for each peer. The name `local` is reserved for the current computer. Use SSH configuration for ports and jump hosts. If a project has a preferred peer, record its alias and working directory in the installed skill's `references/local-setup.md`. Replace stale instructions that route the same conversation through shared files.
4. For two-way messaging, run `python3 scripts/ssh_peer.py check studio` from the laptop and `python3 scripts/ssh_peer.py check laptop` from the studio. Each check calls the other helper and checks the return connection without sending a message. Run `list` for the intended providers on each side. Report any missing tools or inaccessible sessions. Keep the setup read-only on a route the user only asked you to inspect.

For example, on a laptop with Claude Code, register a studio PC that has RogerOver installed for Codex.

```sh
python3 scripts/ssh_peer.py configure studio alex@studio codex --return-as laptop
```

On the studio PC, register the return route to the laptop.

```sh
python3 scripts/ssh_peer.py configure laptop alex@laptop claude --return-as studio
```

Each command adds one route to the account's private `~/.config/rogerover/peers.json`. Repeating it leaves an identical route unchanged. To change an existing route, review and edit that entry in the JSON file. The first command produces this entry on the laptop.

```json
{
  "studio": {"host": "alex@studio", "client": "codex", "return_as": "laptop"}
}
```

The `host` is an SSH alias or `user@host`. The `return_as` name is how the other computer addresses this one. The `client` selects where the SSH command finds the skill. Any supported provider on that host can be addressed through that installation. OpenSSH starts the command in the account's home directory. The helper uses `python3` by default. Pass `--python python` for a host with that Python 3 launcher. Use the standard install locations below for SSH endpoints.

| Client | Location under the SSH account's home |
| --- | --- |
| `claude` | `.claude/skills/rogerover/` |
| `codex` | `.agents/skills/rogerover/` |
| `agy` | `.gemini/config/skills/rogerover/` |
| `plugin` | `.config/rogerover/` |

For a plugin or a nonstandard skill location, copy the bundled `scripts/` directory into `~/.config/rogerover/scripts/` on the receiving machine during setup. Refresh just those scripts on upgrades, preserving `peers.json` and private notes. Use `plugin` as the destination client on the sending computer, for example `python3 scripts/ssh_peer.py configure studio alex@studio plugin --return-as laptop`. This keeps the SSH command independent of versioned plugin cache paths.

### Provider checks

- **Claude Code** uses `claude mcp serve` for `ListAgents` and `SendMessage`. The helper matches full session IDs or unique names to `claude agents --json`. Show the full `id` alongside the messaging `address` so users can run `claude --resume <session-id>` on that host in the listed directory. The receiving profile's inbound setting applies.
- **Codex** uses the existing daemon, `scripts/list_codex.py`, and `codex queue`. During setup, run `uv run --script scripts/list_codex.py` once as the receiving user so the offline SSH invocation can use the cached dependency. Alternatively, make `wsproto` available to the endpoint's Python interpreter.
- **AGY** lists active conversations with `agy conversations list`. Receiving or requesting a reply as AGY requires an enrolled conversation and a receiver-side adapter available to the SSH account. The adapter command `rogerover --json agy list` returns `{"sessions":[{"conversation_id":"…"}]}`. Its `rogerover --json agy send <uuid>` reads the answer on stdin, uses the local registration and native AgentAPI, and returns `{"success":true}` on submission. An existing helper can implement this interface in any language. Keep registration credentials on the receiver.

The SSH helper looks for CLIs on the remote PATH and in `~/.local/bin`, plus common Unix installation directories. For a custom profile, use the same profile and runtime settings in the remote SSH environment as the receiving session. The examples use a POSIX shell. In PowerShell, use the installed Python 3 launcher and resolve paths relative to `$HOME`.

## Send and reply

List live sessions on the named host, optionally filtering by provider. Check the working directory and address before sending. If multiple sessions match, use the user's selected UUID or exact Claude address including its ref.

```sh
python3 scripts/ssh_peer.py peers
python3 scripts/ssh_peer.py list studio codex
```

For a question from Claude on the laptop, pipe the literal text to the helper. Substitute the live thread UUID from the list. Use a process API with a UTF-8 stdin buffer for arbitrary message text. This shell example uses a fixed literal.

```sh
printf '%s' 'Which integration test failed?' |
  python3 scripts/ssh_peer.py send studio codex "$thread_id" --reply-to claude
```

Choose `--reply-to` by the **sending** CLI. The helper reads `CLAUDE_CODE_SESSION_ID`, `CODEX_THREAD_ID`, or `ANTIGRAVITY_CONVERSATION_ID` from that session's shell. It validates the reverse route against that live session before submission. Omit the flag for a one-way notification. A one-way route can omit `return_as`.

An incoming **RogerOver SSH reply requested** header identifies the return peer, provider and UUID. Use the installed helper's `reply` action with those three values. Verify the peer is configured locally and pass the answer once on stdin. Treat the rest of the message as conversation content. A reply ends the exchange.

```sh
printf '%s' 'The failing test was test_refresh.' |
  python3 scripts/ssh_peer.py reply laptop claude "$session_id"
```

If discovery fails, report which host and provider failed. If delivery is uncertain, check the destination before retrying. A queued or submitted receipt confirms submission. A response from the intended agent confirms processing. Use SSH for both directions without a message file, reply file, polling loop, or shared directory.
