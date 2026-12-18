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
| [TREE-6](#tree-6) | 🔴 | 3 | `<leader>et` and `i` run part of a name which holds a line break | NEW |
| [TREE-2](#tree-2) | 🔵 | 1 | `n` creates a file, so search-next is not available in the tree | CONFIRMED |
| [TREE-4](#tree-4) | 🔵 | 1, 3 | Hidden files are filtered; `.` opens with the system handler | CONFIRMED |
| [TREE-5](#tree-5) | 🔵 | 1, 4 | Closing the last file window quits Neovim, and `autowriteall` saves what is open | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| TREE-2 `n` creates | 🔵 Info | CONFIRMED | `keymap.lua:89`; the guide at `:19` states the trade-off. |
| TREE-4 hidden files | 🔵 Info | CONFIRMED | `tree.lua:45`, `keymap.lua:131`. |
| TREE-5 auto-close quits | 🔵 Info | CONFIRMED | Run again, see below. |

v4 pointed at [CMP-7](completion.md) for the create and rename prompts: that route is fixed (`tests/test_hostile_prompts.py`); what is left of it is [CMP-9](completion.md#cmp-9).

---

## Findings

<a id="tree-6"></a>
### 🔴 TREE-6 — `<leader>et` and `i` run part of a name which holds a line break
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/tree/keymap.lua:58,80`; `nvim-tree.lua` `actions/node/open-file.lua:195` (`tabe`), `actions/root/change-dir.lua:64` (`cd` / `lcd`) |

**Evidence** Sandbox, real keys. A name `x<line break>lua(io.open)(string.char(...))--`; the payload writes a marker. The tree shows it as `x\nlua(...)`.

| Key on the entry | Result |
|---|---|
| `<leader>et` on such a file | **command ran** |
| `i` on such a folder, with a second folder named like its first line (`x\`) beside it | **command ran** |
| `i` without that second folder | nothing (the first command fails) |
| `<CR>`, `<Tab>`, `<leader>esp`, `<leader>evs`, `<M-Enter>`, `d` | nothing |

**Problem** These two actions build an Ex command as text. `fnameescape` puts a backslash before the line break, but `vim.cmd` still ends the command there. `parent_dir.lua` protects the parent route against backticks only; this is the same class.

**Impact** One key on an entry of a cloned or unpacked project runs code as the user. Git stores both names.

**Recommendation**
1. Add the `fnameescape` override of [SES-8](sessions-and-chat.md#ses-8), step 1: it covers both actions. Tried on a copy of the configuration: nothing ran, and an error names the file.
2. Add a line-break shape without a backtick to `tests/test_hostile_tree.py`, for `<leader>et` and for `i` (with the second folder).

<a id="tree-2"></a>
### 🔵 TREE-2 — `n` creates a file, so search-next is not available in the tree
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/tree/keymap.lua:19`, `:89` |

**Evidence** Code reading: `d` is trash and `D` is delete, as the guide at the top of the file says.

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

**Evidence** Sandbox, tree open beside `a.txt`, `b.txt` also loaded:
- `:bd` on the unmodified file window: Neovim exited with status 0, although `b.txt` was still loaded.
- A line typed into `a.txt`, then `:close` or `:q`: Neovim exited with status 0 and `a.txt` on disk held the line.
- `:bd` on a modified buffer asks "Save changes?" first.

**Problem** Intentional and covered by tests (`tests/test_tree.py`): when only the tree is left, `autoclose_tab_buffer` runs `quit`. With `autowriteall` on, that quit saves without asking.

**Impact** A `:close` meant to hide one file ends the session and writes the modified buffers. Nothing is lost, but nothing is asked either.

**Recommendation**
1. None needed if this is the intended workflow. Else count the other listed buffers before `quit` in `utils.lua`.

---

## Checked, no issue found
- Closing a floating window keeps Neovim open; closing the last file window quits or closes the tab (4 tests pass).
- Hostile folder and file names of the suite's shapes (backticks, `|`, `$`, expressions, modifiers, glob): changing into a folder, going to the parent, opening, splits, the info popup, trash and the create, rename, move and paste prompts ran nothing (`tests/test_hostile_tree.py`, `tests/test_hostile_prompts.py`).
- Trash builds its shell command with `shellescape` (`actions/fs/trash.lua:48`).
- `parent_dir.lua:11-17` covers the path which nvim-tree passes to `expand()` unescaped.
- Preview toggle (`preview.lua`): pressing `<Tab>` again restores the previous buffer, and the window stays open.

## Not tested
Copy and move of real content, permanent delete and the bulk operations; whether trash succeeds depends on the system's trash command.
