# Feature: Core editor (startup, options, keymaps, autocmds, backups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `lua/core/**` (`ui_input.lua` is judged in [completion](completion.md), `lang_highlight` in [syntax](syntax.md)), `lua/plugins/which_key.lua`, `lua/plugins/colorscheme.lua`, `lua/utils/{PluginManager,keymap,utils,tabline,scrolling,constant}.lua` |
| **Assumptions** | A backup keeps the content a file had before a save, the newest 5 different versions per file (comment in `autocmd.lua`). Secrets are not meant to be copied (`global.lua`). Command-line flags keep their stock meaning. The core configuration loads also when the plugins cannot (`init.lua`). |

### End-to-end flow
```text
init.lua ─► pcall(utils.PluginManager ─► lazy ─► plugins ─► colorscheme + highlights)
        └─► core ─► options ─► autocmds (term://, backups, :help) ─► :H ─► vim.ui.input / getcompletion ─► keymaps

:w ─► BufWritePre ─► name the backup (long name: copy it here) ─► write ─► BufWritePost ─► drop repeats, keep 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-20](#core-20) | 🟡 | 4, 5 | After the clock goes back, new backups are removed as soon as they are made | UPGRADED |
| [CORE-22](#core-22) | 🟡 | 1 | `:help!` opens the wrong page | NEW |
| [CORE-23](#core-23) | 🟡 | 6, 12 | A first start without network ends the editor | NEW |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | CONFIRMED |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | CONFIRMED |
| [CORE-24](#core-24) | 🔵 | 1, 9 | The option files restate defaults, so `--cmd` settings of those are undone | NEW |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | CONFIRMED |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| CORE-16 flags undone | 🟠 Medium | **Fixed** | The option files no longer set `binary`, `modifiable`, `modified`, `readonly`, `fileencoding`, `write`; `expandtab` follows `binary` (`local_to_buffer.lua:21`). The 11 tests of `test_flags.py` pass (`-R`, `-b`, `-M`, `-m`, `-n`, `-i`, `-V`, `-A`, `-H`, `--noplugin`). Own runs: `-R` with two files, then `:next`, `:bn`, `:q`, `:qa`, kept the file; `-d` with two and three files matches stock. |
| CORE-17 names of 229 bytes or more | 🟡 Low | **Fixed** | `autocmd.lua:266-299` copies the old content under a shortened name. Tests with names of 228 to 255 bytes, CJK and accented names pass. Own run: a 254-byte name inside three folders of 180+ bytes each kept `v0`..`v3`, no `E510`. |
| CORE-18 unchanged saves push the old backup out | 🟡 Low | **Fixed** | `autocmd.lua:218-227` drops a backup which the next newer one repeats. The three tests pass; own run with six unchanged saves kept all four versions. |
| CORE-19 missing colorscheme | 🟡 Low | **Fixed** | `PluginManager.lua:87` and `init.lua:20` use `pcall`; `test_broken_plugins.py` passes. One case is left: [CORE-23](#core-23). |
| CORE-13 | 🔵 Info | CONFIRMED | See below. |
| CORE-20 | 🔵 Info | **UPGRADED** | Measured now; see [CORE-20](#core-20). |
| CORE-21 | 🔵 Info | CONFIRMED | `autocmd.lua:71-93`. |
| CORE-15 | 🔵 Info | CONFIRMED | `global.lua:183`, `luasnip/keymap.lua:22` unchanged. |
| CORE-11 | 🔵 Info | CONFIRMED | `global.lua:135`, `:306`; `local_to_buffer.lua:95`; `keymap/common.lua:17`. |

---

## Findings

<a id="core-20"></a>
### 🟡 CORE-20 — After the clock goes back, new backups are removed as soon as they are made
| | |
|---|---|
| **Severity** | Low (was Info) |
| **Categories** | 4 Transactions & data, 5 Idempotency |
| **Status** | UPGRADED: v3 said by reading that the newest copies "can be removed first"; measured, none of the new ones is kept |
| **Location** | `lua/core/autocmd.lua:289` (name from local time), `:216` and `:229-231` (sorted as text, oldest removed) |

**Evidence** Sandbox: five saves with `TZ=UTC-9` left the backups `v0`..`v4`. Four more saves with `TZ=UTC0` (file now `v9`) left exactly the same five. None of `v5`..`v8`, the content before each of those saves, exists.

**Problem** The timestamp in the name is local time and decides which backups are oldest. When the local clock is set back, every new backup sorts before the five existing ones and is pruned right after the write.

**Impact** A file which already has five backups gets no new one until the local time passes the newest old name: one hour after summer time ends, up to several hours after moving to a zone further west. The saved file itself is not affected.

**Recommendation**
1. Use UTC for the name: `os.date("!.%Y%m%d-%H%M%S", seconds)`. Old names stay readable by the same pattern.
2. Or never remove the backup which this write just made (pass its path to `prune_backups`).

<a id="core-22"></a>
### 🟡 CORE-22 — `:help!` opens the wrong page
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:341-352` |

