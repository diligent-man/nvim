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

:w ─► BufWritePre ─► name the backup, UTC (long name: copy it here) ─► write ─► BufWritePost ─► drop repeats, keep 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-20](#core-20) | 🟡 | 4 | Backups named ahead of the clock push out all newer ones but the last | CONFIRMED (narrower) |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | CONFIRMED |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | CONFIRMED |
| [CORE-24](#core-24) | 🔵 | 1, 9 | The option files restate defaults, so `--cmd` settings of those are undone | CONFIRMED |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | CONFIRMED |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| CORE-20 backups after the clock goes back | 🟡 Low | CONFIRMED, narrower | `autocmd.lua:302` names backups in UTC: a change of time zone or summer time no longer matters (own run: `TZ=UTC-9` then `UTC0` kept `a4`..`a8`). See [CORE-20](#core-20). |
| CORE-22 `:help!` | 🟡 Low | **Fixed** | `autocmd.lua:360-363`; `test_help_with_a_bang_is_left_alone` passes. |
| CORE-23 first start without network | 🟡 Low | **Fixed** | `PluginManager.lua:56-59` raises an error; `test_failing_git_to_get_the_plugin_manager` passes. |
| CORE-13 | 🔵 Info | CONFIRMED | See below. |
| CORE-21 | 🔵 Info | CONFIRMED | `autocmd.lua:65-93`. |
| CORE-24 | 🔵 Info | CONFIRMED | See below. |
| CORE-15 | 🔵 Info | CONFIRMED | `global.lua:183`, `luasnip/keymap.lua` unchanged. |
| CORE-11 | 🔵 Info | CONFIRMED | `global.lua:135`, `:306`; `local_to_buffer.lua:95`; `keymap/common.lua`. |

---

## Findings

<a id="core-20"></a>
### 🟡 CORE-20 — Backups named ahead of the clock push out all newer ones but the last
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 4 Transactions & data |
| **Status** | CONFIRMED (narrower than in v4) |
| **Location** | `lua/core/autocmd.lua:219` (sorted by the name's time), `:232-243` (oldest removed, only the current one spared) |

**Evidence** Sandbox: five backups named with the local time of UTC+7, as an earlier version of this configuration wrote them, then three saves (`new1`..`new3`) with the current code. Left: the backup holding `new2`, and `old2`..`old5`. The one holding `new1` was removed by the next save. `test_the_backup_just_made_is_never_pruned` makes one save only.

**Problem** Only the backup of this very save is spared. Any backup with a later name counts as newer, so each save removes the one made by the save before.

**Impact** Once, after switching to the UTC names, for as many hours as the zone is ahead of UTC (seven here): a file which already has five backups keeps only the latest of the new versions. The same whenever the system clock itself is set back. The saved file is not affected.

**Recommendation**
1. In `prune_backups`, treat a backup whose stamp is later than the current one as made before all others, so that those are removed first.
2. Extend `test_the_backup_just_made_is_never_pruned` to two or three saves.
3. Or accept it: after the switch the window ends by itself.

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:125-128` |

**Evidence** Sandbox, one save each: `.env`, `x.key`, `id_rsa`, `a.pem`, `.npmrc`, `credentials` were not copied. `.git-credentials`, `.pgpass`, `id_ecdsa`, `id_dsa`, `store.jks`, `secrets.yaml`, `.htpasswd` and `kubeconfig` were.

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
| **Location** | `lua/core/autocmd.lua:65-93` |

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
| **Location** | `lua/core/options/global.lua:22-23` (note 4), e.g. `local_to_buffer.lua:65` |

**Evidence** Sandbox: `--cmd "set nofixeol ignorecase nohlsearch list mouse="` had no effect for any of the five.

**Problem** Note 4 says an option set to its default would undo a flag or `--cmd`; this was applied to the options which have a flag. Many other lines still set a default.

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
| **Location** | `lua/core/options/global.lua:183`; `lua/plugins/luasnip/keymap.lua` |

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
| **Location** | `lua/core/options/global.lua:135`, `:306`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua` |

**Evidence** Code reading; unchanged.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; no undo file; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved which you may have meant to discard (`:q!` still discards); undo history ends with the buffer.

**Recommendation**
1. Keep, or add a key for `:nohlsearch`.

---

## Checked, no issue found
- A first start with a failing, missing or interrupted plugin manager loads the core settings (`test_broken_plugins.py`, 4 tests).
- Backups of symlinked files, long names (up to the file-system limit), unchanged saves, large files and failed writes pass their tests.
- The `:h` hook leaves searches, aborted lines and `:help!` alone.
- The custom tabline doubles `%` in names; the title uses `%F`, so a path is not evaluated.
- The `term://` handler takes the folder literally; the command of the name is run as stock Neovim does.
- Modelines: `modelineexpr` is off; odd `ft=` values ran nothing (suite).
