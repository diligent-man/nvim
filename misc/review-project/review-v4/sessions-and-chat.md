# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**`, and the parts of agentic.nvim (pinned `4750d6c`) and persistence.nvim which handle paths and names |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. The chat agent asks before acting (`default_mode = "default"`). Names and paths sent by the agent are untrusted: it reads untrusted content and can be steered by it. |

### End-to-end flow
```text
quit ─► persistence saves session ─► <leader>p* / dashboard restores
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► tool call (path, old, new)
              └─► plain_paths makes the path a file name ─► diff preview ─► bufadd + load ─► permission prompt
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers and the path protection rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| SES-7 agent path run as a command | 🟠 Medium | **Fixed** | `agentic/plain_paths.lua` rewrites the path of every tool call, update and permission request. The 4 tests of `test_hostile_agent.py` pass with the stand-in agent. Own fuzz: 26 further paths (mixed slashes, `..`, `~`, `$HOME`, leading space or newline, `zipfile:`, `tarfile::`), each also in the `:p` and `:p:~:.` forms the plugin derives, loaded with `bufadd` + `bufload`: no terminal, no marker. Whether the real adapter forwards such a path at all is still unverified. |
| SES-2 private functions | 🔵 Info | CONFIRMED, one more | See below. |
| SES-3 empty sessions | 🔵 Info | CONFIRMED | See below. |
| SES-6 allow-all local settings | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers and the path protection rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/agentic/UsageQuotaChecker.lua:39-52`, `:55-67`, `:104`; `PromptHeader.lua:60`; `plain_paths.lua:18-29` |

**Evidence** Code reading.

**Problem** Intentional and documented: `_handle_notification` and `__build_tool_call_message` are replaced, `_send_request` and `_build_default_header` are called. The npm adapter has no pinned version.

**Impact** A plugin update can break the chat, or silently drop the path protection; `test_hostile_agent.py` would show the latter.

**Recommendation**
1. Run the suite after moving the pin; note the adapter version which works.

<a id="ses-3"></a>
### 🔵 SES-3 — Sessions are saved automatically, even empty ones
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/persistence.lua:51`; `lua/core/options/global.lua:380` |

**Evidence** Code reading.

**Problem** Intentional: `need = 0`, and `sessionoptions` includes `terminal`, so restoring a session starts its terminal commands again (Neovim's behaviour).

**Impact** "Restore last session" can restore an empty one, or re-run a command which was in a terminal.

**Recommendation**
1. Use `need = 1`, or remove `terminal` from `sessionoptions`, if that bothers you.

<a id="ses-6"></a>
### 🔵 SES-6 — Local Claude Code settings here allow every command without asking
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | CONFIRMED |
| **Location** | `.claude/settings.local.json` (not tracked by git) |

**Evidence** The allow list includes `Bash`, `Edit` and `Write` without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder.

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Checked, no issue found
- Model, mode, title and quota strings are escaped in the chat header; malformed quota payloads are ignored field by field (`UsageQuotaChecker.lua:69-91`).
- Saving and restoring sessions with hostile folder, file and branch names ran nothing (`test_hostile_sessions.py`); own run with a file named ``%:s+^+\=…`` (the shape of [CMP-7](completion.md#cmp-7)) restored it without running anything.
- The session migration renames only files matching the old pattern and replaces nothing.
- The real chat adapter was not run: no network.
