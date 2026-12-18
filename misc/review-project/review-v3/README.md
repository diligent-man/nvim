# Project review v3: Neovim configuration

Date: 2026-12-17 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 104 Lua files (8,218 lines) and 6 Bash / query / Python / PowerShell files (895 lines), plus README, lock and config files; `tests/` (3,340 lines) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py`: **148 passed, 0 failed**, 41 min 54 s with experiments running alongside (Python 3.12.3, bubblewrap 0.9.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments on the configuration and on copies of it, a stand-in chat agent, measurements, and code reading where stated |
| **High findings** | **0** (one Medium, [SES-7](sessions-and-chat.md#ses-7), would be High if the real chat adapter forwards the path) |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v2 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v2 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- Both High findings and the Medium finding of review-v2 are fixed, and the fixes held up against name shapes the tests do not use.
- Hostile data is handled deliberately in pickers, tree, git features, status line, title, headers and sessions, with 148 passing tests.
- Spec, lock and installed plugin commits agree; the sandbox keeps test runs away from the account.

**Top risks**
1. **A path sent by the chat agent can run as a command** in the diff preview, in one case before you answer ([SES-7](sessions-and-chat.md#ses-7); the real adapter's part is unverified).
2. **Typing `%:p:h/` on the command line runs backticks** in the current folder's name ([CMP-6](completion.md#cmp-6)).
3. **`-R`, `-b`, `-M` and `-m` are ignored or break startup**; a file opened read-only is saved on `:q` ([CORE-16](core.md#core-16)).

Until the first two are fixed, read the path in a chat permission prompt before answering, and do not open the chat or type path shorthands in cloned or unpacked folders you have not looked at.

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 1 | 3 | 5 | 9 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 0 | 1 | 2 | 3 |
| [Completion](completion.md) | 0 | 1 | 0 | 1 | 2 |
| [Telescope](telescope.md) | 0 | 0 | 1 | 2 | 3 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 2 | 2 |
| [Interface](ui.md) | 0 | 0 | 0 | 2 | 2 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 1 | 0 | 3 | 4 |
| [Platform](platform.md) | 0 | 0 | 1 | 2 | 3 |
| **Total** | **0** | **3** | **6** | **22** | **31** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ⚠️ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ✅ | ⚠️ | ⚠️ | — | — | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ✅ | — | — | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ✅ | ✅ | ⚠️ | ✅ | — | ✅ | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Platform | — | — | ✅ | — | — | — | — | — | ✅ | — | ⚠️ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🟠 | Chat | Treat a `scheme://` path from the agent as a file name (tested patch in the report) | [SES-7](sessions-and-chat.md#ses-7) |
| 2 | 🟠 | Command line | No completion source for `%`, `#`, `<` when the path holds a backtick (tested patch) | [CMP-6](completion.md#cmp-6) |
| 3 | 🟠 | Options | Delete the lines which reset `binary`, `modifiable`, `modified`, `readonly`, `fileencoding`, `write` (tested) | [CORE-16](core.md#core-16) |
| 4 | 🟡 | Backups | Do not count identical copies; give long names a shorter backup name | [CORE-18](core.md#core-18), [CORE-17](core.md#core-17) |
| 5 | 🟡 | Startup | `pcall` around the colorscheme | [CORE-19](core.md#core-19) |
| 6 | 🟡 | Small fixes | YAML entry without key; code lines containing `\|` | [TEL-11](telescope.md#tel-11), [LSP-11](lsp.md#lsp-11) |
| 7 | 🟡 | Tests | Run files in parallel and replace fixed waits | [PLAT-9](platform.md#plat-9) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v2 | 33 |
| Fixed | 14 |
| Still listed (17 `CONFIRMED`, 2 `DOWNGRADED`) | 19 |
| `NEW` in this review | 12 |
| Total listed here | 31 |

**Fixed:** TEL-7, TEL-8, TEL-9, TEL-10, CORE-12, CORE-14, LSP-9, UI-3, UI-8, SES-4, SES-5, PLAT-5, PLAT-7, PLAT-8.

**Severity changes**

| ID | Change | Reason |
|---|---|---|
| [CORE-13](core.md#core-13) | 🟡 → 🔵 | The common secret names are excluded now; some remain |
| [TEL-2](telescope.md#tel-2) | 🟡 → 🔵 | The scan depth is the owner's documented choice |

**Upgraded:** none. **Partially refuted:** none; no experiment contradicted an earlier claim.

**New findings:** [CORE-16](core.md#core-16), [CORE-17](core.md#core-17), [CORE-18](core.md#core-18), [CORE-19](core.md#core-19), [CORE-20](core.md#core-20), [CORE-21](core.md#core-21), [LSP-11](lsp.md#lsp-11), [CMP-6](completion.md#cmp-6), [TEL-11](telescope.md#tel-11), [TEL-12](telescope.md#tel-12), [SES-7](sessions-and-chat.md#ses-7), [PLAT-9](platform.md#plat-9). CORE-17 follows from the longer backup extension that fixed CORE-12; the other defects were present before and were missed.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite | 148 passed, 0 failed |
| Hostile folder names with a newline, braces and spaces, `%` `!` `\|`; project picker, git pickers, file browser | no marker |
| Stand-in chat agent asks to edit a `term://` path | command ran (after "Allow"; before the answer with a matching folder) |
| The same with the proposed wrapper | no marker |
| Typing `%:p:h/` in a backtick folder, without `<Tab>` | marker created; stock Neovim: only on `<Tab>` |
| The same with the proposed override; with ghost text off | no marker; marker created |
| `getcompletion()` / `expand()` with other shell-like text | nothing ran |
| `nvim -R`, `-b`, `-M`, `-m` with this configuration and stock | flags undone; `-M` aborts startup |
| The same with the option lines deleted in a copy | flags honoured; `-R` then `:q` keeps the file |
| File names of 200 to 244 bytes, `:w` and `:w!` | from 229 bytes `:w` fails, `:w!` saves |
| One change, then six saves | all five backups identical, original gone |
| Eight quick writes through a symlink | newest five kept |
| Copy of the configuration with a missing colorscheme | core settings absent |
| Secret file names against `backupskip` | 4 of 6 copied (`.env`, `.key` not) |
| Save time with up to 100,000 other backups | 0.3 ms to 50.6 ms |
| YAML file with an entry without key, `<leader>fy` | Lua traceback |
| Reference line containing ` \| ` in the result list | shown cut |
| Project picker, first use, about 60,000 directories | 2.3 s, then 0.05 s |
| `<leader>flg`, `<leader>Ct` without `rg` | warning |
| Old session files; new session | moved into `sessions/`, nothing overwritten |
| Session with a hostile branch name | restored, nothing ran |
| Malformed quota payloads | no error |
| Git calls at dashboard start | one `git log` |
| Sockets reachable inside the sandbox | none usable |
| Installed plugin commits against the lock | all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat were not exercised. In particular, whether the real chat adapter with Claude Code forwards a `term://` path ([SES-7](sessions-and-chat.md#ses-7)) is **unproven**.
- **Third-party plugins** were read only along the paths named here. Git features run `git` in the opened repository; what a hostile repository-local git configuration could do was not examined.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview and todo-comments rendering, `font_setup.ps1`, the cheat sheet generator.
- **Not re-measured:** the large-file figures ([SYN-1](syntax.md#syn-1)). The mutation check of the tests done for review-v2 was not repeated.
- **Not inspected:** the real account's state and data folders.
- **Recommendations:** the patches for CORE-16, CMP-6 and SES-7 were tried in the sandbox; the other fixes are untested.
- **Timings** are for relative comparison only.
