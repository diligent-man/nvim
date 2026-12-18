# Feature: Core editor (startup, options, keymaps, autocmds, backups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `lua/core/**` (`ui_input.lua` is judged in [completion](completion.md), `lang_highlight` in [syntax](syntax.md), `line_breaks.lua` with the routes it protects), `lua/plugins/which_key.lua`, `lua/plugins/colorscheme.lua`, `lua/utils/{PluginManager,keymap,utils,tabline,scrolling,constant}.lua` |
| **Assumptions** | A backup keeps the content a file had before a save, the newest 5 different versions per file (comment in `autocmd.lua`). Secrets are not meant to be copied (`global.lua`). Unused Alt keys must not fall through to `<Esc>` plus a command (`core/keymap/init.lua`). Command-line flags keep their stock meaning. |

### End-to-end flow
```text
init.lua ─► line_breaks (fnameescape refuses CR/LF) ─► pcall(PluginManager ─► lazy ─► plugins)
        └─► core ─► options ─► autocmds (term://, backups, :help) ─► :H ─► vim.ui.input / getcompletion ─► keymaps

:w ─► BufWritePre ─► name the backup, UTC (long name: copy it here) ─► write ─► BufWritePost ─► drop repeats, keep 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-25](#core-25) | 🟡 | 1, 6 | Moving a line past the first or last line raises `E16` and drops out of insert mode | NEW |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | CONFIRMED |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | CONFIRMED |
| [CORE-24](#core-24) | 🔵 | 1, 9 | The option files restate defaults, so `--cmd` settings of those are undone | CONFIRMED |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | CONFIRMED |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| CORE-20 backups ahead of the clock push out newer ones | 🟡 Low | **Fixed** | `autocmd.lua:222-230` treats a later stamp as oldest. Five future-dated backups, then three saves: `new0`, `new1`, `new2` and the two newest old ones were left. With that ordering disabled on a copy, 2 tests of `test_backups.py` fail. |
| CORE-13 | 🔵 Info | CONFIRMED | See below. |
| CORE-21 | 🔵 Info | CONFIRMED | `autocmd.lua:71-74`. |
| CORE-24 | 🔵 Info | CONFIRMED | See below. |
| CORE-15 | 🔵 Info | CONFIRMED | `global.lua:183` unchanged. |
| CORE-11 | 🔵 Info | CONFIRMED | `global.lua:135`, `:306`; `local_to_buffer.lua:95`; `keymap/common.lua`. |

---

## Findings

<a id="core-25"></a>
### 🟡 CORE-25 — Moving a line past the first or last line raises `E16` and drops out of insert mode
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 6 Error handling |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/core/keymap/common.lua:21-28` |

**Evidence** Sandbox, real keys: `<A-k>` in insert mode on the first line gave `E16: Invalid range` and left the editor in normal mode. `<A-j>` in normal mode on the last line gave `E16`.

**Problem** The mappings run `:m` without clamping the target. In insert mode they leave with `<ESC>` first, and the error aborts the mapping before `gi` returns.

**Impact** Text typed next is read as normal-mode commands. Stock Neovim also leaves insert mode on `<A-k>` (it reads it as `<Esc>k`), but the configuration maps the key to move lines, and maps unused Alt keys to nothing to prevent exactly this.

**Recommendation**
1. Use `<Cmd>` with a silent, clamped move that stays in the mode, for example for insert mode:
   ```lua
   { { "i" }, "<A-k>", "<Cmd>silent! move .-2<CR>", { desc = "Move line up" } },
   { { "i" }, "<A-j>", "<Cmd>silent! move .+1<CR>", { desc = "Move line down" } },
   ```
   (`==` can follow as `<Cmd>normal! ==<CR>`.) Add `silent!` to the normal and visual forms as well. Not tried.

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:125-128` |

**Evidence** Sandbox, saves of each name: `.env` and `x.key` were not copied; `.git-credentials`, `.pgpass`, `id_ecdsa`, `store.jks` and `secrets.yaml` were.

**Problem** `backupskip` is a list of names, which cannot cover every secret. Backups of deleted files are not removed.

**Impact** A copy of such a file can outlive the original, in the user's own data folder (which is private to the account).

**Recommendation**
1. Add the names you actually edit, e.g. `*/.git-credentials`, `*/.pgpass`, `*/id_ecdsa*`, `*.jks`.

<a id="core-21"></a>
### 🔵 CORE-21 — The `term://` override depends on the name of a Neovim-internal group
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/core/autocmd.lua:69-93` |

**Evidence** Code reading; the terminal tests pass on this Neovim.

**Problem** The handler replaces the autocommand of the group `nvim.terminal` and copies Neovim's parsing of the name.

**Impact** After an upgrade which renames the group or changes the handler, the protection against backticks in folder names could silently stop working.

**Recommendation**
1. Keep, and run the suite after every Neovim upgrade.

<a id="core-24"></a>
### 🔵 CORE-24 — The option files restate defaults, so `--cmd` settings of those are undone
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua` (note 4), e.g. `local_to_buffer.lua:65` |

**Evidence** Sandbox: `--cmd "set nofixeol ignorecase nohlsearch list mouse="` had no effect for any of the five.

**Problem** An option set to its default undoes a flag or `--cmd`. This is avoided for the options which have a flag; other lines still set a default.

**Impact** Surprises only with lines which change nothing otherwise (`fixendofline` is one which affects file bytes).

**Recommendation**
1. None needed; delete restated defaults when touching those files.

<a id="core-15"></a>
### 🔵 CORE-15 — `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:183`; `lua/plugins/luasnip/keymap.lua:22` |

**Evidence** Code reading; unchanged. review-v2 measured it: byte `0x08` opened the command-line window.

**Problem** Intentional mappings, but `^H` is Backspace in some terminals.

**Impact** On such a terminal, Backspace does not delete in command-line mode.

**Recommendation**
1. Keep if your terminals send DEL.

<a id="core-11"></a>
### 🔵 CORE-11 — Silent auto-save, shared clipboard, no undo file, no key to clear search highlight
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:135`, `:306`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua:17-18` |

**Evidence** Code reading; unchanged.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; no undo file; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved which you may have meant to discard (`:q!` still discards); undo history ends with the buffer.

**Recommendation**
1. Keep, or add a key for `:nohlsearch`.

---

## Checked, no issue found
- `line_breaks.lua`: the override is the first line of `init.lua`, so plugins see it; without it on a copy, 8 of the 14 tests of `test_line_breaks.py` fail.
- A first start with a failing, missing or interrupted plugin manager loads the core settings (`test_broken_plugins.py`).
- Backups of symlinked files, long names, unchanged saves, large files and failed writes pass their tests.
- `nvim -d a b` has the same diff settings as stock Neovim.
- Modelines: odd `ft=` values ran nothing (suite).
