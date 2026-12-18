# Project review v6: Neovim configuration

Date: 2026-12-18 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v5](../review-v5/README.md), [review-v4](../review-v4/README.md), [review-v3](../review-v3/README.md), [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 107 Lua files (8,770 lines including `init.lua`) and 6 Bash / query / Python / PowerShell files (895 lines), plus README, lock and config files; `tests/` (33 files, 30 of them Python with 5,383 lines) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py -t 1500`: **361 passed, 0 failed**, 14 min 29 s (12 CPUs, hostile files in 3 shards; Python 3.12.3, bubblewrap 0.9.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments on the configuration and on copies of it, a stand-in chat agent, measurements, four mutation checks, and code reading where stated |
| **High findings** | **0** (review-v5 had 3; all are fixed) |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v5 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v5 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- All three High findings of review-v5 (a line break in a name) are fixed, and so are both Medium ones and the backup pruning. The tests for the line-break, shell-escaping and pruning fixes fail when the fix is taken out (the completion guard was not mutation-checked).
- Hostile names ran nothing through the tree, the mapped pickers, command-line completion, shell completion, the status line, the dashboard, git signs, chat and sessions.
- The 361 tests pass; spec, lock and installed plugin commits agree (30 of 30).

**Top risks**
1. **`<Tab>` picks the wrong item.** The alphabetically first loose match wins over the good one: `:!rm test<Tab><CR>` deleted `attest.py` instead of `test.py` ([CMP-5](completion.md#cmp-5)). A one-line change fixes it.
2. **Two plugin commands still run code from a file's name**: `<C-t>` in `git_bcommits_range` ([TEL-15](telescope.md#tel-15)) and `:LspClangdSwitchSourceHeader` ([LSP-14](lsp.md#lsp-14)). Both have to be called by name.
3. **The notice that a session was not saved cannot be seen**, and an older session is restored later ([SES-10](sessions-and-chat.md#ses-10)).

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 0 | 1 | 5 | 6 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 1 | 0 | 3 | 4 |
| [Completion](completion.md) | 0 | 1 | 0 | 0 | 1 |
| [Telescope](telescope.md) | 0 | 1 | 0 | 3 | 4 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 3 | 3 |
| [Interface](ui.md) | 0 | 0 | 0 | 3 | 3 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 1 | 5 | 6 |
| [Platform](platform.md) | 0 | 0 | 2 | 1 | 3 |
| **Total** | **0** | **3** | **4** | **26** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding of its own, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ✅ | ✅ | ✅ | ✅ | ⚠️ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ✅ | ✅ | ⚠️ | — | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ⚠️ | ✅ | ✅ | ⚠️ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ⚠️ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ✅ | ✅ | ✅ | ✅ | — | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| Platform | — | — | ✅ | — | — | — | — | — | ⚠️ | — | ⚠️ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🟠 | Completion | Sort by score before kind and label (tried on a copy) | [CMP-5](completion.md#cmp-5) |
| 2 | 🟠 | Pickers | Give `git_bcommits_range` the escaped new-tab action (tried on a copy) | [TEL-15](telescope.md#tel-15) |
| 3 | 🟠 | LSP | Redefine the clangd header command to open the name literally (tried on a copy) | [LSP-14](lsp.md#lsp-14) |
| 4 | 🟡 | Sessions | Show "not saved" where it can be read | [SES-10](sessions-and-chat.md#ses-10) |
| 5 | 🟡 | Small fixes | Clamp the line-move keys; correct the cheat sheet row | [CORE-25](core.md#core-25), [PLAT-10](platform.md#plat-10) |
| 6 | 🟡 | Tests | A test with each fix | [PLAT-4](platform.md#plat-4) |
| 7 | 🔵 | Optional | `core.fsmonitor=false` for git run by plugins; change `<CR>` in the commit pickers | [UI-9](ui.md#ui-9), [TEL-13](telescope.md#tel-13) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v5 | 33 |
| Fixed | 6 |
| Still listed | 27 (25 `CONFIRMED`, 1 `UPGRADED`, 1 `DOWNGRADED`) |
| `NEW` in this review | 6 |
| Total listed here | 33 |

**Fixed:** SES-8, TEL-14, TREE-6 (High), CMP-9, CMP-10 (Medium), CORE-20 (Low).

**Severity changes**
- [CMP-5](completion.md#cmp-5) Info → Medium: running it shows a wrong file is inserted and can be deleted; it was judged by reading before.
- [SES-9](sessions-and-chat.md#ses-9) Low → Info: long folder paths no longer raise `E190`; the `%` case left is rare and upstream. That the new warning cannot be seen is [SES-10](sessions-and-chat.md#ses-10).

**Partially refuted:** none.

**New:** [TEL-15](telescope.md#tel-15), [LSP-14](lsp.md#lsp-14) (both present before and missed), [SES-10](sessions-and-chat.md#ses-10) (came with a fix), [SES-11](sessions-and-chat.md#ses-11), [CORE-25](core.md#core-25), [PLAT-10](platform.md#plat-10).

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files or ran `id` into one, inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite; again on a copy with the three Medium fixes | 361 passed, 0 failed, both times |
| Four protections disabled, one per copy, with their test file | each caught: 2, 5, 8 and 7 tests failed |
| `:e %:p:h/`, `%:p/`, `##/`, `<cfile>:p:h/`, `#<-1/`, `$PWD/`, `${PWD}/` in a backtick folder | nothing ran |
| 16 hostile names completed into `:!`, `:terminal` and other shell commands | nothing ran; escaped as stock Neovim does |
| Line-break name: Recent files split and tab keys, `<C-M-b>` then quit | nothing ran, error shown |
| `<Tab>` after short input, stock against this configuration | wrong item first; `:!rm test<Tab><CR>` removed `attest.py` ([CMP-5](completion.md#cmp-5)) |
| `git_bcommits_range` and `git_bcommits`, `<C-t>`, on a backtick file name | first ran, second did not ([TEL-15](telescope.md#tel-15)) |
| `:Telescope tags` with a hostile tags file, preview | nothing ran |
| `:LspClangdSwitchSourceHeader` on a backtick file pair | command ran ([LSP-14](lsp.md#lsp-14)) |
| Quit in a folder with a line break or a too long path; `<leader>pS` on `a%b` | warning written before the alternate screen is left; `E344` ([SES-10](sessions-and-chat.md#ses-10), [SES-9](sessions-and-chat.md#ses-9)) |
| `:qa` while a stand-in agent's edit waits for permission | existing file rewritten with a final newline ([SES-11](sessions-and-chat.md#ses-11)) |
| `<A-k>` in insert mode on line 1, `<A-j>` on the last line | `E16`, normal mode ([CORE-25](core.md#core-25)) |
| `<Tab>`, `<S-Tab>`, `<C-j>` in a LuaSnip snippet | only `<C-j>` jumped ([PLAT-10](platform.md#plat-10)) |
| Five future-dated backups, three saves; secret file names | newest kept; some secrets copied ([CORE-13](core.md#core-13)) |
| `--cmd "set nofixeol ignorecase nohlsearch list mouse="` | the config undoes them ([CORE-24](core.md#core-24)) |
| `<leader>fgb` `<CR>`; `<leader>fgc` `<C-j>` `<CR>` | uncommitted line lost; detached HEAD |
| Project picker, 62,440 folders | 2.32 s first, 0.05 s second |
| Repository with `core.fsmonitor`: dashboard only; a file opened | not run; command ran |
| Tree open: `:close`, `:q`, `:bd` on the last file window | Neovim quits; modified buffer saved |
| 13 MB Lua file | peak 597 MB (small file 57 MB) |
| Plugin pins through lazy; installed commits against the lock | 28 of 30 pinned; all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions. The project picker's scan depth of 20 and the unused pre-push hook are taken as the owner's decisions.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat with the real adapter were not exercised.
- **Live grep and the TODO search** were not run: `rg` on this machine is not a real program.
- **jdtls and Gradle:** whether opening a file of an untrusted project runs its build scripts was not verified.
- **Third-party plugins** were read only along the paths named here.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview rendering, `font_setup.ps1`, the cheat sheet generator, the `friendly-snippets` collection.
- **Not inspected:** the real account's state and data folders, including whether existing session files there are affected. The working tree holds uncommitted changes, reviewed as they are.
- **Mutation check** covered four protections only.
- **Fixes:** only those for CMP-5, TEL-15 and LSP-14 were tried (on a copy, in the sandbox); the other recommendations are untested.
- **Timings and memory figures** are for relative comparison only.
