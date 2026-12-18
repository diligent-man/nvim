# Project review v8: Neovim configuration

Date: 2026-12-18 · Reviewed: branch `fix/review-v1`, commit `5e949ce` plus the uncommitted working tree · Previous reviews: [review-v7](../review-v7/README.md), [review-v6](../review-v6/README.md), [review-v5](../review-v5/README.md), [review-v4](../review-v4/README.md), [review-v3](../review-v3/README.md), [review-v2](../review-v2/README.md), [review-v1](../review-v1/README.md)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins), one Bash installer, one Python generator; test harness in Python and bwrap |
| **Scope** | 108 Lua files (about 8,900 lines including `init.lua` and `indent/markdown.lua`), `scripts/install_jdtls.sh` (214 lines), 3 query files (118 lines), `misc/cheat_sheet/generate.py` (539 lines), README and config files; `tests/` (34 files, 5,925 lines of Python) under Testing |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | `python3 tests/run.py -t 1500`: **393 passed, 0 failed**, 902 s wall time (Python 3.12.3, bubblewrap 0.9.0). review-v7 had 380; the 13 new ones are the indentation, terminal, split-key and `autoindent` tests |
| **Verification** | Real Neovim sessions in `tests/sandbox.sh` (keys typed into a pseudo terminal), comparison with `nvim --clean` at the same width, a stand-in chat agent, five mutation runs, measurements, and code reading where stated |
| **Findings above Info** | 0 High, 0 Medium, 1 Low |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior or trade-off worth knowing

**Status** `NEW` not in review-v7 · `CONFIRMED` still present · `UPGRADED` / `DOWNGRADED` severity changed · `PARTIALLY REFUTED` part of the earlier claim disproved. Findings of review-v7 that are fixed are listed as **Fixed** in each file's re-verification table and are not counted.

## 2. Overall Verdict

