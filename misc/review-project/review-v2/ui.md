# Feature: Interface (dashboard, status line, git signs, popups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/dashboard/**`, `git_dashboard.lua`, `gitsigns.lua`, `lualine/**`, `hl_chunk.lua`, `autopairs.lua`, `devicons.lua`, `mini_icons.lua` |
| **Assumptions** | Repository data (branch, user name, remote URL, folder name) and names shown in the status line are untrusted (comments in `git_dashboard.lua` and `lualine/utils/utils.lua`). |

### End-to-end flow
```text
nvim (no file) ─► dashboard opts ─► LogoManager ─► git-dashboard (patched) ─► git ─► header
buffer ─► gitsigns ─► signs + b:gitsigns_status_dict ─► lualine diff counter
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [UI-3](#ui-3) | 🟡 | 8 | The dashboard builds the git heatmap twice | CONFIRMED |
| [UI-8](#ui-8) | 🟡 | 9 | A status line function that lualine never calls | NEW |
| [UI-6](#ui-6) | 🔵 | 8 | Status line redraws random icons and colors | CONFIRMED |
| [UI-7](#ui-7) | 🔵 | 7, 9 | The security fix depends on private functions of git-dashboard | NEW |

---

## Findings

<a id="ui-3"></a>
### 🟡 UI-3 — The dashboard builds the git heatmap twice
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED, with a narrower scope: no git runs any more when a file is opened |
| **Location** | `lua/plugins/git_dashboard.lua:73`; `lua/plugins/dashboard/collected_logos.lua:688`; upstream `git-dashboard-nvim/init.lua` (`setup` returns `M.heatmap()`) |

**Evidence** Counting wrappers around `io.popen` and `vim.system`, then `:Dashboard` on branch `main`: 8 `popen` and 2 `system` calls, twice the 4 and 1 that one build needs. On another branch, 8 and 6. The time of one git log pass was not measured again (v1 measured about 1 s of startup at 200,000 commits).

**Problem** `setup()` builds a heatmap whose result is discarded, then `heatmap()` builds it again, both blocking.

**Impact** The dashboard opens more slowly than needed in large repositories.

**Recommendation**
1. Keep the header from one call only, for example by replacing `require("git-dashboard-nvim.heatmap").generate_heatmap` with a cached version before `setup`.

<a id="ui-8"></a>
### 🟡 UI-8 — A status line function that lualine never calls
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/lualine/cosmic.lua:175-194` |

**Evidence** The component is `{ "filename", function() … end, … }`. The evaluated status line showed the file name and no `(Linux)` text that the function would return.

**Problem** lualine takes only the first positional entry. The function, its OS table and the `get_icon` call are dead.

**Impact** Reads as live behavior.

**Recommendation**
1. Delete the function, or make it its own component.

<a id="ui-6"></a>
### 🔵 UI-6 — Status line redraws random icons and colors
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/lualine/cosmic.lua:93-128`; `lualine/utils/StatusBar.lua:65-70` |

**Evidence** Code reading; CPU use not measured.

**Problem** Intentional animation, refreshed every 500 ms.

**Impact** Constant redraws, noticeable on battery or over SSH.

**Recommendation**
1. None needed.

<a id="ui-7"></a>
### 🔵 UI-7 — The security fix depends on private functions of git-dashboard
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/git_dashboard.lua:1-62` |

**Evidence** Code reading of the pinned plugin: its remaining shell calls are fixed strings. The hostile branch, user name and folder tests pass, and disabling `harden()` in a copy made the branch test fail.

**Problem** Intentional: `_revision_exists_origin`, `get_commit_dates` and `add_highlights` are replaced at run time.

**Impact** Moving the pin can silently bring the injection back.

**Recommendation**
1. Keep the pin; when moving it, run `tests/test_ui.py` and re-read the plugin's `git.lua`.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| UI-1 branch name runs code | 🔴 | **Fixed** | Own run with a hostile branch, `user.name`, remote URL and folder name: no marker, names shown literally |
| UI-2 gitsigns never attaches | 🟠 | **Fixed** | `test_git_signs_attach` passes |
| UI-3 git at every start | 🟡 | Reduced, see above | |
| UI-4 IDE keys run from `$HOME` | 🟡 | **Fixed** | `cd "${PYCHARM:?not set}"`; tests pass |
| UI-5 small defects | 🟡 | **Fixed** | `test_small_settings` passes; code reading |
| UI-6 animation | 🔵 | Open, see above | |

## Checked, no issue found
- Status line: hostile folder, branch, server name and file encoding are shown literally (tests; removing the escaping in a copy made the branch test fail).
- Tab line escapes `%`.
- The dashboard is not built when a file argument is given.
