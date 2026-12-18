# Project review v4: Neovim configuration

Date: 2026-12-17 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v3](../review-v3/README.md), [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 104 Lua files (8,408 lines including `init.lua`) and 6 Bash / query / Python / PowerShell files (895 lines), plus README, lock and config files; `tests/` (29 files, 4,409 lines) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py`: **189 passed, 0 failed**, 319 s (12 CPUs, files in parallel); a second run with `-j 24` also gave 189 passed, 0 failed, 320 s (Python 3.12.3, bubblewrap 0.9.0, Neovim 0.13.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments on the configuration and on copies of it, a stand-in chat agent, measurements, and code reading where stated |
| **High findings** | **1**: [CMP-7](completion.md#cmp-7), introduced by the fix of CMP-6; every other review-v3 Medium is fixed |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v3 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v3 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- All three Medium findings of review-v3 are fixed (read-only and binary flags, the command-line completion, agent paths), and so are six of the Low ones. The 189 tests include the parallel runner, which cut the run from 42 minutes to about 5.
- Hostile data is handled deliberately in pickers, tree, git features, status line, headers, sessions and chat; modelines, `--cmd` flags, repository names and the first-run paths behaved in every sandbox probe except the one below.
- Spec, lock and installed plugin commits agree (30 of 30); the sandbox keeps test runs away from the account.

**Top risks**
1. **A file or folder name can run a command** through the `getcompletion()` wrapper added for CMP-6: one key after `<F2>` (rename) on a file, or `n` (create) in a folder, whose name holds a `%:s+^+\=...+` expression ([CMP-7](completion.md#cmp-7)).
2. **The hostile-name tests did not catch it**: their three name shapes lack an expansion modifier, so the suite passes with the hole open ([PLAT-4](platform.md#plat-4)).
3. **After the clock goes back (end of summer time, a trip west) new backups are pruned as soon as they are made** until the time catches up ([CORE-20](core.md#core-20)).

Until CMP-7 is fixed, do not rename or create files in the tree, nor type `<C-r>%` or `<C-r><C-a>` after a command, in cloned or unpacked folders you have not looked at.

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 0 | 3 | 5 | 8 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 0 | 1 | 3 | 4 |
| [Completion](completion.md) | 1 | 0 | 1 | 1 | 3 |
| [Telescope](telescope.md) | 0 | 0 | 0 | 3 | 3 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 3 | 3 |
| [Interface](ui.md) | 0 | 0 | 1 | 3 | 4 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 0 | 3 | 3 |
| [Platform](platform.md) | 0 | 0 | 1 | 1 | 2 |
| **Total** | **1** | **0** | **7** | **25** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | — | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ⚠️ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ |
| Completion | ⚠️ | ❌ | ❌ | — | — | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Platform | — | — | ✅ | — | — | — | — | — | ✅ | — | ⚠️ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🔴 | Command line, prompts | Never pass `:` modifiers to `expand()` in the `getcompletion()` wrapper, and give no completion for a shorthand followed by `\=` (tried on a copy: all routes clean, the 8 command-line tests pass) | [CMP-7](completion.md#cmp-7) |
| 2 | 🟡 | Tests | Add the `%:s+^+\=system(...)+` shape to `SHAPES` and a test for each route of CMP-7; then a test with each other fix | [PLAT-4](platform.md#plat-4) |
| 3 | 🟡 | Backups | Name backups with UTC, or never prune the backup just made | [CORE-20](core.md#core-20) |
| 4 | 🟡 | Startup | Raise an error, not `os.exit(1)`, when the clone of lazy.nvim fails | [CORE-23](core.md#core-23) |
| 5 | 🟡 | Small fixes | `:help!`; go-to-definition replacing the quickfix list; Python `__` snippet colon; dead dashboard option | [CORE-22](core.md#core-22), [LSP-12](lsp.md#lsp-12), [CMP-8](completion.md#cmp-8), [UI-8](ui.md#ui-8) |
| 6 | 🔵 | Optional | `core.fsmonitor=false` for git run by plugins; `<CR>` in the buffer-commits picker overwrites changes | [UI-9](ui.md#ui-9), [TEL-13](telescope.md#tel-13) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v3 | 31 |
| Fixed | 9 |
| Still listed (20 `CONFIRMED`, 2 `UPGRADED`) | 22 |
| `NEW` in this review | 11 |
| Total listed here | 33 |

**Fixed:** CORE-16, CORE-17, CORE-18, CORE-19, CMP-6, LSP-11, TEL-11, SES-7, PLAT-9.

**Severity changes**

| ID | Change | Reason |
|---|---|---|
| [CORE-20](core.md#core-20) | 🔵 → 🟡 | Measured now: with the clock set back, none of the four new backups was kept |
| [PLAT-4](platform.md#plat-4) | 🔵 → 🟡 | The suite passed while CMP-7 was open: its name shapes lack an expansion modifier |

**Downgraded:** none. **Partially refuted:** none of a finding; the large-file figures of [SYN-1](syntax.md#syn-1) from review-v2 (3.0 s, 680 MB) were not reproduced (0.5 s and 196 MB for a 14 MB file), so the finding stays Info with the new numbers.

**New findings:** [CMP-7](completion.md#cmp-7), [CMP-8](completion.md#cmp-8), [CORE-22](core.md#core-22), [CORE-23](core.md#core-23), [CORE-24](core.md#core-24), [LSP-12](lsp.md#lsp-12), [LSP-13](lsp.md#lsp-13), [TEL-13](telescope.md#tel-13), [TREE-5](file-tree.md#tree-5), [UI-8](ui.md#ui-8), [UI-9](ui.md#ui-9). CMP-7 comes from the fix of CMP-6; the others were present before and were missed.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite; again with `-j 24` | 189 passed, 0 failed, 319 s; 189 passed, 0 failed, 320 s |
| `getcompletion()` with `%:s+^+\=system(...)+` in the middle of a path or after `#`: stock Neovim and this configuration | stock: nothing; configuration: command ran |
| Tree rename (`<F2>`) on such a file, create (`n`) in such a folder, `:grep ` plus `<C-r>%`, `<C-r><C-a>`, the name typed by hand | command ran after one more key |
| Accepting the name from the completion menu; stock rename prompt; rename prompt without the wrapper | nothing ran |
| Candidate fix for CMP-7 on a copy: the routes above, and `tests/test_hostile_cmdline.py` with the copy | nothing ran; 8 of 8 pass |
| Typed `$PWD/`, globs (`*/`, `**/`), `:gs`, `<cfile>`, `<amatch>`, `vert sb`, `TOhtml`, unnamed buffer, 13 forms in a backtick folder | nothing ran |
| `:e %:p:h/` with the wrapper removed (control) | backticks ran |
| `nvim -d` with two and three files, `-o`, `-p`, `-R` with `:next` / `:bn` / `:q` / `:qa` | as stock (except wrapping, a config choice); file kept |
| `--cmd "set nofixeol ignorecase nohlsearch list mouse="` | the config undoes them; stock keeps them ([CORE-24](core.md#core-24)) |
| Five saves with `TZ=UTC-9`, four more with `TZ=UTC0` | five old backups kept; none of the four new ones |
| 254-byte file name inside three 180-byte folders; `-R` file | backups `v0`..`v3` kept, no `E510`; file kept |
| Secret file names against `backupskip` | `.env`, `x.key` not copied; `.git-credentials`, `.pgpass`, `id_ecdsa`, `id_dsa`, `store.jks`, `secrets.yaml`, `.htpasswd`, `kubeconfig` copied |
| `:help!` with the cursor on a function name | stock: `api.txt`; configuration: `change.txt` at `*!*` in a new tab |
| First start with no network, lazy.nvim folder missing | "Press any key to exit", status 1; with `error(...)` in a copy the core settings load |
| All snippets of this config expanded | only the Python `__` snippet is invalid |
| Names with the `%:s+...` shape: pickers, tree, git status, file browser, recent files, session restore, save | nothing ran (live grep needs a real `rg`: not run) |
| Agent sanitizer with 26 paths and several forms | no terminal, no marker |
| Go-to-definition after a quickfix list was set | list replaced; highlight autocmds 5 → 0 after detaching a second client |
| YAML picker: empty key, block key, two-line key, flow mapping, half-typed | picker opened, no error |
| `<CR>` in the buffer-commits picker with an uncommitted line | the line was lost, no message |
| Project picker, 61,260 folders | 2.15 s first, 0.10 s second |
| `:!true` on the dashboard; folder and file named with `%:s+...` in a repository (dashboard, open, `Gitsigns diffthis` / `show`, terminal) | dashboard stayed shown, no error; nothing ran |
| Repository with `core.fsmonitor` set, opening a file; opening only the dashboard | command ran for a file (from gitsigns' `ls-files`); not for the dashboard |
| Tree open: `:bd`, `:close` of the last file window | Neovim exits; modified buffer saved (autowriteall) |
| 14 MB Lua file in the terminal UI | ready in 0.5 s, 196 MB (small file 45 MB) |
| Custom queries load; modelines with odd `ft=` | no error; nothing ran |
| Plugin pins through lazy; installed commits against the lock | 28 of 30 pinned; all 30 match |
| Cheat sheet keys against live mappings | global keys exist; the rest are buffer-local |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat were not exercised. Whether the real chat adapter forwards agent-supplied paths in the ways the stand-in did is unproven.
- **Live grep and the TODO search** were not run: `rg` on this machine is a shell function, not a program.
- **Third-party plugins** were read only along the paths named here. Of what a hostile repository-local git configuration could do, only `core.fsmonitor` was run ([UI-9](ui.md#ui-9)); other settings (filters, hooks, `gpg.program`) were not.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview rendering, `font_setup.ps1`, the cheat sheet generator, the `friendly-snippets` collection.
- **Not inspected:** the real account's state and data folders; the working tree holds many uncommitted changes, reviewed as they are.
- **Mutation check of the tests** done for review-v2 was not repeated.
- **Recommendations:** only the fix of CMP-7 was tried (in a copy, in the sandbox); the other fixes are untested.
- **Timings** are for relative comparison only; the machine was also running other work.