**Strengths**
- All five fixable findings of review-v7 are fixed, each run again with real keys: the wrong indentation while typing (SYN-3, Medium), `cc` losing indentation, the insert mode after restoring a session, the two split keys, and the stale cheat sheet. Each fix is covered by a test which fails when the fix is taken out.
- Ordinary editing now equals stock Neovim in 20 file types: `o`, `O`, `cc`, `==`, `>>`, `gg=G`, paste, undo and typing unfinished blocks (the one family of differences is [CORE-30](core.md#core-30)). The new Markdown indent script keeps list and fence indentation, which stock Neovim strips.
- No route was found which runs a file, folder, branch, session, modeline or agent-supplied name as code; names with backticks, `;` and `$(...)` created no marker through command-line completion, the tree, Telescope, the clangd command, the agent's paths or git pickers.
- All 393 tests pass; the lock and the installed plugin commits agree (30 of 30).

**Top risks** (none is a security hole)
1. **`smartindent` in files without an indent script** (text, commit messages, TOML, conf): a line starting with `if`, `for`, `do` indents the next one, and `#` lines go to column 0 ([CORE-30](core.md#core-30)). The option is the owner's choice; the finding is the effect it has.
2. **Git runs a repository's own `core.fsmonitor`** when a file in it is opened ([UI-9](ui.md#ui-9)): git's trust model; an environment override stops it.
3. **`<CR>` in the commit pickers checks out without asking** ([TEL-13](telescope.md#tel-13)): Telescope's default; uncommitted lines of the file are lost.

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 0 | 0 | 1 | 8 | 9 |
| [Utilities](utilities.md) | 0 | 0 | 0 | 2 | 2 |
| [LSP](lsp.md) | 0 | 0 | 0 | 3 | 3 |
| [Completion](completion.md) | 0 | 0 | 0 | 0 | 0 |
| [Telescope](telescope.md) | 0 | 0 | 0 | 3 | 3 |
| [File tree](file-tree.md) | 0 | 0 | 0 | 3 | 3 |
| [Interface](ui.md) | 0 | 0 | 0 | 3 | 3 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 3 | 3 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 0 | 5 | 5 |
| [Platform](platform.md) | 0 | 0 | 0 | 2 | 2 |
| **Total** | **0** | **0** | **1** | **32** | **33** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency & idempotency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

The matrix follows the findings; Info items do not mark a cell.

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ⚠️ | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| Utilities | ✅ | — | ✅ | — | — | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ |
| LSP | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Completion | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Telescope | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| File tree | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Interface | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Sessions, chat | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Platform | — | — | ✅ | — | — | — | — | — | ✅ | — | ✅ | ✅ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🟡 | Core | Drop `smartindent` (or keep it for `ps1` only); the option is yours to decide. Tried in a running session with `nosmartindent`: typing matched stock | [CORE-30](core.md#core-30) |
| 2 | 🔵 | Tests | With that fix, a typing test for `f.txt` and `COMMIT_EDITMSG` | [PLAT-4](platform.md#plat-4) |
| 3 | 🔵 | Optional | `core.fsmonitor=false` for git run by plugins; change `<CR>` in the commit pickers; drop `h,l` from `whichwrap` | [UI-9](ui.md#ui-9), [TEL-13](telescope.md#tel-13), [CORE-31](core.md#core-31) |
| 4 | 🔵 | Housekeeping | Commit the `telescope.nvim` lock change with its test run | [PLAT-2](platform.md#plat-2) |

## 6. Comparison with the previous review

| | Count |
|---|---|
| Findings in review-v7 | 33 |
| Fixed | 5 |
| Still listed | 28 (27 `CONFIRMED`, 1 `DOWNGRADED`) |
| `NEW` in this review | 5 |
| Total listed here | 33 |

**Fixed:** SYN-3 (Medium); CORE-26, CORE-27, CORE-28, PLAT-10 (Low).

**Severity changes:** [PLAT-4](platform.md#plat-4) Low to Info: the defects it listed are fixed and tested; one gap remains.

**Status changes:** [TREE-5](file-tree.md#tree-5) was `PARTIALLY REFUTED` in review-v7 and is `CONFIRMED` now (the earlier refutation of `:bd` stands: `:bd` does not quit).

**New:** [CORE-30](core.md#core-30) (Low; present before, made visible by the fixes), [CORE-31](core.md#core-31), [CORE-32](core.md#core-32), [SYN-4](syntax.md#syn-4), [UTIL-5](utilities.md#util-5). Only CORE-31 and UTIL-5 are older code that was missed; CORE-32 and SYN-4 come from the new fixes.

## 7. Experiments Run (temporary, since deleted)

Payloads only wrote marker files, inside the sandbox.

| Experiment | Result |
|---|---|
| Full test suite | 393 passed, 0 failed, 902 s |
| Typing unfinished blocks in 20 file types, this configuration against `nvim --clean` (width 4), pairs and menu off | equal except plain-text-like files ([CORE-30](core.md#core-30)) |
| The same in 11 languages with autopairs and the menu on | indentation of typed lines right |
| `o`, `O`, `cc`, `>>`, `==`, `gg=G`, paste, undo, yank-paste in 20 file types, against stock | equal; Markdown `=` keeps indentation, stock strips it |
| Bracketed paste and undo in Python, Lua, text, Markdown | equal to stock |
| `smartindent` off in a running session, plain text and `gitcommit` | equal to stock ([CORE-30](core.md#core-30)) |
| `<A-j>`, `<A-k>` in normal, insert, visual mode, with `u`, on a Python file, text and a fold | cursor and text right; one `u` restores ([CORE-29](core.md#core-29)) |
| Session with a terminal window, restore, `dd`; new `:terminal`; `:e term://bash`; terminal in a hidden buffer through `nvim_buf_call` | normal mode after restore; `t` for the two new ones; `i` in the third ([CORE-32](core.md#core-32)) |
| `<leader>wvS` / `<leader>wsP` and a name | opened, no `E492` |
| `5x`-type counts at the end of a line with `whichwrap` | differs from stock ([CORE-31](core.md#core-31)) |
| `^H` in insert mode | does nothing here, deletes in stock ([CORE-15](core.md#core-15)) |
| Secret file names saved; backup folder mode | some copied; `0755` ([CORE-13](core.md#core-13)) |
| `--cmd "set nofixeol ignorecase nohlsearch list mouse="` | undone by the config ([CORE-24](core.md#core-24)) |
| Command-line `<Tab>` in a folder of near-equal names, against stock | same order |
| Hostile folder and file names through completion, the tree, Telescope, the clangd command | no marker |
| `<leader>fgb` `<CR>`; `<leader>fgc` `<C-j>` `<CR>` | uncommitted line lost; detached HEAD ([TEL-13](telescope.md#tel-13)) |
| `:qa` while a stand-in agent's edit waits for permission | existing file rewritten with a final newline ([SES-11](sessions-and-chat.md#ses-11)) |
| Session saved in `a%b`, `<leader>pS` and `1` | error, folder unchanged ([SES-9](sessions-and-chat.md#ses-9)) |
| `:close`, `:q`, `:bd` on the last file window beside the tree | the first two quit; `:bd` does not ([TREE-5](file-tree.md#tree-5)) |
| Repository with `core.fsmonitor`: dashboard, a file opened, a file opened with the `GIT_CONFIG_*` override | no marker; marker; no marker ([UI-9](ui.md#ui-9)) |
| Project picker, 20,000 folders | 0.20 s first call, 0.01 s second ([TEL-2](telescope.md#tel-2)) |
| 13 MB Lua file | peak 713 MB (small file 42 MB) ([SYN-1](syntax.md#syn-1)) |
| Cheat sheet: 174 keys of 14 cards against `maparg`; text of the PDF | no wrong claim; "Jump between fields" gone |
| `partial(f, nil, "x")` | later arguments dropped ([UTIL-5](utilities.md#util-5)) |
| Five mutants: guard of `TermOpen`, split-key spaces, `autoindent = false`, Lua and Markdown back in treesitter indent, `indent/markdown.lua` deleted | each made its test fail ([PLAT-4](platform.md#plat-4)) |
| Installed plugin commits against the lock | all 30 match |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions. The project picker's scan depth of 20, the unused pre-push hook and the option values (`smartindent` and the rest) are taken as the owner's decisions; [CORE-30](core.md#core-30), [CORE-31](core.md#core-31) and [CORE-15](core.md#core-15) report only their effects.
- **One machine, one version:** Linux, Neovim 0.13.0. Windows, macOS and older versions were not run.
- **No network:** plugin, server and parser installs, the jdtls download and a live chat with the real adapter were not exercised. Only the parsers installed here were tested (no CSS, JavaScript, TOML, SQL, Go parser): those languages were checked with Neovim's own indent scripts, which is what the config uses for them.
- **Real `rg`** is not installed as a program on this machine; the searches were run with a stand-in.
- **jdtls** could not start in the sandbox (its wrapper in `~/.local/bin` points into `~/App`, which the sandbox does not mount), so Java was only typed with the indent script, not with the server. Whether jdtls runs Gradle build scripts of an untrusted project, and whether the chat adapter applies `.claude/settings.local.json`, were not verified.
- **Third-party plugins** were read only along the paths named here.
- **Not run:** copying, moving, permanent delete and bulk operations of the tree, markview rendering, `font_setup.ps1`, the cheat sheet generator (`reportlab` missing), the `friendly-snippets` collection, the real IDEs behind the dashboard key.
- **Typing tests** were made with keys sent to a pseudo terminal in a fixed rhythm; key timing of a real keyboard was not reproduced.
- **Not inspected:** the real account's state and data folders. The working tree holds uncommitted changes (including staged deletions of `graphify-out/` and `.idea/`), reviewed as they are.
- **Fixes:** [CORE-30](core.md#core-30) was tried only as a running-session option change, not as a file change.
- **Timings and memory figures** are for relative comparison only.
