# Feature: File tree (nvim-tree)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/tree/**` |
| **Assumptions** | Auto-close applies when the last real file window closes, not when a popup closes. File and folder names are untrusted data. |

### End-to-end flow
```text
<C-b> ─► tree ─► <CR> open | <Tab> preview toggle | file operations
root change ─► parent_dir.lua (".." given as a path) ─► nvim-tree change_dir (escaped)
WinClosed (non-floating) ─► autoclose_tab_buffer ─► close tree / tab / quit
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TREE-2](#tree-2) | 🔵 | 1 | `n` creates a file, so search-next is not available in the tree | CONFIRMED |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| TREE-2 | 🔵 Info | CONFIRMED | `keymap.lua:89`; the guide at `:19` states the trade-off. |
| TREE-4 | 🔵 Info | CONFIRMED | `tree.lua:45`, `keymap.lua:131`. |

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
| **Location** | `lua/plugins/tree/tree.lua:45`, `lua/plugins/tree/keymap.lua:131` |

**Evidence** Code reading.

**Problem** Intentional: dotfiles and git-ignored files are hidden (`H` / `I` toggle them); `.` hands the file to the OS opener.

**Impact** `.env` or `.github` can seem missing; take care with `.` on untrusted files.

**Recommendation**
1. None needed.

---

## Checked, no issue found
- Closing a floating window keeps Neovim open; closing the last file window quits or closes the tab (4 tests pass).
- Hostile folder and file names: changing into a folder, going to the parent, opening, splits, the info popup, trash and the create, rename, move and paste prompts ran nothing (`tests/test_hostile_names.py`).
- Trash builds its shell command with `shellescape` (code reading of the installed plugin).
- `parent_dir.lua` covers the one path that nvim-tree passes to `expand()` unescaped.

## Not tested
Copy and move of real content, permanent delete and the bulk operations; whether trash succeeds depends on the system's trash command.