**Evidence** Sandbox, cursor on `vim.api.nvim_buf_get_lines`, typed `:help!`: stock Neovim showed `api.txt` at `nvim_buf_get_lines(...)`; this configuration opened a new tab showing `change.txt` at the tag `*!*`.

**Problem** The hook takes everything behind `help` as the topic, so the `!` becomes the topic `!`. It opens that page first; the typed `:help!` (Neovim's "help for what is under the cursor") then reads the cursor in the help page instead of the file.

**Impact** `:help!` is unusable.

**Recommendation**
1. In the callback, return early when `rest` starts with `!`.

<a id="core-23"></a>
### 🟡 CORE-23 — A first start without network ends the editor
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 12 Operations |
| **Status** | NEW |
| **Location** | `lua/utils/PluginManager.lua:56-64` |

**Evidence** Sandbox (no network), a copy of the configuration pointing at a lazy.nvim folder which does not exist: `Failed to clone lazy.nvim` and `Press any key to exit`; after one key the process ended with status 1. The same copy with that block replaced by `error(...)` started, reported the failed clone, and had `autowriteall`, `:H` and `<leader>qq`.

**Problem** `os.exit(1)` cannot be caught by the `pcall` in `init.lua:20`, which was added so that the core configuration loads when the plugins cannot.

**Impact** On a new or offline machine no file can be edited with this configuration until the clone works (`nvim --clean` is the way around). A missing `git` is handled; a failing one is not.

**Recommendation**
1. Replace lines 57-64 by `error("Failed to clone lazy.nvim: " .. out, 0)`; `init.lua` already reports it (tried in the sandbox).
2. Add the case to `test_broken_plugins.py` next to `test_no_git_to_get_the_plugin_manager`.

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:125-128` |

**Evidence** Sandbox: `.env` and `x.key` were not copied. `.git-credentials`, `.pgpass`, `id_ecdsa`, `id_dsa`, `store.jks`, `secrets.yaml`, `.htpasswd` and `kubeconfig` were.

**Problem** `backupskip` is a list of names, which cannot cover every secret. Backups of deleted files are not removed.

**Impact** A copy of such a file can outlive the original, in the user's own data folder.

**Recommendation**
1. Add the names you actually edit, e.g. `*/.git-credentials`, `*/.pgpass`, `*/id_ecdsa*`, `*.jks`.

<a id="core-21"></a>
### 🔵 CORE-21 — The `term://` override depends on the name of a Neovim-internal group
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/core/autocmd.lua:71-93` |

**Evidence** Code reading; `test_terminal_in_folder` and `test_session_with_a_terminal` pass on 0.13.0.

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
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:22-23` (note 4), e.g. `local_to_buffer.lua:65` |

**Evidence** Sandbox: `--cmd "set nofixeol ignorecase nohlsearch list mouse="` had no effect for any of the five; stock Neovim kept all of them.

**Problem** Note 4 says an option set to its default would undo a flag or `--cmd`; this was applied to the options which have a flag. Many other lines still set a default.

**Impact** As a config overrides `--cmd` anyway for the values it chooses, this only surprises with lines which change nothing otherwise (`fixendofline` is one which affects file bytes).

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
| **Location** | `lua/core/options/global.lua:135`, `:306`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua:17` |

**Evidence** Code reading; unchanged.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; no undo file; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved which you may have meant to discard (`:q!` still discards); undo history ends with the buffer.

**Recommendation**
1. Keep, or add a key for `:nohlsearch`.

---

## Checked, no issue found
- Backup of a symlinked file, and of a file reached through a symlinked folder: named after the real folder and pruned (suite).
- A long secret name (`.pem`, `.env.*`, `.key`) is saved without a copy; a failed write of a long name leaves `backup` / `writebackup` on (suite).
- The `:h` hook leaves searches and aborted command lines alone (suite).
- `<C-w>` mapped to a function and the disabled window keys: code reading.
- The custom tabline doubles `%` in names; the title uses `%F`, so a path is not evaluated.
- A file name containing `%` encodes like a path separator in backup names (Neovim's own scheme for `backupdir//`); two files would have to collide exactly, not pursued.
