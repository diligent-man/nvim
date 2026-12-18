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
        └─► core ─► options ─► autocmds (term://, TermOpen, backups, :help) ─► :H ─► vim.ui.input / getcompletion ─► keymaps

:w ─► BufWritePre ─► name the backup, UTC (long name: copy it here) ─► write ─► BufWritePost ─► drop repeats, keep 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-26](#core-26) | 🟡 | 1 | `autoindent` is off: `cc` drops a line's indentation in files without an indent script | NEW |
| [CORE-27](#core-27) | 🟡 | 1, 2 | A restored session with a terminal window leaves the file window in insert mode | NEW |
| [CORE-28](#core-28) | 🟡 | 1 | "Split with a new file" keys lack the space, so the typed name makes an unknown command | NEW |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | CONFIRMED |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | CONFIRMED |
| [CORE-24](#core-24) | 🔵 | 1, 9 | The option files restate defaults, so `--cmd` settings of those are undone | CONFIRMED |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | CONFIRMED |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |
| [CORE-29](#core-29) | 🔵 | 1 | A line moved up past a closed fold lands inside the folded block | NEW |

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| CORE-25 moving a line past the first or last line raises `E16` | 🟡 Low | **Fixed** | `keymap/common.lua:10-25` clamps the target. Real keys: `3<A-j>`, `99<A-k>`, `<A-j>` on the last line, `2<A-j>` and `9<A-k>` on a selection raised no error; closed folds moved as a whole; `<A-k>` in insert mode on line 1 stayed in insert mode. Covered by `test_core.py:421-575`. |
| CORE-13 | 🔵 Info | CONFIRMED | See below. |
| CORE-21 | 🔵 Info | CONFIRMED | `autocmd.lua:69-93`. |
| CORE-24 | 🔵 Info | CONFIRMED | See below. |
| CORE-15 | 🔵 Info | CONFIRMED | `global.lua:183` unchanged. |
| CORE-11 | 🔵 Info | CONFIRMED | `global.lua:135`, `:306`; `local_to_buffer.lua:95`; `keymap/common.lua:42-43`. |

---

## Findings

<a id="core-26"></a>
### 🟡 CORE-26 — `autoindent` is off: `cc` drops a line's indentation in files without an indent script
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/core/options/local_to_buffer.lua:22` |

**Evidence** Sandbox, real keys, in `.txt`, `.toml` and `.conf` files, compared with `nvim --clean`:

| Keys on an indented line | This configuration | Stock |
|---|---|---|
| `cc` then `x` | `x` | `    x` |
| `<CR>` in the middle of the line | the new line keeps the space after the cursor (`    x aaaa`) | `    xaaaa` |

`O` and `gqq` behaved as stock.

**Problem** The line sets `autoindent = false` with the note "use smartindent instead". `smartindent` does not replace it: it adds to it for C-like text. Neovim's default is on.

**Impact** In a filetype without its own indent expression, changing a line loses its indentation, which has to be typed again. `u` restores the line.

**Recommendation**
1. Delete line 22, so that the stock default applies. Not tried.

<a id="core-27"></a>
### 🟡 CORE-27 — A restored session with a terminal window leaves the file window in insert mode
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 2 End-to-end flow |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/core/autocmd.lua:100-102` |

**Evidence** Sandbox: a tab with a file window (focused) and a terminal window, quit, then `<leader>ps`. The mode in the file window was insert. Typing `dd` inserted the two letters (`ddone`), and quitting wrote them to disk. `nvim -S` of the same layout in stock Neovim stayed in normal mode.

**Problem** Every `TermOpen` runs `startinsert`. Restoring a session opens the terminal while another window is, or becomes, the current one, and the mode applies there.

**Impact** Keys meant as commands are typed into the file, and `autowriteall` saves them on quit or buffer switch. It needs a session saved with a terminal window, and the inserted text is visible.

**Recommendation**
1. Start insert mode only for the current terminal and not while a session is loading (tried on a copy: a new `:terminal` still started in terminal mode, the restored session was in normal mode, and the full suite passed):
   ```lua
   cr_aucmd("TermOpen", {
       callback = function(args)
           if vim.g.SessionLoad ~= 1 and args.buf == vim.api.nvim_get_current_buf() then
               vim.cmd.startinsert()
           end
       end,
   })
   ```

<a id="core-28"></a>
### 🟡 CORE-28 — "Split with a new file" keys lack the space, so the typed name makes an unknown command
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/core/keymap/windows.lua:19`, `:22` |

**Evidence** Sandbox, real keys: `<leader>wvS` left `:vs` on the command line with the cursor after the `s`. Typing `new.txt<CR>` gave `vsnew.txt` and `E492: Not an editor command`. `<leader>wsP` does the same with `:sp`.

**Problem** The mappings are described as opening a split for a file name to be typed, but their right-hand sides end without a space.

**Impact** The key does what it says only if a space is typed first.

**Recommendation**
1. Use `":vs "` and `":sp "`. Not tried.

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:125-128` |

**Evidence** Sandbox, saves of each name: `.env` and `x.key` were not copied; `.git-credentials`, `.pgpass`, `id_ecdsa`, `store.jks`, `secrets.yaml` and `plain.txt` were. The backup folder was created with mode `0755`, and the backup kept the file's mode (`0644`) even when the file sat in a `0700` folder.

**Problem** `backupskip` is a list of names, which cannot cover every secret. Backups of deleted files are not removed.

**Impact** A copy of such a file can outlive the original. It is outside the protecting folder of the original, so who can read it depends on the permissions of the home and state folders (the state folder was `0700` in the sandbox; the real one was not inspected).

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
| **Location** | `lua/core/options/global.lua:135`, `:306`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua:42-43` |

**Evidence** Code reading; unchanged.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; no undo file; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved which you may have meant to discard (`:q!` still discards); undo history ends with the buffer.

**Recommendation**
1. Keep, or add a key for `:nohlsearch`.

<a id="core-29"></a>
### 🔵 CORE-29 — A line moved up past a closed fold lands inside the folded block
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/keymap/common.lua:5`, `:48-57` |

**Evidence** Sandbox: with lines 2-4 closed in a fold and the cursor on line 5, `<A-k>` gave the order `L1 L2 L3 L5 L4 L6 L7`, between the fold's lines. `:m .-2` in stock Neovim gives the same order.

**Problem** A fold moves as a whole when the cursor is on it (comment in `common.lua`), but a neighbouring line does not jump over one.

**Impact** The line stays visible but sits inside the block it was meant to pass. This is stock `:m` behaviour, which the previous mappings had too.

**Recommendation**
1. None needed; undo with `u`.

---

## Checked, no issue found
- `line_breaks.lua`: the override is still the first line of `init.lua`; its tests pass.
- A first start with a failing, missing or interrupted plugin manager loads the core settings (`test_broken_plugins.py`).
- Backups of symlinked files, long names, unchanged saves, large files, failed writes and future-dated names pass their tests.
- `vim.cmd.edit` and `vim.cmd.diffsplit` with names holding a line break, a carriage return, `|` or a backtick, with magic off, took the name literally; `:cfirst` on such quickfix entries ran nothing.
- Window keys rotate, exchange, move to a side and move to a new tab worked. `columns` follows the terminal and `--cmd`.
- The sign defined as a link to itself does no harm: git signs were still drawn in green.
- Modelines: odd `ft=` values ran nothing (suite).
