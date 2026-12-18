# Feature: Platform, config, deployment and tests

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lazy-lock.json`, pinning, `.gitignore`, `.luarc.json`, `README.md`, `misc/**` (production files), `graphify-out/`, and `tests/` |
| **Assumptions** | The repository is meant to set up a new machine. The sandbox is meant to keep test runs away from the real account. |

### End-to-end flow
```text
clone ─► nvim ─► bootstrap lazy.nvim ─► install at lazy-lock.json commits ─► servers, parsers
python3 tests/run.py ─► one tests/sandbox.sh (bwrap) per file, serially ─► real nvim TUI per test
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-9](#plat-9) | 🟡 | 11 | The test suite takes about 40 minutes, run one file after another | NEW |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | CONFIRMED |
| [PLAT-4](#plat-4) | 🔵 | 11 | Tests exist, but no CI and some gaps | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| PLAT-7 untracked module and tests | 🟡 Low | **Fixed** | `lua/utils/keymap.lua` and `tests/` are in the index. |
| PLAT-8 sockets reachable from the sandbox | 🟡 Low | **Fixed** | `tests/sandbox.sh` mounts empty `/tmp`, `/run`, `/var`; `test_no_socket_of_the_session_is_reachable` passes. Own scan: the only visible sockets elsewhere are root-owned and refused the connection. |
| PLAT-5 graph files committed | 🟡 Low | **Fixed** | `git ls-files graphify-out .idea` is empty (removal staged), both ignored. |
| PLAT-2 lock-only pins | 🔵 Info | CONFIRMED | See below. |
| PLAT-4 no CI | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="plat-9"></a>
### 🟡 PLAT-9 — The test suite takes about 40 minutes, run one file after another
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | NEW |
| **Location** | `tests/run.py:51-57`; `tests/drive.py` (`settle`, `send`); `tests/test_hostile_names.py` |

**Evidence** One full run: 148 passed, 0 failed, 41 min 54 s wall time (sandbox experiments of this review ran at the same time, so an idle machine will be faster). review-v2 had 89 tests in 10 min 04 s. Most of the time is in `test_hostile_names.py` (45 tests), which starts a new editor for each route and name shape and waits fixed times.

**Problem** Each start waits a fixed `settle` time and each key a fixed delay, and the test files run serially although each has its own sandbox.

**Impact** A suite this slow tends to be skipped before a commit, which is when the protections of the security overrides must be checked.

**Recommendation**
1. Run the files in parallel in `run.py` (separate sandboxes; not tried).
2. Replace fixed waits with `wait_for` conditions, starting with `test_hostile_names.py`, and split that file.
3. Offer a quick subset for every commit and keep the full run for plugin or Neovim updates.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 12 Operations & build |
| **Status** | CONFIRMED |
| **Location** | `colorscheme.lua`, `friendly_snippets.lua`, `treesitter/setup.lua`, `lualine/init.lua`; `utils/PluginManager.lua:44-54` |

**Evidence** Compared `git rev-parse HEAD` of each of the 30 plugins with `lazy-lock.json`: no difference. `test_third_party_plugins_are_pinned` passes.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update.

<a id="plat-4"></a>
### 🔵 PLAT-4 — Tests exist, but no CI and some gaps
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 11 Testing |
| **Status** | CONFIRMED |
| **Location** | `tests/` |

**Evidence** No CI configuration in the repository. The tests use the plugins and Mason packages installed on the machine.

**Problem** Behaviour of this review's findings is not tested: the command-line flags ([CORE-16](core.md#core-16)), long names and unchanged saves ([CORE-17](core.md#core-17), [CORE-18](core.md#core-18)), a command line that is typed but not submitted ([CMP-6](completion.md#cmp-6)), agent tool calls ([SES-7](sessions-and-chat.md#ses-7)), a YAML entry without a key ([TEL-11](telescope.md#tel-11)).

**Impact** Regressions in the untested paths show up by chance.

**Recommendation**
1. Add a test with each fix; run the suite before committing.

---

## Checked, no issue found
- The suite passes completely; the sandbox has no network, an empty `HOME`, `/tmp`, `/run` and `/var`, a cleared environment and read-only mounts of the repository and tools.
- `drive.py` refuses to start outside the sandbox.
- `README.md` lists the tools, environment variables and first-run steps the code uses.
- Cheat sheet: the global key mappings of its general sections exist in the running editor; keys for LSP buffers and pickers were compared by reading only.
- `misc/font_setup/win/font_setup.ps1` restores the PowerShell Gallery policy in `finally` (read only; not run). The rockspecs list no dependency that the config needs.
