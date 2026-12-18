# Project review v7: Neovim configuration

Date: 2026-12-18 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v6](../review-v6/README.md), [review-v5](../review-v5/README.md), [review-v4](../review-v4/README.md), [review-v3](../review-v3/README.md), [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 107 Lua files (8,900 lines including `init.lua`) and 6 Bash / query / Python / PowerShell files (894 lines), plus README, lock and config files; `tests/` (33 files, 30 of them Python with 5,732 lines) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 -B tests/run.py`: **380 passed, 0 failed**, 894 s (12 CPUs; Python 3.12.3, bubblewrap 0.9.0) |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh`, temporary experiments on the configuration and on a copy of it, comparison with `nvim --clean`, a stand-in chat agent and `rg`, measurements, and code reading where stated |
| **Findings above Info** | 0 High, 1 Medium, 5 Low |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v6 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v6 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- All three Medium findings of review-v6 (the wrong completion item, and two commands which ran code from a file's name) are fixed, and so are the hidden session warning and the line-move error. Each was run again.
- No route was found in this review which runs a file, folder, branch, session, modeline or agent-supplied name as code.
- All 380 tests pass; the lock and installed plugin commits agree (30 of 30).

**Top risks** (all in ordinary editing, none is a security hole)
1. **Wrong indentation while typing** in Lua, CMake and Markdown: unfinished blocks and list items drop to column 0 ([SYN-3](syntax.md#syn-3)). A one-line change fixes most of it.
2. **Insert mode after restoring a session** with a terminal window: normal-mode keys are typed into the file and saved on quit ([CORE-27](core.md#core-27)).
3. **`cc` removes a line's indentation** in plain files, because `autoindent` is switched off ([CORE-26](core.md#core-26)).

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 0 | 3 | 6 | 9 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 1 | 1 |
| [LSP](lsp.md) | 0 | 0 | 0 | 3 | 3 |
| [Completion](completion.md) | 0 | 0 | 0 | 0 | 0 |
| [Telescope](telescope.md) | 0 | 0 | 0 | 3 | 3 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 3 | 3 |
| [Interface](ui.md) | 0 | 0 | 0 | 3 | 3 |
| [Syntax](syntax.md) | 0 | 1 | 0 | 2 | 3 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 0 | 5 | 5 |
| [Platform](platform.md) | 0 | 0 | 2 | 1 | 3 |
| **Total** | **0** | **1** | **5** | **27** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell. A ✅ under Testing means no finding of its own, not full coverage (see [PLAT-4](platform.md#plat-4)).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ⚠️ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Syntax | ⚠️ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| Sessions, chat | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Platform | — | — | ✅ | — | — | — | — | — | ⚠️ | — | ⚠️ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🟠 | Syntax | Disable treesitter indentation for Lua, CMake and Markdown (tried on a copy) | [SYN-3](syntax.md#syn-3) |
| 2 | 🟡 | Core | No `startinsert` while a session loads or for a terminal which is not current (tried on a copy) | [CORE-27](core.md#core-27) |
| 3 | 🟡 | Core | Remove `autoindent = false` | [CORE-26](core.md#core-26) |
| 4 | 🟡 | Small fixes | Add the space to the two split keys; rebuild the cheat sheet | [CORE-28](core.md#core-28), [PLAT-10](platform.md#plat-10) |
| 5 | 🟡 | Tests | A test with each fix | [PLAT-4](platform.md#plat-4) |
| 6 | 🔵 | Optional | `core.fsmonitor=false` for git run by plugins; change `<CR>` in the commit pickers | [UI-9](ui.md#ui-9), [TEL-13](telescope.md#tel-13) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v6 | 33 |
| Fixed | 5 |
| Still listed | 28 (27 `CONFIRMED`, 1 `PARTIALLY REFUTED`) |
| `NEW` in this review | 5 |
| Total listed here | 33 |

**Fixed:** CMP-5, TEL-15, LSP-14 (Medium); SES-10, CORE-25 (Low).

**Severity changes:** none.

**Partially refuted:** [TREE-5](file-tree.md#tree-5): `:bd` on the last listed file does not quit Neovim.

**New:** [SYN-3](syntax.md#syn-3), [CORE-26](core.md#core-26), [CORE-27](core.md#core-27), [CORE-28](core.md#core-28), [CORE-29](core.md#core-29). The first four were present before and missed.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files, inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite; again on a copy with the SYN-3 and CORE-27 fixes | 380 passed, 0 failed, both times |
| Unfinished blocks and list items typed in Lua, CMake, Markdown, C++, stock against this configuration | column 0 where stock indents ([SYN-3](syntax.md#syn-3)) |
| `cc`, `<CR>`, `O`, `gqq` in plain files | `cc` and `<CR>` differ from stock ([CORE-26](core.md#core-26)) |
| Restore a session with a terminal window, then `dd` | letters typed into the file and saved ([CORE-27](core.md#core-27)) |
| `<leader>wvS`, then a file name | `E492` ([CORE-28](core.md#core-28)) |
| `<A-j>` / `<A-k>` with counts, selections, folds and buffer edges | no error; see [CORE-29](core.md#core-29) |
| `<Tab>` after short input in a folder of near-equal names | the expected item each time |
| `<C-t>` in both commit pickers; `:LspClangdSwitchSourceHeader` with clangd; on hostile names | nothing ran |
| `edit` / `diffsplit` with magic off and `cfirst` on hostile names; tar and zip buffers | nothing ran |
| Live grep and TODO search with a stand-in `rg` in hostile folders | ran in the folder, no marker |
| Session warnings read from the screen, five cases | visible |
| `:qa` while a stand-in agent's edit waits for permission | existing file rewritten with a final newline ([SES-11](sessions-and-chat.md#ses-11)) |
| `:close`, `:q`, `:bd` on the last file window beside the tree | `:bd` does not quit ([TREE-5](file-tree.md#tree-5)) |
| Secret file names saved; backup modes | some secrets copied ([CORE-13](core.md#core-13)) |
| `--cmd "set nofixeol ignorecase nohlsearch list mouse="` | the config undoes them ([CORE-24](core.md#core-24)) |
| `<leader>fgb` `<CR>`; `<leader>fgc` `<C-j>` `<CR>` | uncommitted line lost; detached HEAD |
| Project picker, 20,200 folders | 0.36 s first, 0.05 s second |
| Repository with `core.fsmonitor`: dashboard only; a file opened | not run; command ran |
| 13 MB Lua file | peak 645 MB (small file 40 MB) |
| Installed plugin commits against the lock | all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions. The project picker's scan depth of 20 and the unused pre-push hook are taken as the owner's decisions.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat with the real adapter were not exercised.
- **Real `rg`** is not installed as a program on this machine; the searches were run with a stand-in.
- **jdtls and Gradle:** whether opening a file of an untrusted project runs its build scripts was not verified. Whether the chat adapter applies `.claude/settings.local.json` was not verified either.
- **Third-party plugins** were read only along the paths named here.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview rendering, `font_setup.ps1`, the cheat sheet generator (`reportlab` missing), the `friendly-snippets` collection, the real IDEs behind the dashboard key.
- **Not inspected:** the real account's state and data folders. The working tree holds uncommitted changes, reviewed as they are.
- **No mutation checks** were run in this review (review-v6 ran four).
- **Fixes:** only those for SYN-3 and CORE-27 were tried (on a copy, in the sandbox); the other recommendations are untested.
- **Timings and memory figures** are for relative comparison only.
