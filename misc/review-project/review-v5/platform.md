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
python3 tests/run.py ─► tests/sandbox.sh (bwrap) per file or shard, in parallel ─► real nvim TUI per test
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-4](#plat-4) | 🟡 | 11 | The suite passes while three High and two Medium defects are open, and there is no CI | CONFIRMED |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| PLAT-4 test gaps, no CI | 🟡 Low | CONFIRMED, narrower | The shapes v4 missed are in `tests/hostile.py`, a pre-push hook and a time limit per file exist; other gaps remain, see [PLAT-4](#plat-4). |
| PLAT-2 pins only by lock | 🔵 Info | CONFIRMED | See [PLAT-2](#plat-2). |

---

## Findings

<a id="plat-4"></a>
### 🟡 PLAT-4 — The suite passes while three High and two Medium defects are open, and there is no CI
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | CONFIRMED |
| **Location** | `tests/hostile.py:15-32` (`ALL_SHAPES`, `LINE_BREAK`); `tests/`; `tests/pre-push` |

**Evidence** Baseline: 322 passed, 0 failed. Still open:

| Defect | Why no test sees it |
|---|---|
| [SES-8](sessions-and-chat.md#ses-8), [TEL-14](telescope.md#tel-14), [TREE-6](file-tree.md#tree-6) (High) | `LINE_BREAK` is used for typed routes only, and its payload needs a backtick. The comment above it says the tree and the pickers list such a name broken, which "has nothing to do with running it": that does not hold. No session test uses it. |
| [CMP-9](completion.md#cmp-9) (Medium) | No test types `%:p:h/` in an unnamed buffer. |
| [CMP-10](completion.md#cmp-10) (Medium) | No test completes a name into a shell command. |
| [CORE-20](core.md#core-20) (Low) | `test_the_backup_just_made_is_never_pruned` makes one save only. |

No CI configuration exists. `tests/pre-push` has to be linked by hand, and this clone has no hook enabled. Its comment says about 5 minutes; the run took 631 s on 12 CPUs.

**Problem** The hostile-name tests cover the shapes and routes they list. The line-break shape was judged irrelevant for the routes where it runs code.

**Impact** A protection can pass its tests while being open to a neighbouring shape or route. The suite also depends on someone running it.

**Recommendation**
1. Add a line-break shape whose payload needs no backtick (for example `x\nlua(io.open)(...)--`), use it for the tree, the pickers and the sessions, and look for the marker after the quit too. Each test must fail before its fix.
2. Add a test with each other fix of this review.
3. Enable the pre-push hook (`ln -s ../../tests/pre-push .git/hooks/pre-push`) and correct its run time; optionally add a CI job on a self-hosted runner.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/colorscheme.lua`; `lua/utils/PluginManager.lua`; `lazy-lock.json` |

**Evidence** Listed through `require("lazy").plugins()` in the sandbox: 28 of 30 plugins have `pin = true`; `dracula-pro.nvim` (the color scheme) and `lazy.nvim` do not. 13 have a `commit` and 11 a `version`; the other six rely on `pin` plus the lock file, or on nothing for those two. `git rev-parse HEAD` of each installed plugin equals `lazy-lock.json`. The lock file has one uncommitted change: `telescope.nvim` moved to a newer commit, which is the one installed.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch, not at its locked commit.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update; commit the `telescope.nvim` change together with its test run.

---

## Checked, no issue found
- The baseline run passes completely; the sandbox has no network, an empty `HOME`, `/tmp`, `/run` and `/var`, a cleared environment and read-only mounts of the repository and tools. `drive.py` refuses to start outside it.
- `tests/run.py`: files which walk the hostile names are split into three sandboxes; a file which crashes, is killed, times out (20 minutes) or ends before its summary line makes the exit status 1 and is named in the last line (`test_runner.py`, 8 tests).
- `README.md` lists the tools, environment variables and first-run steps the code uses.
- `.gitignore` now also ignores `graphify-out/`; the staged removals of `.idea/` and `graphify-out/` match it.
- Cheat sheet (`misc/cheat_sheet/generate.py`): writes only beside itself and runs `pdftoppm` with an argument list. Its tables are written by hand, as its header says, so they can drift.
- `misc/font_setup/win/font_setup.ps1` restores the PowerShell Gallery policy in `finally` (read only; not run). Its `Readme.txt` step 1 compares `RemoteSigned` to `chmod 777`, which it is not, and asks for it machine-wide; documentation only. The rockspecs list no dependency which the config needs.
- `scripts/install_jdtls.sh`: judged in [LSP](lsp.md).
