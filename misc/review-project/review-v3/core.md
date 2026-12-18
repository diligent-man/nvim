# Feature: Core editor (startup, options, keymaps, autocmds)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `lua/core/**` (`lang_highlight` is in [syntax](syntax.md)), `lua/plugins/which_key.lua`, `lua/plugins/colorscheme.lua`, `lua/utils/{PluginManager,keymap,utils,tabline,scrolling,constant}.lua` |
| **Assumptions** | A backup is meant to keep the content a file had before a save, at most 5 per file (comment in `autocmd.lua`). Secrets are not meant to be copied (comment in `global.lua`). Command-line flags of `nvim` are meant to keep their stock meaning. |

### End-to-end flow
```text
init.lua ─► utils.PluginManager ─► lazy ─► plugins ─► colorscheme + highlights
        └─► core ─► options ─► autocmds (term://, backups) ─► :H ─► vim.ui.input ─► keymaps ─► Java highlight

:w ─► BufWritePre ─► name the backup ─► Neovim writes it ─► BufWritePost ─► prune to 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-16](#core-16) | 🟠 | 1, 4 | The flags `-R`, `-b`, `-M` and `-m` are undone by the option files | NEW |
| [CORE-17](#core-17) | 🟡 | 4, 6 | A file with a name of 229 bytes or more cannot be saved with `:w` | NEW |
| [CORE-18](#core-18) | 🟡 | 4, 5 | Saving an unchanged file pushes the pre-edit backup out | NEW |
| [CORE-19](#core-19) | 🟡 | 6 | A missing colorscheme stops the whole core configuration | NEW |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | DOWNGRADED |
| [CORE-20](#core-20) | 🔵 | 4 | Backup age is ordered by local time | NEW |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | NEW |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | CONFIRMED |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| CORE-12 | 🟠 Medium | **Fixed** | Sandbox: eight writes within milliseconds through a symlink left the newest five, each with its own content (`v3`..`v7`). The name now carries microseconds (`autocmd.lua:181-182`); `test_saves_within_one_second_keep_every_earlier_version` passes. The loss of the pre-edit copy through *unchanged* saves is a different path, [CORE-18](#core-18). |
| CORE-13 | 🟡 Low | **Main part fixed**, rest Info | See [CORE-13](#core-13). |
| CORE-14 | 🟡 Low | **Fixed** | `autocmd.lua:56` uses `vim.hl.hl_op or vim.hl.on_yank`. `:checkhealth vim.deprecated` showed no `vim.hl` warning (only one from a third-party plugin). |
| CORE-15 | 🔵 Info | CONFIRMED | Code unchanged. |
| CORE-11 | 🔵 Info | CONFIRMED | Code unchanged. |

---

## Findings

<a id="core-16"></a>
### 🟠 CORE-16 — The flags `-R`, `-b`, `-M` and `-m` are undone by the option files
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/core/options/local_to_buffer.lua:42`, `:62`, `:80-81`, `:86`; `lua/core/options/global.lua:133`, `:437` |

**Evidence** Sandbox, this configuration compared with stock Neovim:

| Flag | Stock | With this configuration |
|---|---|---|
| `-R` (read-only, also `view`) | `readonly` on | `readonly` off. `nvim -R a.txt`, change a line, `:q`: the change was **written to disk without asking**. Stock Neovim with `autowriteall` and `confirm` set kept the original. |
| `-b` (binary) | `binary` on, `:w` keeps the bytes | `binary` off, `:w` **added a newline** to a file that had none |
| `-M` (no modifications) | edits refused | startup stops: `E21: Cannot make changes, 'modifiable' is off`; the rest of `init.lua` is skipped (no `:H`, no clipboard setting, no `autowriteall`) |
| `-m` (no writing) | `write` off | `write` on |

**Problem** `init.lua` runs after Neovim has applied the command-line flags. The option files then set these options back to their defaults, for the file that is being opened.

**Impact** A file opened only to look at it can be changed by quitting, and a binary file is altered by saving it. It needs one of these flags, and the content before the save is still in the backup folder (unless the file is excluded or saved again five times).

**Recommendation**
1. Delete the lines `o.binary`, `o.modifiable`, `o.modified`, `o.readonly` and `o.fileencoding` from `local_to_buffer.lua`, and `o.write` from `global.lua`: they only repeat the defaults. Tested on a copy of the configuration: all four flags were honoured, startup had no error, and `-R` followed by `:q` left the file unchanged.
2. Add a test that starts with `-R`, edits, quits and reads the file.

<a id="core-17"></a>
### 🟡 CORE-17 — A file with a name of 229 bytes or more cannot be saved with `:w`
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 4 Transactions & data, 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:136-142` |

**Evidence** Sandbox: names of 200 and 228 bytes saved. Names of 229 and 240 bytes, and 80 CJK characters (244 bytes), failed with `E510: Can't make backup file (add ! to override)` and the file stayed unchanged. `:w!` saved it.

**Problem** For long paths the backup goes to a folder of its own and is called `<file name>.<timestamp>.bak`. The extension is 27 bytes, so the name exceeds the 255-byte limit of the file system. The longer extension introduced for CORE-12 moved the limit down.

**Impact** Such a file needs `:w!`, which saves without a backup; `autowriteall` on quit or buffer switch fails for it. Names this long are rare, more likely with CJK or other multi-byte text (3 bytes per character).

**Recommendation**
1. Shorten the backup name when it does not fit: since Neovim always appends the extension to the whole file name, set `backup` and `writebackup` off for that write and copy the old content yourself (`vim.uv.fs_copyfile`) under a truncated or hashed name.
2. Add the 240-byte case next to `test_a_path_too_long_for_one_file_name_still_saves_and_is_pruned`.

