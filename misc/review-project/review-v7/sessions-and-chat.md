# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**`, and the parts of agentic.nvim (pinned `4750d6c`) and persistence.nvim (pinned `166a79a`) which handle paths and names |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. When a session is not saved or restored, the user is told (`README.md`, "Sessions"). The chat agent asks before acting (`default_mode = "default"`). Names and paths, also those sent by the agent, are data and must never run. |

### End-to-end flow
```text
start / BufAdd / DirChanged ─► name which makes the session unsavable? ─► warn once
quit ─► persistence.save (wrapped): name too long / line break? ─► warn : mksession
<leader>p* / dashboard "s", "S" ─► persistence.load (wrapped): broken line in the file? ─► warn : "silent! source"
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► tool call (path, old, new)
              └─► plain_paths makes the path a file name ─► diff preview ─► bufadd + load ─► permission prompt
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-11](#ses-11) | 🔵 | 4 | Quitting while a chat edit waits for permission writes the unchanged file | CONFIRMED |
| [SES-9](#ses-9) | 🔵 | 6 | A folder with `%` in its name cannot be selected | CONFIRMED |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers and the path protection rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | CONFIRMED |

Restoring a session which holds a terminal window also ends in insert mode: the cause is an autocommand of the core, see [CORE-27](core.md#core-27).

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| SES-10 the "not saved" warning cannot be seen | 🟡 Low | **Fixed** | `persistence.lua:141-184` warns while Neovim is running. Sandbox, read from the screen: started in a folder with a line break (dashboard and with a file), in a folder too long for a session file, with a file named with a line break, and after `chdir` into such a folder: the warning was visible each time. |
| SES-11 | 🔵 Info | CONFIRMED | Run again, see below. |
| SES-9 `%` folder | 🔵 Info | CONFIRMED | Run again, see below. |
| SES-2 private functions | 🔵 Info | CONFIRMED | `plain_paths.lua:19-21`, `UsageQuotaChecker.lua:41-60`, `:104`, `PromptHeader.lua:60`. |
| SES-3 empty sessions | 🔵 Info | CONFIRMED | `persistence.lua:197` (`need = 0`), `core/options/global.lua:380`. |
| SES-6 allow-all local settings | 🔵 Info | CONFIRMED | The allow list still holds unrestricted shell, edit and write. |

---

## Findings

<a id="ses-11"></a>
### 🔵 SES-11 — Quitting while a chat edit waits for permission writes the unchanged file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | agentic.nvim `ui/diff_split_view.lua` (`open_split_view`: `vim.bo[bufnr].modified = true`); `lua/core/options/global.lua:135` (`autowriteall`) |

**Evidence** Sandbox, stand-in agent, question on screen, then `:qa`:

| Edited path | After quit |
|---|---|
| A new file | not created |
| An existing file holding `keep me` without a final newline | rewritten as `keep me\n` |

**Problem** While the diff is shown, the plugin marks the real buffer modified as a guard. `autowriteall` then writes it on quit. The proposed text is in a separate scratch buffer and is not written.

**Impact** A file the user did not edit is written: a new time stamp, a backup, a final newline if it had none. The content is otherwise the original.

**Recommendation**
1. None needed. Answer the question before quitting if this matters.

<a id="ses-9"></a>
### 🔵 SES-9 — A folder with `%` in its name cannot be selected
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 6 Error handling |
| **Status** | CONFIRMED |
| **Location** | persistence.nvim `init.lua` (`select`) |

**Evidence** Sandbox: a session saved in a folder `a%b`, then `<leader>pS` and its number: `E344` for `.../a/b`, working folder unchanged.

**Problem** The session file name uses `%` for `/`, so `a%b` is read back as `a/b`. Upstream behaviour.

**Impact** Such a session cannot be restored from the list. `<leader>ps` inside the folder is not affected by this.

**Recommendation**
1. None needed.

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers and the path protection rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/agentic/plain_paths.lua:19-21`; `UsageQuotaChecker.lua:41-60`, `:104`; `PromptHeader.lua:60` |

**Evidence** Code reading; the path tests of `test_hostile_agent.py` pass.

**Problem** Intentional and documented. The npm adapter has no pinned version.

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
| **Location** | `lua/plugins/persistence.lua:197`; `lua/core/options/global.lua:380` |

**Evidence** Code reading; the restore of a terminal window was run for [CORE-27](core.md#core-27).

**Problem** Intentional: `need = 0`, and `sessionoptions` includes `terminal`, so restoring a session starts its terminal commands again (Neovim's behaviour).

**Impact** "Restore last session" can restore an empty one, or run again a command which was in a terminal.

**Recommendation**
1. Use `need = 1`, or remove `terminal` from `sessionoptions`, if that bothers you.

<a id="ses-6"></a>
### 🔵 SES-6 — Local Claude Code settings here allow every command without asking
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | CONFIRMED |
| **Location** | `.claude/settings.local.json` (ignored by git through the user's global ignore file) |

**Evidence** The allow list includes shell, edit and write without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder.

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Checked, no issue found
- Agent paths with `scheme://` become plain file names (`test_hostile_agent.py`).
- Loading a buffer of a tar or zip file named with shell and `expand()` payloads ran nothing (stock Neovim, which the diff preview would reach).
- A session file which holds a broken line is refused, also the `x.vim` file a session sources at its end (`persistence.lua:43-69`, tests).
- The early warning writes a trial session and restores `v:this_session`; it stays quiet for ordinary names and a stopped session (tests).
- The session migration renames only files matching the old pattern and replaces nothing (`persistence.lua:18-34`).
- The real chat adapter was not run (no network).
