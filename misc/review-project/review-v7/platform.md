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
| [PLAT-4](#plat-4) | 🟡 | 11 | The suite passes while a Medium and three Low behaviour defects are open, and there is no CI | CONFIRMED |
| [PLAT-10](#plat-10) | 🟡 | 9 | The built cheat sheet still says `<Tab>` / `<S-Tab>` jump between snippet fields | CONFIRMED |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| PLAT-4 test gaps, no CI | 🟡 Low | CONFIRMED, narrower | All five gaps listed in review-v6 now have tests; new gaps, see [PLAT-4](#plat-4). |
| PLAT-10 cheat sheet row | 🟡 Low | CONFIRMED, partly fixed | The row is gone from `generate.py`; the PDF and PNGs were not rebuilt. |
| PLAT-2 pins only by lock | 🔵 Info | CONFIRMED | See [PLAT-2](#plat-2). |

---

## Findings

<a id="plat-4"></a>
### 🟡 PLAT-4 — The suite passes while a Medium and three Low behaviour defects are open, and there is no CI
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | CONFIRMED |
| **Location** | `tests/`; `tests/test_core.py:460` |

**Evidence** Baseline: 380 passed, 0 failed. Open and unseen:

| Defect | Why no test sees it |
|---|---|
| [SYN-3](syntax.md#syn-3) | Indentation is tested when moving lines, not when typing an unfinished block. |
| [CORE-26](core.md#core-26) | No test changes an indented line in a plain file. |
| [CORE-27](core.md#core-27) | No test restores a session which holds a terminal window and then checks the mode. |
| [CORE-28](core.md#core-28) | No test types a name after `<leader>wvS` or `<leader>wsP`. |

No CI configuration exists, so the suite runs only when someone runs it.

**Problem** The suite is strong on hostile names and on the routes of earlier findings, and thin on ordinary editing.

**Impact** Everyday behaviour can break with every test passing.

**Recommendation**
1. Add a test with each fix of this review; each must fail before the fix.
2. Optionally add a CI job on a self-hosted runner.

<a id="plat-10"></a>
### 🟡 PLAT-10 — The built cheat sheet still says `<Tab>` / `<S-Tab>` jump between snippet fields
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design (documentation) |
| **Status** | CONFIRMED (partly fixed) |
| **Location** | `misc/cheat_sheet/nvim_cheatsheet.pdf` and the PNG pages beside it |

**Evidence** The text of the committed PDF still has the line `Tab  Shift+Tab  Jump between fields`; the files are dated before the change to `generate.py`. review-v6 showed that the keys do not jump here (LuaSnip uses `<C-j>` / `<C-k>`). The list of sources in the sheet also names an older `telescope.nvim` commit than the lock file.

**Problem** The source was corrected, the documents which are read were not.

**Impact** A reader presses keys which do nothing, or which accept a completion.

**Recommendation**
1. Run `generate.py` again (it needs `reportlab`) and commit the PDF and PNGs.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/colorscheme.lua`; `lua/utils/PluginManager.lua`; `lazy-lock.json` |

**Evidence** Listed through `require("lazy").plugins()` in the sandbox: 28 of 30 plugins have `pin = true`; `dracula-pro.nvim` and `lazy.nvim` do not. The checked-out commit of each of the 30 equals `lazy-lock.json`. The lock file has one uncommitted change: `telescope.nvim` moved to `1e1bab7`, which is the one installed and the one named in its setup.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update; commit the `telescope.nvim` change together with its test run.

---

## Checked, no issue found
- The baseline run passes completely; the sandbox has no network, an empty home and temporary folders, a cleared environment and read-only mounts of the repository and tools.
- `tests/run.py` shards the hostile-name files and reports a crashed, killed or timed-out file as a failure (`test_runner.py`).
- `README.md` was rewritten; its statements about requirements, tests and the session warning match the code, and the warning was seen on screen in five cases (see [sessions and chat](sessions-and-chat.md)).
- Cheat sheet generator: writes only beside itself and runs `pdftoppm` with an argument list (read, not run: `reportlab` is not installed in the sandbox).
- `misc/font_setup/win/font_setup.ps1` was read only; its change puts the PSGallery policy back after the install. Its `Readme.txt` compares `RemoteSigned` to `chmod 777`, which it is not; documentation only.
- `scripts/install_jdtls.sh`: judged in [LSP](lsp.md).
