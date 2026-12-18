# Project review v2: Neovim configuration

Date: 2026-12-16 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous review: [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 101 Lua files (7,913 lines) and 6 Bash / query / Python / PowerShell files (889 lines), plus README, lock and config files |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py`: **89 passed, 0 failed**, 10 min 04 s (Python 3.12.3, bubblewrap 0.9.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments, a mutated copy of the repository for test strength, measurements, and code reading where stated |
| **High findings** | **2**: both run a folder name as a command |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v1 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v1 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- The review-v1 problems are largely gone: 39 of 55 findings are fixed, including all four High and 11 of the 12 Medium ones; the twelfth (TEL-2) is now Low.
- Hostile data is handled deliberately in the title, tab line, status line, chat headers, git heatmap and preview, and the tests for these fail when the protection is removed.
- Spec, lock and installed plugin commits agree; the README now describes the setup.

**Top risks**
1. **Folder names still run as commands** when a project is opened from the picker or the browser changes directory ([TEL-7](telescope.md#tel-7)).
2. **Git pickers and the file browser run backticks** in the current folder's name ([TEL-8](telescope.md#tel-8)).
3. **A quick second save destroys the pre-edit backup** ([CORE-12](core.md#core-12)).

Until the first two are fixed, do not use `<leader>fp`, `<leader>fg*` or the file browser on cloned or unpacked folders you have not looked at.

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 1 | 2 | 2 | 5 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 0 | 1 | 2 | 3 |
| [Completion](completion.md) | 0 | 0 | 0 | 1 | 1 |
| [Telescope](telescope.md) | 2 | 0 | 3 | 0 | 5 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 2 | 2 |
| [Interface](ui.md) | 0 | 0 | 2 | 2 | 4 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 2 | 3 | 5 |
| [Platform](platform.md) | 0 | 0 | 3 | 2 | 5 |
| **Total** | **2** | **1** | **13** | **17** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | — | ✅ | ✅ | ⚠️ | ⚠️ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ✅ | ✅ | ✅ | — | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ✅ | ✅ | — | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ❌ | — | — | ⚠️ | ❌ | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ⚠️ | ⚠️ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ⚠️ | ✅ | ✅ | ⚠️ | — | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Platform | — | — | ⚠️ | — | — | — | — | — | ⚠️ | — | ⚠️ | ⚠️ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🔴 | Directory changes | Use `vim.fn.chdir`; override the project plugin's `change_project_dir`; drop or replace `<M-]>` | [TEL-7](telescope.md#tel-7) |
| 2 | 🔴 | Jobs | Stop `plenary.job` from expanding the working directory (tested patch in the report) | [TEL-8](telescope.md#tel-8) |
| 3 | 🟡 | Tests | Add hostile-folder tests with fixes 1 and 2 | [TEL-10](telescope.md#tel-10) |
| 4 | 🟠 | Backups | Do not overwrite a backup made in the same second | [CORE-12](core.md#core-12) |
| 5 | 🟡 | Commit | Track `utils/keymap.lua` and `tests/` | [PLAT-7](platform.md#plat-7) |
| 6 | 🟡 | Test sandbox | Hide `/run` | [PLAT-8](platform.md#plat-8) |
| 7 | 🟡 | Upgrade safety | Replace `vim.highlight.on_yank` | [CORE-14](core.md#core-14) |
| 8 | 🟡 | Small fixes | Session folder slash, quota type checks, `rg` check, secret patterns, scan depth, dead code, double heatmap, curl limits, graph files | [SES-4](sessions-and-chat.md#ses-4), [SES-5](sessions-and-chat.md#ses-5), [TEL-9](telescope.md#tel-9), [CORE-13](core.md#core-13), [TEL-2](telescope.md#tel-2), [UI-8](ui.md#ui-8), [UI-3](ui.md#ui-3), [LSP-9](lsp.md#lsp-9), [PLAT-5](platform.md#plat-5) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v1 | 55 |
| Fixed | 39 |
| Still listed (12 `CONFIRMED`, 4 `DOWNGRADED`) | 16 |
| `NEW` in this review | 17 |
| Total listed here | 33 |

**Severity changes**

| ID | Change | Reason |
|---|---|---|
| [TEL-2](telescope.md#tel-2) | 🟠 → 🟡 | The scan moved from startup to first use |
| [TREE-2](file-tree.md#tree-2) | 🟡 → 🔵 | Key guide corrected; the rest is a stated trade-off |
| [PLAT-2](platform.md#plat-2) | 🟡 → 🔵 | Lock committed and matching; third-party specs pinned |
| [PLAT-4](platform.md#plat-4) | 🟡 → 🔵 | A test suite now exists; CI and some coverage do not |

**Upgraded:** none. **Partially refuted:** none; no experiment contradicted an earlier claim.

**New findings:** [TEL-7](telescope.md#tel-7), [TEL-8](telescope.md#tel-8), [TEL-9](telescope.md#tel-9), [TEL-10](telescope.md#tel-10), [CORE-12](core.md#core-12), [CORE-13](core.md#core-13), [CORE-14](core.md#core-14), [CORE-15](core.md#core-15), [LSP-9](lsp.md#lsp-9), [LSP-10](lsp.md#lsp-10), [UI-7](ui.md#ui-7), [UI-8](ui.md#ui-8), [SES-4](sessions-and-chat.md#ses-4), [SES-5](sessions-and-chat.md#ses-5), [SES-6](sessions-and-chat.md#ses-6), [PLAT-7](platform.md#plat-7), [PLAT-8](platform.md#plat-8). TEL-7 and TEL-8 are not caused by the fixes: the code paths existed at review-v1 and were missed.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite | 89 passed, 0 failed |
| 8 deliberate defects in a copy of the repository | each caught by its test |
| Project folder with backticks; `<CR>`, `<C-b>`, `<C-p>`, `<C-s>` | marker created by each |
| Folders `pw` and `pw\|!id>…`, project picker | marker created |
| File browser `<M-]>` on `x\|!id>…` | marker created |
| Backtick working folder; `fgc`, `fgb`, `fgs`, file browser, `:Gitsigns diffthis` | marker created |
| Same folder name; start, save, other pickers, tree, chat, Mason, dashboard, sessions | no marker |
| `vim.fn.chdir` on hostile names; patched `plenary.job` | no marker; pickers still list |
| Hostile file and folder names in title, tab and status line | no marker |
| Hostile branch, user name, remote URL, folder for the dashboard | no marker, shown literally |
| Hostile file names in the Telescope preview | no marker |
| Search then `<C-w>` | buffer unchanged |
| 3 saves in one second | one backup, original lost |
| 8 saves 1.1 s apart; relative, `..` and `:saveas` targets | 5 kept; names correct |
| Help hook with searches and `h…` commands | only real help commands opened help |
| `0x7f` and `0x08` in the command line | delete; command-line window |
| Yank then `:checkhealth vim.deprecated` | two warnings from `core/autocmd.lua` |
| Dashboard with counting wrappers | git work done twice |
| First project scan, about 60,000 directories | 1.6 s without response |
| Large Lua, JSON and long-line files | see [SYN-1](syntax.md#syn-1) |
| `<leader>flg` without `rg` | spawn traceback |
| Session save on quit | file outside `sessions/` |
| Malformed quota payloads | Lua errors |
| Tree preview toggle; `:q!` and `:q` beside the tree | works; `:q!` discards, `:q` auto-saves |
| Socket `connect()` inside the sandbox | D-Bus, systemd user and gpg-agent reachable |
| Installed plugin commits against the lock | all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat prompt were not exercised ([LSP-9](lsp.md#lsp-9) is from reading).
- **Project-local server settings** (for example a `.luarc.json` naming a Lua plugin) were tried once with `lua_ls` and ran nothing; this is not proof that opening untrusted projects with language servers is safe. Build tools run by `jdtls` were not examined.
- **Third-party plugins** were read only along the paths named here. The hostile-name search covered the keys listed in the experiments, not every plugin command.
- **Not run:** tree file operations, markview and todo-comments rendering, `font_setup.ps1`, the cheat sheet generator. The accuracy of the cheat sheet and `misc/nvim_note.txt` was not checked.
- **Not inspected:** the real account's state and data folders, so leftovers of the old spell and swap paths are unknown.
- **Recommendations:** only the `vim.fn.chdir` replacement (on its own) and the `plenary.job` patch were tried; the other fixes are untested.
- **Timings** are for relative comparison only.
