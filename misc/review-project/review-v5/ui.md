# Feature: Interface (dashboard, status line, git signs, popups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/dashboard/**`, `git_dashboard.lua`, `gitsigns.lua`, `lualine/**`, `hl_chunk.lua`, `autopairs.lua`, `devicons.lua`, `mini_icons.lua` |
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

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| UI-8 `change_to_vcs_root` | 🟡 Low | **Fixed** | The line is gone from `dashboard/dashboard.lua`; nothing in `lua/` names it. |
| UI-6 random animation | 🔵 Info | CONFIRMED | `lualine/cosmic.lua:78,97,160,318`; refresh at `lualine/utils/StatusBar.lua:64-66`. |
| UI-7 private parts of plugins | 🔵 Info | CONFIRMED | `git_dashboard.lua:3-61`, `gitsigns.lua:6-24`, `lualine/init.lua:4-17`. |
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
| **Location** | `lua/plugins/lualine/cosmic.lua:78,97,160,318`; `lua/plugins/lualine/utils/utils.lua:44-72,148-150`; `lua/plugins/lualine/utils/StatusBar.lua:64-66` |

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
| **Location** | `lua/plugins/git_dashboard.lua:3-61`; `lua/plugins/gitsigns.lua:6-24`; `lua/plugins/lualine/init.lua:4-17` |

**Evidence** Code reading. The hostile branch, user name, folder, `diffthis`, `show` and terminal tests pass in the suite run. The lualine replacement changed since v4: only the fixed text `%:p:h` reaches `expand()`; every other text goes to `vim.fs.normalize`. `git_branch.lua` calls it in two places (lines 78 and 90).

**Problem** Intentional: functions of git-dashboard are replaced, a gitsigns module is loaded with its own `vim.cmd`, and a lualine function gets its own `expand()`. The plugins are pinned.

**Impact** Moving a pin can silently bring the injection back.

**Recommendation**
1. Keep the pins; after moving one, run `tests/test_ui.py`, `tests/test_hostile_editor.py` and `tests/test_hostile_jobs.py`.

<a id="ui-9"></a>
### 🔵 UI-9 — Git integrations run the commands a repository's own git config names
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/gitsigns.lua:32-34` |

**Evidence** Sandbox: a repository whose `.git/config` sets `core.fsmonitor` to a shell script. The dashboard alone did not run it; opening one of its files did, and the caller was the `git ... ls-files` which gitsigns starts.

**Problem** This is git's trust model, not a mistake of the config: any editor or shell prompt which runs git in that folder does the same. A clone does not carry `.git/config`; an unpacked archive or a copied folder does, and it belongs to you, so `safe.directory` does not stop it.

**Impact** Opening a file from an untrusted archive which ships its own `.git` folder can run commands.

**Recommendation**
1. Optional hardening: set `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=core.fsmonitor`, `GIT_CONFIG_VALUE_0=false` in `vim.env` at startup (merge with any entries already there). This covers this one setting only; filters and other hooks in git config remain.
2. Otherwise inspect `.git/config` of unpacked projects before opening them.

---

## Checked, no issue found
- Branch, user name, remote URL and folder names on the dashboard and in the status line are shown literally and run nothing (`tests/test_ui.py`, `tests/test_hostile_editor.py`).
- Starting Neovim inside a folder whose name holds a line break: nothing ran while the dashboard or a file was shown (it runs at quit, through the session: [SES-8](sessions-and-chat.md#ses-8)).
- The other `expand()` calls of the lualine components take `%` and `#` forms of the current buffer, which run nothing; git is given argument lists.
- The dashboard is not built when a file argument is given; its IDE keys stop when the variable is unset, and its actions are fixed texts without names.
