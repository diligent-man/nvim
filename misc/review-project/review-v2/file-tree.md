# Feature: File tree (nvim-tree)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/tree/**` |
| **Assumptions** | Auto-close applies when the last real file window closes, not when a popup closes. |

### End-to-end flow
```text
<C-b> ─► tree ─► <CR> open | <Tab> preview toggle | file operations
WinClosed (non-floating) ─► autoclose_tab_buffer ─► close tree / tab / quit
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TREE-2](#tree-2) | 🔵 | 1 | `n` creates a file, so search-next is not available in the tree | DOWNGRADED |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | CONFIRMED |

---

## Findings

<a id="tree-2"></a>
### 🔵 TREE-2 — `n` creates a file, so search-next is not available in the tree
| | |
|---|---|
| **Severity** | Info (was Low) |
| **Categories** | 1 Business logic |
| **Status** | DOWNGRADED: the guide that swapped trash and delete is correct now and states the trade-off |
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
1. None needed. Trash (`d`) relies on the system's trash command; it was not exercised.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| TREE-1 closing a popup quits Neovim | 🟠 | **Fixed** | `is_floating` check; 4 tree tests pass, and removing the check in a copy made the float test fail |
| TREE-2 key guide | 🟡 | Guide fixed, see above | |
| TREE-3 duplicate `actions`, defer | 🟡 | **Fixed** | One `actions` table; the handler is called directly and schedules inside |
| TREE-4 filters, system open | 🔵 | Open, see above | |

## Checked, no issue found
- Preview toggle (`preview.lua`, sandbox run): preview, close, preview another, close returned to the original buffer. The suite has no test for it.
- `:q!` on a modified file beside the tree discards the change.
- Opening a file whose name contains backticks from the tree runs nothing.

## Not tested
Copy, move, trash, delete and bulk operations.
