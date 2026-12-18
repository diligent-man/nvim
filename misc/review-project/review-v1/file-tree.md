# Feature: File tree (nvim-tree)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/tree/**` |
| **Assumptions** | Auto-close is meant to apply when the last real file window closes, not when a popup closes. |

### End-to-end flow
```text
<C-b> ─► tree ─► <CR> open | <Tab> preview toggle | file operations
WinClosed (any window) ─► autoclose_tab_buffer ─► close tree / tab / quit
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TREE-1](#tree-1) | 🟠 | 1, 6 | Closing a popup over a tree-only layout quits Neovim | NEW |
| [TREE-2](#tree-2) | 🟡 | 1, 9 | Key guide swaps trash and delete; `n` hides search-next | NEW |
| [TREE-3](#tree-3) | 🟡 | 10 | Duplicate `actions` key and a defer that does not defer | NEW |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | NEW |

---

## Findings

<a id="tree-1"></a>
### 🟠 TREE-1 — Closing a popup over a tree-only layout quits Neovim
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/tree/autocmd.lua:12-21`, `lua/plugins/tree/utils.lua:29-40` |

**Evidence** (TUI tests). Start with `nvim .` (only the tree). Each of these exited Neovim: `<Space>` then `<Esc>` (which-key popup); `<Space>fff` then `<Esc>`; `:Mason` then `q`. An unrelated floating window opened and closed by script did the same. Control: with the `WinClosed` autocmds removed, `<Space><Esc>` left Neovim running.

**Problem** The handler does not check whether the closed window was floating. With a float closing, the only remaining window is the tree, so it runs `:quit`.

**Impact** The editor exits on an ordinary keypress. Running terminals or jobs in that session are lost.

**Recommendation**
1. At the top of the callback, return when `vim.api.nvim_win_get_config(winnr).relative ~= ""`.
2. Count only non-floating windows in `tab_wins` and `list_wins()`.

<a id="tree-2"></a>
### 🟡 TREE-2 — Key guide swaps trash and delete; `n` hides search-next
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/tree/keymap.lua:19-41` vs `:93`, `:109-110` |

**Evidence** Code reading. The guide says trash is `<S-d>` and permanent delete is `d`; the mappings do the opposite. `misc/cheat_sheet/generate.py:264-265` is correct.

**Problem** The guide is stale (also for create: `a` vs `n`), and it promises normal search while `n` is mapped to create.

**Impact** Following the in-file guide, `<S-d>` permanently deletes.

**Recommendation**
1. Delete the comment block (the cheat sheet covers it) or correct it.
2. Map create to `a` and leave `n` for search.

<a id="tree-3"></a>
### 🟡 TREE-3 — Duplicate `actions` key and a defer that does not defer
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/plugins/tree/tree.lua:62-78`, `lua/plugins/tree/autocmd.lua:18` |

**Evidence** Code reading.

**Problem** The second `actions = {}` replaces the first. `schedule_wrap(autoclose_tab_buffer(winnr))` calls the function immediately and wraps its `nil` result.

**Impact** `window_picker.enable = true` is dropped (it is the default); the handler runs during `WinClosed`.

**Recommendation**
1. Merge the two tables; use `vim.schedule(function() autoclose_tab_buffer(winnr) end)` and re-check window validity inside.

<a id="tree-4"></a>
### 🔵 TREE-4 — Hidden files are filtered; `.` opens with the system handler
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 3 Security |
| **Status** | NEW |
| **Location** | `lua/plugins/tree/tree.lua:46-57`, `keymap.lua:135` |

**Evidence** Code reading.

**Problem** Intentional: dotfiles and git-ignored files are hidden (`H` / `I` toggle them); `.` hands the file to the OS opener.

**Impact** `.env` or `.github` can seem missing; take care with `.` on untrusted files.

**Recommendation**
1. No change needed.

---

## Not tested
The preview toggle (`preview.lua`) and the file operations (copy, move, trash, delete) were reviewed by reading only.
