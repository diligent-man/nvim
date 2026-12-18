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
| [PLAT-4](#plat-4) | 🟡 | 11 | The suite passes while three Medium defects are open, and there is no CI | CONFIRMED |
| [PLAT-10](#plat-10) | 🟡 | 9 | The cheat sheet says `<Tab>` / `<S-Tab>` jump between snippet fields; they do not | NEW |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| PLAT-4 test gaps, no CI | 🟡 Low | CONFIRMED, narrower | The line-break, completion-guard, shell-escaping and pruning gaps are closed; other gaps remain, see [PLAT-4](#plat-4). |
| PLAT-2 pins only by lock | 🔵 Info | CONFIRMED | See [PLAT-2](#plat-2). |

---

## Findings

<a id="plat-4"></a>
### 🟡 PLAT-4 — The suite passes while three Medium defects are open, and there is no CI
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | CONFIRMED |
| **Location** | `tests/`; `tests/test_lsp.py:164-166`; `tests/test_line_breaks_sessions.py:114` |

**Evidence** Baseline: 361 passed, 0 failed. Still open:

| Defect | Why no test sees it |
|---|---|
| [CMP-5](completion.md#cmp-5) | No test completes with `<Tab>` where several names match loosely. |
| [TEL-15](telescope.md#tel-15) | No test opens `git_bcommits_range`. |
| [LSP-14](lsp.md#lsp-14) | The test checks only that the clangd command exists. |
| [SES-10](sessions-and-chat.md#ses-10) | The test looks for the warning's bytes, not for whether it stays on screen. |
| [CORE-25](core.md#core-25) | No test moves a line at the first or last line. |

No CI configuration exists, so the suite runs only when someone runs it.

Mutation check, four protections disabled on copies, each caught: backup ordering (2 tests fail), shell escaping of completed names (5), `core.line_breaks` (8), the session wrapper (7).

**Problem** The hostile-name tests cover the routes they list, and nothing outside this machine runs them.

**Impact** A protection can pass its tests while a neighbouring route is open.

**Recommendation**
1. Add a test with each fix of this review; each must fail before the fix.
2. Optionally add a CI job on a self-hosted runner.

<a id="plat-10"></a>
### 🟡 PLAT-10 — The cheat sheet says `<Tab>` / `<S-Tab>` jump between snippet fields; they do not
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design (documentation) |
| **Status** | NEW |
| **Location** | `misc/cheat_sheet/generate.py:147` |

**Evidence** Sandbox, a LuaSnip snippet with two fields in a Python buffer: `<Tab>` left the cursor in place, so did `<S-Tab>`; `<C-j>` moved to the second field.

**Problem** The row is marked as a default mapping. That default belongs to Neovim's built-in snippets; this configuration expands through LuaSnip (`autocomplete/setup.lua:26`).

**Impact** A reader of the cheat sheet presses keys which do nothing, or accept a completion.

**Recommendation**
1. Delete the row (the row above it lists `<C-j>` / `<C-k>`), then rebuild the PDF and PNGs.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/colorscheme.lua`; `lua/utils/PluginManager.lua`; `lazy-lock.json` |

**Evidence** Listed through `require("lazy").plugins()` in the sandbox: 28 of 30 plugins have `pin = true`; `dracula-pro.nvim` and `lazy.nvim` do not. 13 have a `commit` and 11 a `version`. The checked-out commit of each of the 30 equals `lazy-lock.json`. The lock file has one uncommitted change: `telescope.nvim` moved to a newer commit, which is the one installed.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update; commit the `telescope.nvim` change together with its test run.

---

## Checked, no issue found
- The baseline run passes completely; the sandbox has no network, an empty home and temporary folders, a cleared environment and read-only mounts of the repository and tools.
- `tests/run.py` shards the hostile-name files and reports a crashed, killed or timed-out file as a failure (`test_runner.py`).
- `README.md` describes the sessions behaviour and how to find old session files with a broken line; see [SES-10](sessions-and-chat.md#ses-10) for its "you get a warning".
- Cheat sheet generator: writes only beside itself and runs `pdftoppm` with an argument list (read, not run).
- `misc/font_setup/win/font_setup.ps1` was read only. Its `Readme.txt` compares `RemoteSigned` to `chmod 777`, which it is not; documentation only.
- `scripts/install_jdtls.sh`: judged in [LSP](lsp.md).
