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
| [UI-8](#ui-8) | 🟡 | 9 | `change_to_vcs_root` has no effect with the chosen dashboard theme | NEW |
| [UI-6](#ui-6) | 🔵 | 8 | Status line redraws random icons and colors | CONFIRMED |
| [UI-7](#ui-7) | 🔵 | 7, 9 | Three security fixes depend on private parts of plugins | CONFIRMED |
| [UI-9](#ui-9) | 🔵 | 3, 7 | Git integrations run the commands a repository's own git config names | NEW |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| UI-6 random animation | 🔵 Info | CONFIRMED | `lualine/cosmic.lua:84,103,223,277`; refresh at `lualine/utils/StatusBar.lua:65-66`. |
| UI-7 private parts of plugins | 🔵 Info | CONFIRMED | `git_dashboard.lua:3-61`, `gitsigns.lua:6-24`, `lualine/init.lua:4-15`. |

---

## Findings

<a id="ui-8"></a>
### 🟡 UI-8 — `change_to_vcs_root` has no effect with the chosen dashboard theme
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/dashboard/dashboard.lua:28-29` |

**Evidence** Code reading of the installed plugin: the option is stored in `dashboard/init.lua:205` and read only by `theme/hyper.lua:338-339`. This config uses `theme = "doom"`, and `theme/doom.lua` never reads it.

**Problem** The line says the dashboard changes to the repository root. It does not.

**Impact** Misleading to whoever edits the config next.

**Recommendation**
1. Delete the line.

<a id="ui-6"></a>
### 🔵 UI-6 — Status line redraws random icons and colors
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/lualine/cosmic.lua:84,103,223,277`; `lua/plugins/lualine/utils/utils.lua:44-72`; `lua/plugins/lualine/utils/StatusBar.lua:65-66` |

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
| **Location** | `lua/plugins/git_dashboard.lua:3-61`; `lua/plugins/gitsigns.lua:6-24`; `lua/plugins/lualine/init.lua:4-15` |

**Evidence** Code reading. The hostile branch, user name, folder, `diffthis`, `show` and terminal tests pass in the suite run.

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
| **Status** | NEW |
| **Location** | `lua/plugins/gitsigns.lua:27-34` |

**Evidence** Sandbox: a repository whose `.git/config` sets `core.fsmonitor` to a shell command. Opening one of its files ran the command; the caller was the `git ... ls-files` which gitsigns starts. Opening the dashboard only, with no file, did not run it.

**Problem** This is git's trust model, not a mistake of the config: any editor or shell prompt which runs git in that folder does the same. A clone does not carry `.git/config`; an unpacked archive or a copied folder does, and it belongs to you, so `safe.directory` does not stop it.

**Impact** Opening a file from an untrusted archive which ships its own `.git` folder can run commands. This config otherwise treats "opening a repository runs nothing" as a goal.

**Recommendation**
1. Optional hardening: set `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=core.fsmonitor`, `GIT_CONFIG_VALUE_0=false` in `vim.env` at startup (merge with any entries already there). This covers this one setting only; filters and other hooks in git config remain.
2. Otherwise inspect `.git/config` of unpacked projects before opening them.

---

## Checked, no issue found
- A folder and a file named with a Vim `expand()` expression (`%:s...\=system(...)`), inside a git repository: dashboard, opening files, `:Gitsigns diffthis` and `show`, `:terminal` and `:Dashboard` ran nothing (sandbox).
- A `:!` command while the dashboard is shown: the dashboard stays shown and unmodifiable, with no error message (sandbox).
- Status line: folder, branch, server name and file encoding are shown literally (`tests/test_ui.py`).
- The other `expand()` calls of the lualine components take `%` and `#` forms of the current buffer, which run nothing; git is given argument lists.
- The dashboard is not built when a file argument is given; its IDE keys stop when the variable is unset.
