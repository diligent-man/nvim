# Feature: File tree (nvim-tree)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/tree/**` |
| **Assumptions** | Auto-close applies when the last real file window closes, not when a popup closes. File and folder names are untrusted data. |

### End-to-end flow
```text
<C-b> ─► tree ─► <CR> open | <Tab> preview toggle | file operations (n, <F2>: vim.ui.input prompt, see CMP-7)
root change ─► parent_dir.lua (".." given as a path) ─► nvim-tree change_dir (escaped)
WinClosed (non-floating) ─► autoclose_tab_buffer ─► close tree / tab / quit
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TREE-2](#tree-2) | 🔵 | 1 | `n` creates a file, so search-next is not available in the tree | CONFIRMED |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | CONFIRMED |
| [TREE-5](#tree-5) | 🔵 | 1, 4 | Closing the last file window quits Neovim, and `autowriteall` saves what is open | NEW |

The rename (`<F2>`) and create (`n`) prompts of the tree are two of the routes of [CMP-7](completion.md#cmp-7) (High); the fix belongs in `lua/core/ui_input.lua`, not here.

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| TREE-2 | 🔵 Info | CONFIRMED | `keymap.lua:89` maps `n` to `api.fs.create`; the guide at `:19` states the trade-off. |
| TREE-4 | 🔵 Info | CONFIRMED | `tree.lua:45` (`dotfiles = true`), `keymap.lua:131` (`.` runs the system opener). |

---

## Findings

<a id="tree-2"></a>
### 🔵 TREE-2 — `n` creates a file, so search-next is not available in the tree
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/tree/keymap.lua:19`, `:89` |

**Evidence** Code reading: `d` is trash, `D` is delete, matching the guide at the top of the file.

**Problem** Intentional.

**Impact** `/pattern<CR>` has to be typed again for the next match.

**Recommendation**
1. None needed.

<a id="tree-4"></a>
### 🔵 TREE-4 — Hidden files are filtered; `.` opens with the system handler
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 3 Security |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/tree/tree.lua:43-54`, `lua/plugins/tree/keymap.lua:131` |

**Evidence** Code reading.

**Problem** Intentional: dotfiles and git-ignored files are hidden (`H` / `I` toggle them); `.` hands the file to the OS opener.

**Impact** `.env` or `.github` can seem missing; take care with `.` on untrusted files.

**Recommendation**
1. None needed.

<a id="tree-5"></a>
### 🔵 TREE-5 — Closing the last file window quits Neovim, and `autowriteall` saves what is open
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/plugins/tree/utils.lua:22-70`, `lua/core/options/global.lua:135` |

**Evidence** Sandbox, tree open beside one file, a second file loaded in a hidden buffer:
- `:bd` in the file window: Neovim exited with status 0, although `b.txt` was still loaded.
- Typed a character into `a.txt`, then `:close`: Neovim exited with status 0 and `a.txt` on disk held the change.

**Problem** Intentional and covered by tests (`tests/test_tree.py`): when only the tree is left, `autoclose_tab_buffer` runs `quit`. Because `autowriteall` is on, the quit saves modified buffers without asking.

**Impact** A `:close` or `:bd` meant to hide one buffer ends the session and writes every modified buffer. Nothing is lost, but nothing is asked either.

**Recommendation**
1. None needed if this is the intended workflow. To keep the session alive while other listed buffers exist, count them before `quit` in `utils.lua`.

---

## Checked, no issue found
- Closing a floating window keeps Neovim open; closing the last file window quits or closes the tab (4 tests pass).
- Hostile folder and file names: changing into a folder, going to the parent, opening, splits, the info popup, trash and the create, rename, move and paste prompts ran nothing in the suite (`tests/test_hostile_tree.py`, 7 tests). The `expand()`-expression name shape behind CMP-7 is not among the suite's shapes; see [CMP-7](completion.md#cmp-7).
- Opening a file whose name is an `expand()` expression from the tree and saving it ran nothing (sandbox).
- `parent_dir.lua:11-17` still covers the one path that nvim-tree passes to `expand()` unescaped.
- Preview toggle (`preview.lua`): pressing `<Tab>` again restores the previous buffer, and the window stays open.

## Not tested
Copy and move of real content, permanent delete and the bulk operations; whether trash succeeds depends on the system's trash command.
