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
| [UI-6](#ui-6) | 🔵 | 8 | Status line redraws random icons and colors | CONFIRMED |
| [UI-7](#ui-7) | 🔵 | 7, 9 | Three security fixes depend on private parts of plugins | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| UI-3 heatmap built twice | 🟡 Low | **Fixed** | `git_dashboard.lua` stubs `heatmap` during `setup()`. Own run: one `git log` call at dashboard start. |
| UI-8 function that lualine never calls | 🟡 Low | **Fixed** | The function is gone from the `filename` component of `lualine/cosmic.lua`. |
| UI-6 animation | 🔵 Info | CONFIRMED | Code unchanged. |
| UI-7 private functions of git-dashboard | 🔵 Info | CONFIRMED, wider | See [UI-7](#ui-7). |

---

## Findings

<a id="ui-6"></a>
### 🔵 UI-6 — Status line redraws random icons and colors
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/lualine/cosmic.lua:75-108`; `lualine/utils/StatusBar.lua:66` |

**Evidence** Code reading; CPU use not measured.

**Problem** Intentional animation, refreshed every 500 ms.

**Impact** Constant redraws, noticeable on battery or over SSH.

**Recommendation**
1. None needed.

<a id="ui-7"></a>
### 🔵 UI-7 — Three security fixes depend on private parts of plugins
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/git_dashboard.lua:3`; `lua/plugins/gitsigns.lua:6-24`; `lua/plugins/lualine/init.lua:4-15` |

**Evidence** Code reading. The hostile branch, user name, folder, `diffthis`, `show` and terminal-buffer tests pass.

**Problem** Intentional: functions of git-dashboard are replaced, a gitsigns module is loaded with its own `vim.cmd`, and a lualine function gets its own `expand()`. The plugins are pinned.

**Impact** Moving a pin can silently bring the injection back.

**Recommendation**
1. Keep the pins; after moving one, run `tests/test_ui.py` and `tests/test_hostile_names.py`.

---

## Checked, no issue found
- Status line: hostile folder, branch, server name and file encoding are shown literally (tests).
- Tab line escapes `%`.
- A hostile branch name in session save and restore ran nothing.
- The dashboard is not built when a file argument is given; its IDE keys stop when the variable is unset.
- Git signs attach, and `:Gitsigns diffthis` / `show` run nothing in a folder with backticks (tests).
