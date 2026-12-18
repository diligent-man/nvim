# Feature: Core editor (startup, options, keymaps, autocmds)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `lua/core/**`, `lua/plugins/which_key.lua`, `lua/plugins/colorscheme.lua`, `lua/utils/{PluginManager,keymap,utils,tabline,scrolling,constant}.lua` |
| **Assumptions** | A backup is meant to keep the content a file had before a save, at most 5 per file (comment in `autocmd.lua`, `MAX_NUM_BAK_FILES`). Secrets are not meant to be copied (comment at `global.lua:121`). |

### End-to-end flow
```text
init.lua ─► utils.PluginManager ─► lazy ─► plugins ─► colorscheme + highlights
        └─► core ─► options ─► autocmds ─► :H ─► keymaps ─► Java highlight

:w ─► BufWritePre ─► mkdir, set 'backupdir' + 'backupext' ─► Neovim writes backup ─► BufWritePost ─► prune to 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-12](#core-12) | 🟠 | 1, 4, 11 | Two saves within one second lose the pre-edit backup | NEW |
| [CORE-13](#core-13) | 🟡 | 3, 4 | Only three secret patterns are kept out of the backups | NEW |
| [CORE-14](#core-14) | 🟡 | 10 | Yank highlight uses an API that Neovim 0.14 removes | NEW |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace | NEW |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |

---

## Findings

<a id="core-12"></a>
### 🟠 CORE-12 — Two saves within one second lose the pre-edit backup
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 4 Transactions & data, 1 Business logic, 11 Testing |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:141-150` (`ext` at `:145`) |

**Evidence** (sandbox TUI test) A file holding `alpha` / `beta` was written three times in one second as `v1`, `v2`, `v3`. One backup existed afterwards, holding `v2`. The original content was in no backup. The control (8 saves 1.1 s apart) kept the newest 5.

**Problem** The backup name has a one-second resolution, so a second save in the same second overwrites the first backup with the content just written. The suite cannot see this: `save_versions` in `tests/test_core.py` sleeps 1.1 s between writes.

**Impact** A repeated `:w`, or `:w` followed by `:wq`, replaces the backup of the version you had before editing with a copy of what is now on disk. That is the moment a backup is for.

**Recommendation**
1. Keep the first copy: if the target backup name already exists, add a counter or finer time (`vim.uv.gettimeofday()` microseconds) to `ext`, and widen the pattern in `prune_backups` to match.
2. Add a test that writes twice without sleeping and checks that the original is still there.

<a id="core-13"></a>
### 🟡 CORE-13 — Only three secret patterns are kept out of the backups
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:120-122` |

**Evidence** Code reading: the added patterns are `*/.env*`, `*.pem`, `*.key` (plus Neovim's default temp folders). `test_secrets_are_not_backed_up` covers these.

**Problem** Files such as `id_rsa`, `.netrc`, `.npmrc`, `credentials`, `*.p12`, `*.pfx` or `*.tfvars` are still copied to `stdpath("data")/backup`. Backups of deleted files are never removed.

**Impact** Copies of secrets outlive the originals.

**Recommendation**
1. Extend `backupskip` with the patterns above and `*/.ssh/*`.
2. Optionally delete backups older than some months.

<a id="core-14"></a>
### 🟡 CORE-14 — Yank highlight uses an API that Neovim 0.14 removes
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:55` |

**Evidence** After one yank, `:checkhealth vim.deprecated` listed, with this file and line: `vim.highlight is deprecated` and `vim.hl.on_yank is deprecated. Feature will be removed in Nvim 0.14` (advice: `vim.hl.hl_op`). The only other warning came from plenary.

**Problem** The next Neovim release is announced to drop the function.

**Impact** After an upgrade, an error on every yank.

**Recommendation**
1. Call `vim.hl.hl_op` with the same options, or guard with `(vim.hl.hl_op or vim.hl.on_yank)`.

<a id="core-15"></a>
### 🔵 CORE-15 — `<C-h>` as command-window key clashes with terminals that send `^H` for Backspace
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:177`; `lua/plugins/luasnip/keymap.lua:22` |

**Evidence** Sandbox: in the command line, byte `0x7f` deleted a character; byte `0x08` opened the command-line window. The reviewed terminal type sends `0x7f`, so this was not seen in normal use.

**Problem** Intentional mappings, but `^H` is Backspace in some terminals. The LuaSnip insert/select mapping on `<C-h>` also does nothing without an active choice.

**Impact** On such a terminal, Backspace does not delete in insert or command-line mode.

**Recommendation**
1. Keep if you only use terminals that send DEL.

<a id="core-11"></a>
### 🔵 CORE-11 — Silent auto-save, shared clipboard, no undo file, no key to clear search highlight
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:129`, `:300`; `lua/core/options/local_to_buffer.lua:95`; `lua/core/keymap/common.lua` |

**Evidence** Sandbox: `:q` on a modified file beside the open tree wrote it without asking; `:q!` discarded as expected. The rest is code reading.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; `undofile = false`, so the configured `undodir` is not used; `<C-l>` moves right, so clearing the search highlight needs `:noh` (the cheat sheet says so).

**Impact** Unwanted edits are persisted easily and undo history ends with the session.

**Recommendation**
1. Keep if intended.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| CORE-1 title runs a file name | 🔴 | **Fixed** | `titlestring` ends in `%F`; own run with hostile file and folder names: no marker; reintroducing the old code in a copy made the test fail |
| CORE-2 `<C-w>` inserts `P` | 🔴 | **Fixed** | Search then `<C-w>`: buffer unchanged, normal mode; the `"NOP"` mutant fails its test |
| CORE-3 backups never pruned, names collide | 🟠 | **Fixed** (new timing collision: [CORE-12](#core-12)) | 8 saves kept 5, names carry the full path; the no-pruning mutant fails its test |
| CORE-4 pruning order | 🟠 | **Fixed** | `%Y%m%d-%H%M%S`; newest kept |
| CORE-5 `h…` opens help | 🟠 | **Fixed** | `/hello`, `/hist`, `:hi`, `:history` opened no tab; `:h`, `:h motion` did |
| CORE-6 spell linking | 🟡 | **Fixed** | `core/spellcheck.lua` removed; `test_startup_creates_nothing_in_dot_vim` passes. A folder left on the real machine by the old code was not inspected |
| CORE-7 quit in visual mode | 🟡 | **Fixed** | `<Cmd>q<CR>`; tests pass |
| CORE-8 `silent` dropped | 🟡 | **Fixed** | `utils/keymap.lua` merges the defaults; `test_mappings_made_by_the_loops_are_silent` passes |
| CORE-9 stale or `nil` title | 🟡 | **Fixed** | Tests pass |
| CORE-10 `nvim/nvim` paths | 🟡 | **Fixed** | `directory` is `stdpath("state")/swap//`; old files on the real machine were not checked |
| CORE-11 trade-offs | 🔵 | Open, see above | |

## Checked, no issue found
- The tab line and the title show hostile names literally.
- `:w relative`, `:w dir/../file` and `:saveas` produce correctly named backups.
- Headless startup in the sandbox is about 0.11 to 0.12 s with and without a file argument (relative figure).
