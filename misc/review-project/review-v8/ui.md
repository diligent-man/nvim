# Feature: Interface (dashboard, status line, git signs, popups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/dashboard/**`, `git_dashboard.lua`, `gitsigns.lua`, `lualine/**`, `hl_chunk.lua`, `devicons.lua`, `mini_icons.lua` |
| **Assumptions** | Repository data (branch, user name, remote URL, folder name) and names shown in the status line are untrusted, as the comments in `git_dashboard.lua` and `lualine/utils/utils.lua` say. |

### End-to-end flow
```text
nvim (no file) ─► dashboard opts ─► LogoManager ─► git-dashboard (patched) ─► git ─► header
buffer ─► gitsigns ─► git ─► signs + b:gitsigns_status_dict ─► lualine diff counter
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [UI-6](#ui-6) | 🔵 | 8 | Status line redraws random icons and colors | CONFIRMED |
| [UI-7](#ui-7) | 🔵 | 7, 9 | Three security fixes depend on private parts of plugins | CONFIRMED |
| [UI-9](#ui-9) | 🔵 | 3, 7 | Git integrations run the commands a repository's own git config names | CONFIRMED |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| UI-6 random animation | 🔵 Info | CONFIRMED | `lualine/cosmic.lua:78`, `:84`, `:97`, `:103`; refresh at `lualine/utils/StatusBar.lua:66`. |
| UI-7 private parts of plugins | 🔵 Info | CONFIRMED | `git_dashboard.lua:3-65`, `gitsigns.lua:5-24`, `lualine/init.lua:4-17`. |
| UI-9 git config commands | 🔵 Info | CONFIRMED | Run again, see below. |

---

## Findings

<a id="ui-6"></a>
### 🔵 UI-6 — Status line redraws random icons and colors
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/lualine/cosmic.lua:78`, `:84`, `:97`, `:103`; `lua/plugins/lualine/utils/StatusBar.lua:66` |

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
| **Location** | `lua/plugins/git_dashboard.lua:3-65`; `lua/plugins/gitsigns.lua:5-24`; `lua/plugins/lualine/init.lua:4-17` |

**Evidence** Code reading; the hostile branch, user name, folder, `diffthis`, `show` and terminal tests pass in the suite run.

**Problem** Intentional: functions of git-dashboard are replaced, a gitsigns module is loaded with its own `vim.cmd`, and a lualine function gets its own `expand()`. The plugins are pinned.

**Impact** Moving a pin can silently bring the injection back.

**Recommendation**
1. Keep the pins; after moving one, run the suite.

<a id="ui-9"></a>
### 🔵 UI-9 — Git integrations run the commands a repository's own git config names
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/gitsigns.lua` (`setup`; git-dashboard and nvim-tree run git in the folder too) |

**Evidence** Sandbox: a repository whose `.git/config` sets `core.fsmonitor` to a shell script which touches a marker. Neovim started on the folder with no file (dashboard): no marker. Neovim started on `a.txt`: marker created. The same start with `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=core.fsmonitor`, `GIT_CONFIG_VALUE_0=false` in the environment: no marker.

**Problem** This is git's trust model, not a mistake of the config: any editor or shell prompt which runs git in that folder does the same. A clone does not carry `.git/config`; an unpacked archive or a copied folder does.

**Impact** Opening a file from an untrusted archive which ships its own `.git` folder can run commands.

**Recommendation**
1. Optional hardening: set `core.fsmonitor=false` through `GIT_CONFIG_COUNT` / `GIT_CONFIG_KEY_0` / `GIT_CONFIG_VALUE_0` in `vim.env` (merge with entries already there). The environment override worked in the experiment above. Other commands of git config remain.
2. Otherwise inspect `.git/config` of unpacked projects before opening them.

---

## Checked, no issue found
- Branch, user name, remote URL and folder names on the dashboard and in the status line are shown literally and run nothing (`test_ui.py`, `test_hostile_editor.py`).
- Git sign colors are applied (the highlight groups link to themselves in `PluginManager.lua:101-105`, which is odd but harmless).
- The dashboard's IDE keys use `${PYCHARM:?not set}` / `${INTELLIJ:?not set}`, so an unset variable stops the command instead of running something in `$HOME`.
- A `.lazy.lua` file in the start folder is not run: Neovim's trust prompt is shown.
