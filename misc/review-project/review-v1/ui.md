# Feature: Interface (dashboard, status line, git signs, popups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/dashboard/**`, `git_dashboard.lua`, `gitsigns.lua`, `lualine/**`, `hl_chunk.lua`, `autopairs.lua`, `devicons.lua`, `mini_icons.lua`, `which_key.lua` (popup settings) |
| **Assumptions** | Git signs are meant to show in the sign column (signs, highlights and a status-line counter are configured). |

### End-to-end flow
```text
VimEnter ─► dashboard opts ─► LogoManager ─► git-dashboard heatmap ─► git commands (shell) ─► header
buffer ─► gitsigns (attach) ─► signs + b:gitsigns_status_dict ─► lualine diff counter
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [UI-1](#ui-1) | 🔴 | 3, 7 | A git branch name runs code at startup | NEW |
| [UI-2](#ui-2) | 🟠 | 1, 2 | Gitsigns never attaches | NEW |
| [UI-3](#ui-3) | 🟡 | 8 | Git history is read synchronously on every start | NEW |
| [UI-4](#ui-4) | 🟡 | 3, 6 | IDE shortcuts run `./pycharm.sh` from `$HOME` when unset | NEW |
| [UI-5](#ui-5) | 🟡 | 1, 9, 10 | Small configuration defects | NEW |
| [UI-6](#ui-6) | 🔵 | 8 | Status line redraws random icons and colors | NEW |

---

## Findings

<a id="ui-1"></a>
### 🔴 UI-1 — A git branch name runs code at startup
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/git_dashboard.lua:25`, `lua/plugins/dashboard/collected_logos.lua:688`; upstream `git-dashboard-nvim/lua/git-dashboard-nvim/git.lua:86-95` |

**Evidence** (sandbox TUI test). In a repository on a branch named `x;id>PWNED_BRANCH;`, started `nvim` with no arguments, and again with `nvim f.txt`. Both created `PWNED_BRANCH` containing the output of `id`.

**Problem** With `use_current_branch = true`, the plugin concatenates the branch name unquoted into a `git log` command run by a shell. The config calls it from the dashboard options on every start, whether or not the dashboard is shown. Git allows `;`, `>`, `$`, `(` and `|` in branch names.

**Impact** Cloning a repository whose default branch is named maliciously, then starting Neovim inside it, executes commands as you. No prompt, no keypress.

**Recommendation**
1. Remove the heatmap: drop the call at `collected_logos.lua:688` and the plugin.
2. If you keep it, set `use_current_branch = false` **and** `use_git_username_as_author = false` with a fixed `author`, since both values come from the repository. Then repeat the test above.

<a id="ui-2"></a>
### 🟠 UI-2 — Gitsigns never attaches
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 2 End-to-end flow |
| **Status** | NEW |
| **Location** | `lua/plugins/gitsigns.lua:39` |

**Evidence** Opened a tracked file with an uncommitted change: `b:gitsigns_status_dict` was `nil` and there were 0 gitsigns extmarks.

**Problem** `auto_attach = false`, and nothing calls `attach`.

**Impact** No git signs or line highlights, and the status-line diff counter never shows.

**Recommendation**
1. Remove `auto_attach = false`. Then check that `linehl = true` is really wanted, since it will now take effect.

<a id="ui-3"></a>
### 🟡 UI-3 — Git history is read synchronously on every start
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 8 Performance |
| **Status** | NEW |
| **Location** | `lua/plugins/dashboard/collected_logos.lua:686-714` |

**Evidence** (median of 5 headless starts)

| Commits this year in the current repository | Startup |
|---|---|
| 100 | 134 ms |
| 20,000 | 227 ms |
| 200,000 | 1,093 ms |

Numbers are only good for relative comparison.

**Problem** The heatmap runs git with blocking `io.popen`, also when opening a file directly.

**Impact** Slower start in busy repositories.

**Recommendation**
1. Covered by [UI-1](#ui-1); if kept, only build it when no file argument is given.

<a id="ui-4"></a>
### 🟡 UI-4 — IDE shortcuts run `./pycharm.sh` from `$HOME` when unset
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 3 Security, 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/dashboard/dashboard.lua:73-84` |

**Evidence** With `PYCHARM` unset and a script `~/pycharm.sh`, pressing `P` on the dashboard ran it. The `IntelliJ` entry has the same shape (not run).

**Problem** `cd $PYCHARM && ...` with an empty variable changes to `$HOME`.

**Impact** Runs whatever file of that name is in `$HOME`; otherwise fails without a useful message.

**Recommendation**
1. Use `cd "${PYCHARM:?not set}" && ./pycharm.sh &`.

<a id="ui-5"></a>
### 🟡 UI-5 — Small configuration defects
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design, 10 |
| **Status** | NEW |
| **Location** | `lualine/cosmic.lua:336-342,358-363`, `dashboard/collected_logos.lua:734`, `hl_chunk.lua:3,54`, `autopairs.lua:9-16` |

**Evidence** The two separator `cond` functions returned a `function` (always truthy). `LogoManager.new("ascii", 99)` passed the assert. The rest is code reading.

**Problem** `cond` returns the predicate instead of calling it; the assert uses `or` where `and` is meant; `verion` is a typo; `max_file_size = 1024^4`; autopairs `opts` are ignored because `config` calls `setup({})`.

**Impact** Separators ignore the width limit; bad values are not caught.

**Recommendation**
1. Call the predicate, use `and`, fix the typo, pass `opts` to `setup`.

<a id="ui-6"></a>
### 🔵 UI-6 — Status line redraws random icons and colors
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | NEW |
| **Location** | `lualine/cosmic.lua:82-119`, `lualine/utils/StatusBar.lua:65-70` |

**Evidence** Code reading; CPU use not measured.

**Problem** Intentional animation, refreshed every 500 ms.

**Impact** Constant redraws, noticeable on battery or over SSH.

**Recommendation**
1. No change needed.
