# Project review v5: Neovim configuration

Date: 2026-12-17 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v4](../review-v4/README.md), [review-v3](../review-v3/README.md), [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 105 Lua files (8,478 lines including `init.lua`) and 6 Bash / query / Python / PowerShell files (895 lines), plus README, lock and config files; `tests/` (30 files, 4,638 lines of Python) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py -t 1500`: **322 passed, 0 failed**, 631 s (12 CPUs, hostile files in 3 shards; Python 3.12.3, bubblewrap 0.9.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments on the configuration and on copies of it, a stand-in chat agent, measurements, and code reading where stated |
| **High findings** | **3**, one root cause (a line break in a name): [SES-8](sessions-and-chat.md#ses-8), [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6). All were present before and missed by earlier reviews |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v4 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v4 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- The High finding of review-v4 and every other review-v4 finding above Info, except the backup pruning and the test gaps, are fixed.
- Hostile names with backticks, `|`, `$`, `expand()` expressions, modifiers and globs ran nothing through pickers, tree, git features, status line, chat and sessions; the 322 tests pass.
- Spec, lock and installed plugin commits agree (30 of 30); the sandbox keeps test runs away from the account.

**Top risks**
1. **A file or folder name with a line break runs code.** Starting Neovim in such a folder and quitting is enough; so is picking such a file from Recent files, Git status or the file browser, or `<leader>et` on it in the tree. Git stores and clones such names ([SES-8](sessions-and-chat.md#ses-8), [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6)).
2. **Typing a file argument can still run a folder's name** in an unnamed buffer (`:e %:p:h/`), and a completed name is not escaped for the shell in `:!` and `:terminal` ([CMP-9](completion.md#cmp-9), [CMP-10](completion.md#cmp-10)).
3. **The suite passes with all of these open**, and judged the line-break name harmless for the routes where it is not ([PLAT-4](platform.md#plat-4)).

Until the High findings are fixed, look for such names before opening an unpacked or cloned project: `find . -name $'*\n*'`.

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 0 | 1 | 5 | 6 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 0 | 0 | 3 | 3 |
| [Completion](completion.md) | 0 | 2 | 0 | 1 | 3 |
| [Telescope](telescope.md) | 1 | 0 | 0 | 3 | 4 |
| [File tree](file-tree.md) | 1 | 0 | 0 | 3 | 4 |
| [Interface](ui.md) | 0 | 0 | 0 | 3 | 3 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 1 | 0 | 1 | 3 | 5 |
| [Platform](platform.md) | 0 | 0 | 1 | 1 | 2 |
| **Total** | **3** | **2** | **3** | **25** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding of its own, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ⚠️ | ✅ | ❌ | — | — | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ❌ | ❌ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ❌ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ✅ | ❌ | ❌ | ✅ | — | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Platform | — | — | ✅ | — | — | — | — | — | ✅ | — | ⚠️ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🔴 | All name routes | Make `vim.fn.fnameescape` refuse a line break, at the top of `init.lua` (tried on a copy: pickers, tree and quit ran nothing, 322 tests pass) | [SES-8](sessions-and-chat.md#ses-8), [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6) |
| 2 | 🔴 | Sessions | Do not save a session which would hold a line break (tried on a copy); delete session files made from untrusted projects | [SES-8](sessions-and-chat.md#ses-8) |
| 3 | 🟠 | Completion | Cover the unnamed buffer and `#<-1` in the guard; escape a completed name for the shell (both tried on copies) | [CMP-9](completion.md#cmp-9), [CMP-10](completion.md#cmp-10) |
| 4 | 🟡 | Tests | A line-break shape without a backtick on tree, picker and session routes; a test with each other fix; enable the pre-push hook | [PLAT-4](platform.md#plat-4) |
| 5 | 🟡 | Small fixes | Never prune the backup just made; warn when a folder path is too long for a session file | [CORE-20](core.md#core-20), [SES-9](sessions-and-chat.md#ses-9) |
| 6 | 🔵 | Optional | `core.fsmonitor=false` for git run by plugins; change `<CR>` in the commit pickers | [UI-9](ui.md#ui-9), [TEL-13](telescope.md#tel-13) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v4 | 33 |
| Fixed | 6 |
| Still listed (all `CONFIRMED`) | 27 |
| `NEW` in this review | 6 |
| Total listed here | 33 |

**Fixed:** CMP-7, CMP-8, CORE-22, CORE-23, LSP-12, UI-8.

**Severity changes:** none. **Partially refuted:** no finding. The memory figure v4 recorded for [SYN-1](syntax.md#syn-1) was not reproduced with another large file (515 MB, not 196 MB); the finding stays Info.

**New findings:** [SES-8](sessions-and-chat.md#ses-8), [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6), [CMP-9](completion.md#cmp-9), [CMP-10](completion.md#cmp-10), [SES-9](sessions-and-chat.md#ses-9). CMP-9 is what the rewrite for CMP-7 still leaves; the others were present before and were missed.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files or ran `id` into one, inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite; again on a copy with the `fnameescape` override | 322 passed, 0 failed, 631 s; 322 passed, 0 failed, 630 s |
| Name with a line break: Neovim started in such a folder, then quit | command ran at quit |
| The same name as a file or folder, opened, then a session restored (tree, `<leader>ps`, `<leader>pl`, dashboard, stand-in agent with the edit allowed / rejected) | command ran; nothing when rejected |
| Recent files, Git status, file browser, project picker on such a name | command ran (table in [TEL-14](telescope.md#tel-14)) |
| Tree keys on such a name | `<leader>et` and `i` ran it; the other keys did not ([TREE-6](file-tree.md#tree-6)) |
| Such a name completed after `:e`, `:tabe`, `:sp`, `:source`, then `<CR>` | nothing ran |
| `:e %:p:h/` typed in an unnamed buffer of a backtick folder; `#<-1/` through `getcompletion` | command ran; with the candidate fix nothing ran, 13 of 13 command-line tests pass |
| `#:p:h`, `##`, `<cfile>`, `<sfile>`, `<amatch>`, `#<0`; names with quotes, braces and a line break through shell globbing (`strace`) | nothing ran |
| Completed names with `;`, `&`, spaces in `:!` and `:terminal`; with the candidate fix on a copy | command ran / name broken; with the fix escaped as stock Neovim |
| Backups: five local-time names then three saves; `TZ=UTC-9` then `UTC0` | the newer backups were pruned first ([CORE-20](core.md#core-20)); time-zone case kept all |
| Secret file names against `backupskip` | `.env`, `x.key`, `id_rsa`, `a.pem`, `.npmrc`, `credentials` not copied; `.git-credentials`, `.pgpass`, `id_ecdsa`, `id_dsa`, `store.jks`, `secrets.yaml`, `.htpasswd`, `kubeconfig` copied |
| `--cmd "set nofixeol ignorecase nohlsearch list mouse="` | the config undoes them ([CORE-24](core.md#core-24)) |
| Quit in a folder with a 262-byte path; `<leader>pS` on a folder `a%b` | `E190`, no session; error trace ([SES-9](sessions-and-chat.md#ses-9)) |
| `<leader>fgb` `<CR>`; `<leader>fgc` `<C-j>` `<CR>` | uncommitted line lost; detached HEAD |
| Project picker, about 62,000 folders | 2.22 s first, 0.05 s second |
| Repository with `core.fsmonitor` set: dashboard only; a file opened | not run; command ran from gitsigns' `ls-files` |
| `gx` on hostile Markdown links | nothing ran |
| Tree open: `:bd` unmodified, `:close` and `:q` modified, last file window | Neovim exits; modified buffer saved without asking |
| 12 MB Lua file in the terminal UI | ready in 0.2 s, 515 MB (small file 44 MB) |
| Plugin pins through lazy; installed commits against the lock | 28 of 30 pinned; all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions. The project picker's scan depth of 20 is taken as the owner's decision.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat were not exercised. Whether the real chat adapter forwards a path with a line break, as the stand-in did, is unproven.
- **Live grep and the TODO search** were not run: `rg` on this machine is not a real program.
- **Line-break names:** the diagnostics and LSP pickers were judged by reading; the split keys of the pickers were not run with the fix.
- **Third-party plugins** were read only along the paths named here. Of what a hostile repository-local git configuration could do, only `core.fsmonitor` was run.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview rendering, `font_setup.ps1`, the cheat sheet generator, the `friendly-snippets` collection.
- **Not inspected:** the real account's state and data folders, including whether existing session files there are affected; the working tree holds many uncommitted changes, reviewed as they are.
- **Mutation check of the tests** was not done.
- **Fixes:** only those for the line-break findings, CMP-9 and CMP-10 were tried (on copies, in the sandbox); the other recommendations are untested.
- **Timings** are for relative comparison only.