<a id="core-18"></a>
### 🟡 CORE-18 — Saving an unchanged file pushes the pre-edit backup out
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 4 Transactions & data, 5 Idempotency |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:177-206` |

**Evidence** Sandbox: a file holding `ORIGINAL` was changed to `EDITED` and saved, then `:w` was pressed five more times with no change. All five backups held `EDITED`; `ORIGINAL` was in none.

**Problem** Every write creates a backup and counts toward the limit of five, also when nothing changed.

**Impact** A habit of pressing `:w` removes the version you had before editing, the one the backups exist for. Only that file is affected, and only if there is no other copy (git).

**Recommendation**
1. In `prune_backups`, drop a backup whose content equals the next newer one before counting, so five slots hold five different versions.
2. Add a test that saves six times with one change and looks for the original.

<a id="core-19"></a>
### 🟡 CORE-19 — A missing colorscheme stops the whole core configuration
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/utils/PluginManager.lua:86`; `init.lua:18-19` |

**Evidence** Sandbox, a copy of the configuration naming a colorscheme that is not installed: `E185` at startup, after which `autowriteall` was off, `backupdir` was the default, `:H` did not exist, the clipboard setting was empty and `<leader>qq` was not mapped. The control had all of them.

**Problem** `vicmd("colorscheme ...")` raises, and it runs inside `require("utils.PluginManager")`, before `require("core")`.

**Impact** A failed or half-finished install of the theme plugin (first start without network, a renamed scheme) leaves an editor without its options, keymaps, secret exclusions and backup rotation, although only the colours are missing.

**Recommendation**
1. `pcall(vicmd, "colorscheme dracula_pro_van_helsing_custom")` and notify on failure.
2. Or require `core` before the plugin manager's colour setup.

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info (was Low) |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | DOWNGRADED: the listed common names are now excluded |
| **Location** | `lua/core/options/global.lua:121-126` |

**Evidence** Sandbox: `.env` and `x.key` were not copied. `.git-credentials`, `.pgpass`, `id_ecdsa` and `store.jks` were.

**Problem** `backupskip` is a list of names; a list cannot cover every secret. Backups of deleted files are never removed.

**Impact** A copy of such a file can outlive the original, in the user's own data folder.

**Recommendation**
1. Add `*/.git-credentials`, `*/.pgpass`, `*/id_ecdsa*`, `*.jks`, `*.keystore` if you edit such files.

<a id="core-20"></a>
### 🔵 CORE-20 — Backup age is ordered by local time
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:182`, `:167` |

**Evidence** Code reading only; not run.

**Problem** The timestamp comes from `os.date` in local time and pruning sorts it as text. When the clock is set back (end of daylight saving time, a change of time zone), newer backups sort as older.

**Impact** In that window the newest copies can be removed first. No effect in zones without clock changes.

**Recommendation**
1. Use UTC: `os.date("!.%Y%m%d-%H%M%S", seconds)`.

<a id="core-21"></a>
### 🔵 CORE-21 — The `term://` override depends on the name of a Neovim-internal group
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:71-93` |

**Evidence** Code reading. `test_terminal_in_folder` and `test_session_with_a_terminal` pass on the installed Neovim.

**Problem** The handler replaces the autocommand of the group `nvim.terminal` and copies Neovim's parsing of the name. If Neovim renames the group or changes the handler, both handlers run or the copy goes stale.

**Impact** After an upgrade the protection against backticks in folder names could silently stop working; the two tests above are what would show it.

**Recommendation**
1. Keep, and run the suite after every Neovim upgrade.

<a id="core-15"></a>
### 🔵 CORE-15 — `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:181`; `lua/plugins/luasnip/keymap.lua:22` |

**Evidence** Code unchanged since review-v2, which measured it: byte `0x7f` deleted a character, byte `0x08` opened the command-line window.

**Problem** Intentional mappings, but `^H` is Backspace in some terminals.

**Impact** On such a terminal, Backspace does not delete in command-line mode.

**Recommendation**
1. Keep if you only use terminals that send DEL.

<a id="core-11"></a>
### 🔵 CORE-11 — Silent auto-save, shared clipboard, no undo file, no key to clear search highlight
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:133`, `:305`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua:17` |

**Evidence** Code reading; unchanged since review-v2.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; `undofile = false`, so `undodir` is not used; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved that you may have meant to discard (`:q!` still discards); undo history is lost when the buffer is closed.

**Recommendation**
1. Keep as is, or add a key for `:nohlsearch`.

---

## Checked, no issue found
- `:checkhealth vim.deprecated`: nothing from this repository.
- `vim.ui.input` override (`core/ui_input.lua`): a default containing a backtick gets no completion. `getcompletion()` and `expand()` with other shell-like text (`$()`, `{}`, quotes, `;`, `|`, `&`, newline) ran nothing, so the backtick test is enough.
- A file name with control characters reaches the terminal title as visible `^G`, `^[`; no escape sequence is injected.
- Backups through a symlinked file and symlinked folders are named and pruned correctly.
- Cost of pruning, which scans the backup folder on each save: 0.3 ms with no other backups, 0.9 ms with 1,000, 6.7 ms with 10,000, 50.6 ms with 100,000 files.
- `term://` handler: a hostile folder name in a restored terminal session ran nothing (suite and own run).
- The `:h` command-line hook leaves searches and aborted command lines alone (suite).
- `gitsigns` highlights that link to themselves in `PluginManager.lua:116-120` render with colour.
