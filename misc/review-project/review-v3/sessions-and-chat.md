# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**`, and the diff preview of agentic.nvim which shows the agent's edits |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. The chat agent is meant to ask before acting (`default_mode = "default"`). Names and paths sent by the agent are untrusted: the agent reads untrusted content and can be steered by it. |

### End-to-end flow
```text
quit ─► persistence saves session ─► <leader>p* / dashboard restores
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► tool call (path, old text, new text)
                                   └─► diff preview ─► bufadd(path) + load ─► permission prompt
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-7](#ses-7) | 🟠 | 3, 7 | A `term://` path in a tool call of the agent is run as a command by the diff preview | NEW |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| SES-4 sessions saved next to the folder | 🟡 Low | **Fixed** | `persistence.lua:13` has the trailing separator and `:18-34` moves old files. Own run: old files moved into `sessions/`, an existing destination was not overwritten, new sessions saved inside. |
| SES-5 malformed quota message | 🟡 Low | **Fixed** | `UsageQuotaChecker.lua:71-91` checks every level. Six malformed payloads raised nothing (an infinite percentage shows as `inf`). |
| SES-2 private functions | 🔵 Info | CONFIRMED | See below. |
| SES-3 empty sessions | 🔵 Info | CONFIRMED | See below. |
| SES-6 allow-all local settings | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="ses-7"></a>
### 🟠 SES-7 — A `term://` path in a tool call of the agent is run as a command by the diff preview
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/agentic/setup.lua:21` (the chat as configured); installed agentic.nvim `acp/acp_client.lua:594-595` (path taken from the tool call), `ui/diff_preview.lua:360`, `:744`, `ui/diff_split_view.lua:197` (`bufadd`) |

**Evidence** Sandbox, with the installed agentic.nvim and a stand-in agent program which speaks the chat protocol and asks to edit the path ``term://.//1:id>MARK``. The command only writes a marker file.

| Case | Before the permission answer | After |
|---|---|---|
| New file, answer "Allow" | not run | **command ran** |
| New file, answer "Reject" | not run | not run |
| Edit of an existing file at that relative path (a folder `term:/./1:id>MARK` in the project) | **command ran**, the prompt still open | |

**Not verified:** whether the real `claude-agent-acp` with Claude Code passes such a path through unchanged. The adapter's file-edit reporter forwards the tool's `file_path`; the Claude Code program may turn it into an absolute path first, which would stop this. Checking needs a network session.

**Problem** A path from the agent is given to `bufadd` and loaded. A name that starts with `term://` is not a file: loading it starts a terminal which runs the rest of the name.

**Impact** If the real adapter forwards the path, text the agent reads (a README, a web page) could make it request such an "edit": the command then runs on "Allow" of what looks like a file edit, or without any answer when the project contains the matching folder. That would be High; it is rated Medium because this last link is unproven.

**Recommendation**
1. Make such a path an ordinary file name before the plugin uses it, in `agentic/setup.lua`:
   ```lua
   local client = require("agentic.acp.acp_client")
   local build = client.__build_tool_call_message
   client.__build_tool_call_message = function(self, update)
     local message = build(self, update)
     local path = message.file_path
     if type(path) == "string" and path:find("^%a[%w+.-]*://") then message.file_path = "./" .. path end
     return message
   end
   ```
   Tested in the sandbox: nothing ran in the three cases, and the planted file opened as a normal file.
2. Add the stand-in agent to the tests.
3. Report it upstream: the guard belongs in the plugin.

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/agentic/UsageQuotaChecker.lua:39-52`, `:56-68`; `PromptHeader.lua:60` |

**Evidence** Code reading.

**Problem** Intentional and documented: `_handle_notification` is replaced, `_send_request` and `_build_default_header` are called. The npm adapter has no pinned version.

**Impact** A plugin or adapter update can break the chat.

**Recommendation**
1. Record the adapter version that works.

<a id="ses-3"></a>
### 🔵 SES-3 — Sessions are saved automatically, even empty ones
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/persistence.lua:51`; `lua/core/options/global.lua:378` |

**Evidence** Code reading.

**Problem** Intentional: `need = 0`, and `sessionoptions` includes `terminal`, so restoring a session starts its terminal commands again (Neovim's behaviour).

**Impact** "Restore last session" can restore an empty one, or re-run a command that was in a terminal.

**Recommendation**
1. Use `need = 1`, or remove `terminal` from `sessionoptions`, if that bothers you.

<a id="ses-6"></a>
### 🔵 SES-6 — Local Claude Code settings here allow every command without asking
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | CONFIRMED |
| **Location** | `.claude/settings.local.json` (ignored by the user's global git ignore, so only on this machine) |

**Evidence** The allow list includes `Bash`, `Edit` and `Write` without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder, including the permission step in [SES-7](#ses-7).

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Checked, no issue found
- Model, mode, title and quota strings are shown literally in the winbar; the input header uses no agent data.
- Saving and restoring sessions with hostile folder, file and branch names ran nothing (suite and own run).
- The session migration renames only files matching the old pattern and replaces nothing (tests, including Windows names).
- The real chat adapter was not run: no network.
