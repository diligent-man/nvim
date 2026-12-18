# Feature: Platform, config, deployment and tests

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lazy-lock.json`, pinning, `.gitignore`, `.luarc.json`, `README.md`, `misc/**` (production files), `scripts/`, and `tests/` (judged under category 11) |
| **Assumptions** | The repository is meant to set up a new machine. The sandbox is meant to keep test runs away from the real account. |

### End-to-end flow
```text
clone ─► nvim ─► bootstrap lazy.nvim ─► install at lazy-lock.json commits ─► servers, parsers
python3 tests/run.py ─► one tests/sandbox.sh (bwrap) per file, in parallel ─► real nvim TUI per test
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-4](#plat-4) | 🟡 | 11 | The suite missed [CMP-7](completion.md#cmp-7): its name shapes lack an `expand()` modifier, and there is no CI | UPGRADED (was Info) |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| PLAT-9 suite takes 40 minutes, serial | 🟡 Low | **Fixed** | `tests/run.py:65-93` runs the files in a thread pool, one sandbox each, `-j N` defaulting to the CPU count. Own runs: 189 passed, 0 failed, 319 s (12 CPUs); and 189 passed, 0 failed, 320 s with `-j 24`, double the CPUs, so a load of twice the machine did not make a test fail. The slowest file (`test_hostile_jobs.py`, 10 tests) bounds the wall time. The runner has its own tests (`tests/test_runner.py`, 5 pass). The old `test_hostile_names.py` is split into `test_hostile_*.py`. |
| PLAT-2 pins only by lock | 🔵 Info | CONFIRMED, narrower | See [PLAT-2](#plat-2). |
| PLAT-4 no CI, gaps | 🔵 Info | UPGRADED to 🟡 Low | See [PLAT-4](#plat-4). The gaps v3 listed are now covered: `test_flags.py` (CORE-16), `test_backups.py` (CORE-17, CORE-18), `test_completion.py` and `test_hostile_cmdline.py` (CMP-6), `test_hostile_agent.py` (SES-7), `test_telescope.py` (TEL-11). |

---

## Findings

<a id="plat-4"></a>
### 🟡 PLAT-4 — The suite missed CMP-7: its name shapes lack an `expand()` modifier, and there is no CI
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | UPGRADED (was Info, "Tests exist, but no CI and some gaps") |
| **Location** | `tests/hostile.py:15-19` (`SHAPES`); `tests/` |

**Evidence** `SHAPES` holds three hostile names: backticks, `|!` and `$(...)`. All 189 tests pass, yet [CMP-7](completion.md#cmp-7) (High) runs a command from a name of a fourth shape, `%:s+^+\=system(...)+`, through the very protection which `tests/test_hostile_cmdline.py` and `test_hostile_prompts.py` exist to check. The protection was added for CMP-6, and the test suite which shipped with it did not notice what it let through. Other behaviours found in this review have no test either: `:help!` ([CORE-22](core.md#core-22)), the first start with no network ([CORE-23](core.md#core-23)), the backup order across time zones ([CORE-20](core.md#core-20)), `<CR>` in the buffer-commits picker ([TEL-13](telescope.md#tel-13)), go-to-definition replacing the quickfix list ([LSP-12](lsp.md#lsp-12)). No CI configuration exists in the repository. `tests/run.py` has no time limit per file: a hung file holds the run until <C-c> (the driver has its own time limits for start and waits).

**Problem** The hostile-name tests check the shapes they list, not the set of ways Neovim expands a file name (`%`, `#`, `<cfile>`, modifiers with `:s`, `\=`).

**Impact** A protection can pass its tests while still being open to a neighbouring shape, as happened here. The suite also depends on someone running it.

**Recommendation**
1. Add the shape `%:s+^+\=system('id>{}')+` to `SHAPES` and a test for each route of [CMP-7](completion.md#cmp-7) (tree rename and create, `:grep ` plus `<C-r><C-a>`, typed text mid-line). It must fail before the fix and pass after.
2. Add a test with each other fix of this review; run the suite before committing (about 5 minutes now).
3. Optionally a CI job (needs `bwrap` and the installed plugins, so a self-hosted runner), or a git pre-push hook.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED (narrower than in v3) |
| **Location** | `lua/plugins/colorscheme.lua`; `lua/utils/PluginManager.lua:44-58`; `lazy-lock.json` |

**Evidence** Listed every plugin through `require("lazy").plugins()` in the sandbox: 28 of 30 have `pin = true`; only `dracula-pro.nvim` (the color scheme) and `lazy.nvim` do not. 13 have a `commit`, 11 have a `version`, and the other six (`dracula-pro.nvim`, `lazy.nvim`, `friendly-snippets`, `lualine-time`, `nvim-treesitter`, `plenary.nvim`) rely on `pin` plus the lock file, or on nothing for the first two. `git rev-parse HEAD` of each of the 30 installed plugins equals `lazy-lock.json`: no difference, none missing, none extra. The lock file has one uncommitted change: `telescope.nvim` moved to a newer commit, which is the one installed.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch (`PluginManager.lua:50`), not at its locked commit; on a new machine the pinless plugins come from the lock file only.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update; commit the `telescope.nvim` bump together with its test run.

---

## Checked, no issue found
- Both full runs pass completely; the sandbox has no network, an empty `HOME`, `/tmp`, `/run` and `/var`, a cleared environment and read-only mounts of the repository and tools. `git status` was identical before and after the runs.
- `tests/run.py`: a file which crashes, is killed, vanishes before its summary line or is not found makes the exit status 1 and is named in the last line (`test_runner.py`, 5 tests); `-j 0` falls back to the CPU count; <C-c> kills the running sandboxes.
- `drive.py` refuses to start outside the sandbox.
- `README.md` lists the tools, environment variables and first-run steps the code uses.
- Cheat sheet (`misc/cheat_sheet/generate.py`): the rows of this config were compared with the running editor. The global keys exist; the rest are buffer-local (LSP, tree, pickers) and the picker keys match `lua/plugins/telescope/keymap/telescope.lua`. The tables are written by hand, as its header says, so they can drift. The script only writes beside itself and runs `pdftoppm` with an argument list.
- `misc/font_setup/win/font_setup.ps1` restores the PowerShell Gallery policy in `finally` (read only; not run). Its `Readme.txt` step 1 compares `RemoteSigned` to `chmod 777`, which it is not, and asks for it machine-wide; documentation only. The rockspecs list no dependency that the config needs.
- `scripts/install_jdtls.sh`: reviewed in [LSP](lsp.md); unchanged findings there.
