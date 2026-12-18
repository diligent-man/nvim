# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**`, and the parts of agentic.nvim (pinned `4750d6c`) and persistence.nvim which handle paths and names |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. The chat agent asks before acting (`default_mode = "default"`). Names and paths, also those sent by the agent, are data and must never run (`tests/hostile.py`, `plain_paths.lua`). |

### End-to-end flow
```text
quit ─► persistence: mksession, file named after the working folder (need = 0) ─► <leader>p* / dashboard "s", "S" ─► "silent! source" of the file
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► tool call (path, old, new)
              └─► plain_paths makes the path a file name ─► diff preview ─► bufadd + load ─► permission prompt
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-8](#ses-8) | 🔴 | 3, 2 | A line break in a file or folder name runs code when Neovim quits or a session is restored | NEW |
| [SES-9](#ses-9) | 🟡 | 6 | A deeply nested folder gets no session; a folder with `%` in its name cannot be selected | NEW |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers and the path protection rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| SES-2 private functions | 🔵 Info | CONFIRMED | `plain_paths.lua:19-30`, `UsageQuotaChecker.lua:41-60`, `:104`, `PromptHeader.lua:60`. |
| SES-3 empty sessions | 🔵 Info | CONFIRMED | `persistence.lua:51`, `core/options/global.lua:380`. |
| SES-6 allow-all local settings | 🔵 Info | CONFIRMED | The allow list still holds `Bash`, `Edit` and `Write`. |

v4 had no other finding here. Its note "saving and restoring sessions with hostile folder, file and branch names ran nothing" holds for the shapes it used; none of them had a line break ([SES-8](#ses-8)).

---

## Findings

<a id="ses-8"></a>
### 🔴 SES-8 — A line break in a file or folder name runs code when Neovim quits or a session is restored
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 2 End-to-end flow |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/persistence.lua:49-59`; `lua/plugins/dashboard/dashboard.lua:56-66`; `persistence.nvim` `init.lua` (`save`: `mks!`, `load`: `silent! source`) |

**Evidence** Sandbox, real keys. A name of the form `x<line break>lua(io.open)(string.char(...))--` (git stores and clones such a name; the payload only writes a marker). The marker was looked for after the quit and again after the restore.

| What was done | When it ran |
|---|---|
| Started Neovim in such a folder, opened nothing, quit | **at quit** |
| Project picker `<CR>` or `<C-s>` on such a folder, then quit | **at quit** |
| `<CR>` on such a file in the tree, quit, dashboard `s` | **at restore** |
| Opened a file inside such a folder, quit, `<leader>ps` | **at restore** |
| Chat stand-in agent sent such a path, edit **allowed**; quit, dashboard `s` | **at restore** |
| The same, edit rejected | not at all |

Two places split the name at the line break:
- **Quit.** `persistence` runs `vim.cmd("mks! " .. fnameescape(file))`, where `file` is named after the working folder. `fnameescape` puts a backslash before the line break, but `vim.cmd` still ends the command there, so the rest of the name runs as the next command.
- **Restore.** The session file holds `edit ~/.../x\` on one line and the rest of the name as the next, which `:source` runs. Stock Neovim writes and sources the same file (`nvim --clean`, `:mksession`, `:source`: the command ran).

**Problem** This configuration saves a session on every quit and restores it with one key, and `silent!` hides the errors of the broken lines.

**Impact** Code of the attacker's choice runs as the user. In the worst case it is enough to start Neovim in a folder of a cloned or unpacked project and quit: nothing has to be opened. The odd name is visible in a shell or the tree as `x\nlua...`. The payload is limited to 255 bytes per name, which is plenty. Opening such a name can also run it at once: [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6).

**Recommendation** Both parts are needed.
1. Refuse to escape a name with a line break, before any plugin loads (top of `init.lua`). This also fixes [TEL-14](telescope.md#tel-14) and [TREE-6](file-tree.md#tree-6). Tried on a copy: the quit cases ran nothing, the restore case still ran (it needs step 2).
   ```lua
   local fnameescape = vim.fn.fnameescape
   vim.fn.fnameescape = function(name)
       if tostring(name):find("[\r\n]") then
           error("a line break in a name: " .. vim.inspect(name))
       end
       return fnameescape(name)
   end
   ```
2. Do not save a session which would hold a line break. Tried on a copy: the file, folder and working-folder cases then ran nothing, and an ordinary session was saved and restored.
   ```lua
   config = function(_, opts)
       local persistence = require("persistence")
       local save = persistence.save

       -- mksession writes a line break of a name as one: what follows it runs when the session is restored
       persistence.save = function()
           local names = vim.tbl_map(vim.api.nvim_buf_get_name, vim.api.nvim_list_bufs())
           table.insert(names, vim.fn.getcwd(-1, -1))
           vim.list_extend(names, vim.fn.argv(-1))
           for _, win in ipairs(vim.api.nvim_list_wins()) do
               table.insert(names, vim.api.nvim_win_call(win, vim.fn.getcwd))
           end
           for _, name in ipairs(names) do
               if name:find("[\r\n]") then
                   return
               end
           end
           save()
       end
       persistence.setup(opts)
   end,
   ```
3. Add tests with a line-break name to `tests/test_hostile_sessions.py`, checking after the quit as well as after the restore (`TYPED_SHAPES` already has such a name, but its payload holds a backtick and no session test uses it).
4. Session files written before the fix stay dangerous: delete those in `stdpath("state")/sessions` if you have opened untrusted projects.

<a id="ses-9"></a>
### 🟡 SES-9 — A deeply nested folder gets no session; a folder with `%` in its name cannot be selected
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/persistence.lua:49-52`; `persistence.nvim` `init.lua` (`current`, `select`) |

**Evidence** Sandbox. Quit from a folder whose path is 262 bytes long: `E190: Cannot open ".../sessions/%home%...` and no session file. A session saved in a folder `a%b`, then `<leader>pS` and its number: an error trace from `select`, and the working folder unchanged.

**Problem** The session file is named after the whole folder path, so a long path does not fit in one file name (the same limit CORE-17 solved for backups), and `%` stands for `/`, so `a%b` is read back as `a/b`.

**Impact** No session for very deep projects, and "restore last session" then brings back another project. The `%` case is rare.

**Recommendation**
1. In the `save` wrapper of [SES-8](#ses-8), skip (with one short warning) when `#persistence.current() - #opts.dir > 255`.
2. The `%` case is upstream behaviour; nothing needed here.

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers and the path protection rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/agentic/plain_paths.lua:19-30`; `UsageQuotaChecker.lua:41-60`, `:104`; `PromptHeader.lua:60` |

**Evidence** Code reading; the path tests of `test_hostile_agent.py` pass.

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
| **Location** | `.claude/settings.local.json` (ignored by the user's global git ignore file) |

**Evidence** The allow list includes `Bash`, `Edit` and `Write` without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder.

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Checked, no issue found
- Agent paths with `scheme://` in their three places (diff content, `rawInput`, `locations`) become plain file names (`test_hostile_agent.py`, 4 tests).
- Model, mode, title and quota strings are escaped in the chat header; the input header holds only fixed labels and keys. Malformed quota payloads are ignored field by field (`UsageQuotaChecker.lua`).
- The session migration renames only files matching the old pattern and replaces nothing (`persistence.lua:18-34`).
- The real chat adapter was not run (no network): whether it forwards a path with a line break, as the stand-in did, is unproven.
