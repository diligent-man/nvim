# Feature: Platform, config, deployment and tests

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lazy-lock.json`, pinning, `.gitignore`, `.luarc.json`, `README.md`, `misc/**` (production files), `scripts/`, and `tests/` (judged under category 11) |
| **Assumptions** | The repository is meant to set up a new machine. The sandbox is meant to keep test runs away from the real account. Not enabling the `tests/pre-push` hook in this clone is the owner's choice. |

### End-to-end flow
```text
clone ─► nvim ─► bootstrap lazy.nvim ─► install at lazy-lock.json commits ─► servers, parsers
python3 tests/run.py ─► tests/sandbox.sh (bwrap) per file or shard, in parallel ─► real nvim TUI per test
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-4](#plat-4) | 🔵 | 11 | The suite has no test for typing in a plain-text file ([CORE-30](core.md#core-30)), and there is no CI | DOWNGRADED (from Low) |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| PLAT-4 test gaps, no CI | 🟡 Low | **DOWNGRADED** to Info | The four gaps of review-v7 now have tests (`test_indent.py` 9 tests, `test_core.py:570`, `:592`, `:612`, `:623`) and each one fails when its fix is taken out (mutants below). One gap is left, see [PLAT-4](#plat-4). |
| PLAT-10 cheat sheet row | 🟡 Low | **Fixed** | `generate.py` was run and the files rebuilt (dated 2026-12-18 08:14). `pdftotext` of the PDF has no "Jump between fields" line (0 hits); the snippet card says `<C-j>` / `<C-k>` and the sources line names `telescope.nvim 1e1bab7`, the commit in the lock. Of 174 keys of 14 cards checked against `maparg` in a running session, 164 were found; the other ten are defaults which `maparg` does not list (`<C-j>`, `<C-o>`, `<C-i>`, which-key `<BS>`) or are not keys (`:H topic`, `:Gitsigns`, the Telescope `j`/`k`/`gg` which are Telescope buffer keys, which-key `<C-j>` which is in its own buffer). No wrong claim found. |
| PLAT-2 pins only by lock | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="plat-4"></a>
### 🔵 PLAT-4 — The suite has no test for typing in a plain-text file, and there is no CI
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 11 Testing |
| **Status** | DOWNGRADED (from Low: the Medium and the three Low defects it was about are fixed and tested) |
| **Location** | `tests/`; `tests/test_indent.py` |

**Evidence** Baseline: 393 passed, 0 failed (see README). Mutation checks, each on a copy of the repository in the sandbox, one test file run:

| Change (a fix taken out) | Result |
|---|---|
| `TermOpen` guard replaced by `if true` ([CORE-27](core.md)) | `test_core` 35 passed, 1 failed (`test_restoring_a_session_with_a_terminal_...`) |
| space removed from `":vs "` and `":sp "` ([CORE-28](core.md)) | `test_core`: 1 failed (`test_the_split_keys_for_a_new_file_...`) |
| `o.autoindent = false` put back ([CORE-26](core.md)) | `test_core`: 1 failed (`test_changing_or_breaking_an_indented_line_...`) |
| `"lua"`, `"markdown"` taken out of `INDENT_DISABLED` ([SYN-3](syntax.md)) | `test_indent`: 2 failed (`test_unfinished_lua`, `test_markdown_keeps_indentation`) |
| `indent/markdown.lua` deleted | `test_indent`: 1 failed (`test_markdown_keeps_indentation`) |

No test types prose or a settings file in a buffer without an indent script and compares the result with stock, which is how [CORE-30](core.md#core-30) went unseen. No CI configuration exists, so the suite runs only when someone runs it (the unused pre-push hook is the owner's choice).

**Problem** The suite is strong on hostile names and on the routes of earlier findings; typing is covered for twelve filetypes but not for `text`, `gitcommit`, `toml`, `conf`.

**Impact** A change of `smartindent` or `cinwords` would not be noticed by the suite.

**Recommendation**
1. With the fix of CORE-30, add a typing test for `f.txt` and `COMMIT_EDITMSG`; it must fail before the fix.
2. Optionally a CI job on a self-hosted runner (needs `bwrap` and the installed plugins).

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/colorscheme.lua`; `lua/utils/PluginManager.lua`; `lazy-lock.json` |

**Evidence** `require("lazy").plugins()` in the sandbox: 30 plugins, 28 with `pin = true`; `dracula-pro.nvim` and `lazy.nvim` have none. The checked-out commit of each of the 30 equals `lazy-lock.json`, and no installed plugin is missing from the lock. The lock file has one uncommitted change (`telescope.nvim` moved to `1e1bab7`, which is the installed commit and the one named in `telescope/setup.lua`).

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update; commit the `telescope.nvim` change together with its test run.

---

## Checked, no issue found
- The sandbox (`tests/sandbox.sh`): empty `HOME` on tmpfs, empty `/run` and `/var`, no network, cleared environment, repository and tools mounted read-only. Every experiment of this review ran in it; No production file or test was changed.
- `tests/run.py` shards the hostile-name files and reports a crashed, killed or timed-out file as a failure (`test_runner.py`, 8 tests). `drive.py` refuses to start outside the sandbox.
- `README.md` (102 lines): requirements, environment variables, tests and the session warning match the code. It does not mention indentation; nothing in it is wrong.
- The cheat sheet generator writes only beside itself and runs `pdftoppm` with an argument list (read; not run: `reportlab` is not installed in the sandbox).
- `misc/font_setup/win/font_setup.ps1` was read only; it puts the PSGallery policy back after the install. Its `Readme.txt` compares `RemoteSigned` to `chmod 777`, which it is not; documentation only.
- `misc/*.rockspec` list no dependencies; `misc/nvim_note.txt` is notes.
- `scripts/install_jdtls.sh`: judged in [LSP](lsp.md).
- `.gitignore` ignores `graphify-out/` and `.idea/`; the working tree stages their deletion from the index (not a defect of the code).
