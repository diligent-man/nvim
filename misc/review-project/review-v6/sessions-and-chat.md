# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**`, and the parts of agentic.nvim (pinned `4750d6c`) and persistence.nvim (pinned `166a79a`) which handle paths and names |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. When a session is not saved or restored, the user is told (`README.md`, "Sessions"). The chat agent asks before acting (`default_mode = "default"`). Names and paths, also those sent by the agent, are data and must never run. |

### End-to-end flow
```text
quit ─► persistence.save (wrapped): name too long / line break? ─► warn : mksession
<leader>p* / dashboard "s", "S" ─► persistence.load (wrapped): broken line in the file? ─► warn : "silent! source"
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► tool call (path, old, new)
              └─► plain_paths makes the path a file name ─► diff preview ─► bufadd + load ─► permission prompt
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-10](#ses-10) | 🟡 | 6, 12 | The "Session not saved" warning at quit cannot be seen; an older session is restored later | NEW |
| [SES-11](#ses-11) | 🔵 | 4 | Quitting while a chat edit waits for permission writes the unchanged file | NEW |
| [SES-9](#ses-9) | 🔵 | 6 | A folder with `%` in its name cannot be selected | DOWNGRADED (Low → Info) |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers and the path protection rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | CONFIRMED |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| SES-8 a line break in a name runs code at quit or restore | 🔴 High | **Fixed** | `persistence.lua:76-95` does not save such a session, `:114-136` does not restore one. `<C-M-b>` on a file in such a folder, then quit: nothing ran. `test_line_breaks_sessions.py` passes; with `harden` removed on a copy, 7 of its 8 tests fail. What is left is the notice, [SES-10](#ses-10). |
| SES-9 long path gets no session; `%` folder cannot be selected | 🟡 Low | **Downgraded** | The long-path part is fixed: no `E190`. The `%` part remains, see [SES-9](#ses-9). |
| SES-2 private functions | 🔵 Info | CONFIRMED | `plain_paths.lua:19-21`, `UsageQuotaChecker.lua:41-60`, `:104`, `PromptHeader.lua:60`. |
| SES-3 empty sessions | 🔵 Info | CONFIRMED | `persistence.lua:154`, `core/options/global.lua:380`. |
| SES-6 allow-all local settings | 🔵 Info | CONFIRMED | The allow list still holds unrestricted shell, edit and write. |

---

## Findings

<a id="ses-10"></a>
### 🟡 SES-10 — The "Session not saved" warning at quit cannot be seen; an older session is restored later
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 12 Operations & build |
| **Status** | NEW (came with the fix for SES-8 and SES-9) |
| **Location** | `lua/plugins/persistence.lua:103-111` (`vim.notify` while Neovim is leaving) |

**Evidence** Sandbox, real terminal UI, quit from a folder whose path is too long for a session file, and from a folder with a line break. The bytes `Session not saved: ...` are written to the terminal **before** the sequence which leaves the alternate screen (`ESC [?1049l`), and not again after it. The screen they are on is discarded as Neovim exits. The tests look for the bytes in the output (`test_line_breaks_sessions.py:16`, `:114`), not for where they land.

**Problem** The only notice is printed where the user never sees it. No key saves a session while Neovim is running, so there is no other occasion to learn of it. `README.md` says "you get a warning".

**Impact** The user believes the session was saved. For a line-break name, the session saved earlier for that folder is kept, and `<leader>ps` brings back that older state without a word (the suite asserts that the older session is kept). Nothing on disk is lost.

**Recommendation**
1. Tell the user while Neovim is still on screen: warn once from `BufAdd` and `DirChanged` when a name makes the session unsavable.
2. Or remember it: write the reason to a small file in the state folder at quit, and show it at the next `load()` for that folder.
3. Either way, keep the README sentence true. Neither option was tried.

<a id="ses-11"></a>
### 🔵 SES-11 — Quitting while a chat edit waits for permission writes the unchanged file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | NEW |
| **Location** | agentic.nvim `ui/diff_split_view.lua` (`open_split_view`: `vim.bo[bufnr].modified = true`); `lua/core/options/global.lua:135` (`autowriteall`) |

**Evidence** Sandbox, stand-in agent (`test_hostile_agent.agent_edit`), question on screen, then `:qa`:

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
| **Status** | DOWNGRADED (Low → Info): the part that lost sessions (long paths) is now handled; what remains is rare and in the plugin |
| **Location** | persistence.nvim `init.lua` (`select`) |

**Evidence** Sandbox: a session saved in a folder `a%b`, then `<leader>pS` and its number: `E344` with a traceback, working folder unchanged.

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
| **Location** | `lua/plugins/persistence.lua:154`; `lua/core/options/global.lua:380` |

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
| **Location** | `.claude/settings.local.json` (ignored by git through the user's global ignore file) |

**Evidence** The allow list includes shell, edit and write without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder.

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Checked, no issue found
- Agent paths with `scheme://` become plain file names (`test_hostile_agent.py`). The agent is given no file read or write capability by the client.
- A session file which holds a broken line is refused, also when it is the `x.vim` file a session sources at its end (`persistence.lua:60-67`, tests).
- If the trial `mksession` in `unsavable` fails, the save goes ahead (`persistence.lua:88-94`); the same write would then fail too. Read in the code, not provoked.
- The session migration renames only files matching the old pattern and replaces nothing (`persistence.lua:18-34`).
- The real chat adapter was not run (no network).
