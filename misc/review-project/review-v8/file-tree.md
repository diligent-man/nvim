# Feature: File tree (nvim-tree)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/tree/**`, and the nvim-tree actions its keys reach with file and folder names |
| **Assumptions** | Auto-close applies when the last real file window closes, not when a popup closes. File and folder names are untrusted data and must never run. |

### End-to-end flow
```text
<C-b> ─► tree ─► <CR> / <Tab> / splits / <leader>et open | n, <F2> prompts | d, D, p, c, x file operations
root change (i, o) ─► parent_dir.lua (".." given as a path) ─► nvim-tree change_dir
WinClosed (non-floating) ─► autoclose_tab_buffer ─► close tree / tab / quit
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TREE-2](#tree-2) | 🔵 | 1 | `n` creates a file, so search-next is not available in the tree | CONFIRMED |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | CONFIRMED |
| [TREE-5](#tree-5) | 🔵 | 1, 4 | Closing the last file window quits Neovim, and `autowriteall` saves what is open | CONFIRMED (`:bd` does not quit) |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| TREE-2 `n` creates | 🔵 Info | CONFIRMED | `keymap.lua:89`; the guide at `:19` states the trade-off. |
| TREE-4 hidden files | 🔵 Info | CONFIRMED | `tree.lua:43-54`, `keymap.lua:131`. |
| TREE-5 auto-close quits | 🔵 Info | CONFIRMED | Run again, see below: `:close` and `:q` quit, `:bd` does not. |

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

**Evidence** Code reading.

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

**Problem** Intentional: dotfiles and git-ignored files are hidden (`H` / `I` toggle them); `.` hands the file to the system opener.

**Impact** `.env` or `.github` can seem missing; take care with `.` on untrusted files.

**Recommendation**
1. None needed.

<a id="tree-5"></a>
### 🔵 TREE-5 — Closing the last file window quits Neovim, and `autowriteall` saves what is open
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/tree/utils.lua:22-70`, `lua/core/options/global.lua:135` |

**Evidence** Sandbox, tree open beside one file, a fresh Neovim for each: `:close` exited; `:q` exited; `:bd` left Neovim running with two windows (the tree and an empty buffer).

**Problem** Intentional and covered by tests (`tests/test_tree.py`): when only the tree is left, `autoclose_tab_buffer` runs `quit`. With `autowriteall` on, that quit saves without asking.

**Impact** A `:close` meant to hide one file ends the session and writes the modified buffers. Nothing is lost, but nothing is asked either.

**Recommendation**
1. None needed if this is the intended workflow.

---

## Checked, no issue found
- Closing a floating window keeps Neovim open (tests).
- Hostile folder and file names of the suite's shapes: changing folder, going to the parent, opening, splits, the info popup, trash and the create, rename, move and paste prompts ran nothing (`test_hostile_tree.py`, `test_hostile_prompts.py`). With a folder named with backticks and files named `` `touch M3`.txt `` and `a;touch M2.txt`, opening the tree and `<leader>fff` created no marker.
- `parent_dir.lua` covers the path which nvim-tree would pass to `expand()` unescaped.
- `preview.lua`: a modified or really opened preview is not closed again (tests).
- The default nvim-tree mappings are not loaded (`keymap.lua`, "Not load default"), so keys such as `q` and `g?` do nothing there; the tree's own guide in `keymap.lua` lists the ones in use.

## Not tested
Copy and move of real content, permanent delete and the bulk operations.
