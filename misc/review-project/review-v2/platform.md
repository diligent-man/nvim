# Feature: Platform, config and deployment

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lazy-lock.json`, pinning, `.gitignore`, `.luarc.json`, `README.md`, `misc/**`, `graphify-out/`, and `tests/` as far as it covers risky behavior |
| **Assumptions** | The repository is meant to set up a new machine. The sandbox is meant to keep test runs away from the real account. |

### End-to-end flow
```text
clone ─► nvim ─► bootstrap lazy.nvim ─► install at lazy-lock.json commits ─► servers, parsers
python3 tests/run.py ─► tests/sandbox.sh (bwrap) ─► real nvim TUI per test
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-7](#plat-7) | 🟡 | 12 | A required module and the tests are still untracked | NEW |
| [PLAT-8](#plat-8) | 🟡 | 3, 11 | The test sandbox leaves the session's sockets reachable | NEW |
| [PLAT-5](#plat-5) | 🟡 | 9, 12 | Generated graph files are still committed | CONFIRMED |
| [PLAT-2](#plat-2) | 🔵 | 12 | Some plugins are pinned only by the lock file | DOWNGRADED |
| [PLAT-4](#plat-4) | 🔵 | 11 | Tests exist, but no CI and some gaps | DOWNGRADED |

---

## Findings

<a id="plat-7"></a>
### 🟡 PLAT-7 — A required module and the tests are still untracked
| | |
|---|---|
| **Severity** | Low (depends on how the working tree is committed) |
| **Categories** | 12 Operations & build |
| **Status** | NEW |
| **Location** | `lua/utils/keymap.lua`, `tests/` |

**Evidence** `git status`: both untracked, while other changes are partly staged and partly unstaged. 12 files `require("utils.keymap")`.

**Problem** `git commit -a` would record the changes and the deletions but not the new files.

**Impact** A clone of such a commit fails at startup with `module 'utils.keymap' not found`.

**Recommendation**
1. `git add lua/utils/keymap.lua tests` before committing, then run the tests from a fresh clone.

<a id="plat-8"></a>
### 🟡 PLAT-8 — The test sandbox leaves the session's sockets reachable
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 3 Security, 11 Testing |
| **Status** | NEW |
| **Location** | `tests/sandbox.sh` (`--ro-bind / /`, no `--tmpfs /run`) |

**Evidence** Inside the sandbox, `connect()` succeeded on the session D-Bus socket, the systemd user manager's private socket and the gpg-agent socket under `/run/user/<uid>`. Only connected; nothing was sent.

**Problem** A read-only mount does not stop connections to Unix sockets.

**Impact** The tests run hostile names on purpose. A regression with a stronger payload than a marker file could start programs outside the sandbox.

**Recommendation**
1. Add `--tmpfs /run` after the root bind, then re-create what the tests need (not tried).

<a id="plat-5"></a>
### 🟡 PLAT-5 — Generated graph files are still committed
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design, 12 Operations |
| **Status** | CONFIRMED (partly fixed) |
| **Location** | `graphify-out/{graph.json,graph.html,GRAPH_REPORT.md,manifest.json,.graphify_labels.json}` |

**Evidence** `git ls-files graphify-out`. `.idea/` and the cache are removed from the index (staged) and ignored; no home-directory path remains in the five files.

**Problem** They are regenerated output and were built from older code.

**Impact** Noisy, stale history.

**Recommendation**
1. `git rm -r --cached graphify-out` and ignore the whole folder.

<a id="plat-2"></a>
### 🔵 PLAT-2 — Some plugins are pinned only by the lock file
| | |
|---|---|
| **Severity** | Info (was Low) |
| **Categories** | 12 Operations & build |
| **Status** | DOWNGRADED: the lock is committed, all 30 installed commits match it, and third-party specs are marked `pin` |
| **Location** | `colorscheme.lua`, `friendly_snippets.lua`, `treesitter/setup.lua`, `lualine/init.lua:9`; `utils/PluginManager.lua:45-54` |

**Evidence** Compared `git rev-parse HEAD` of every plugin with `lazy-lock.json`; `test_third_party_plugins_are_pinned` passes.

**Problem** The color scheme is deliberately unpinned; `lazy.nvim` is first cloned from the `stable` branch.

**Impact** A deliberate `:Lazy update` of an unpinned plugin brings unreviewed changes.

**Recommendation**
1. Keep reviewing the lock file on update.

<a id="plat-4"></a>
### 🔵 PLAT-4 — Tests exist, but no CI and some gaps
| | |
|---|---|
| **Severity** | Info (was Low) |
| **Categories** | 11 Testing |
| **Status** | DOWNGRADED: the missing suite now exists |
| **Location** | `tests/` |

**Evidence** 89 tests passed in 10 min 04 s. Eight deliberate defects put into a copy of the repository (title, `<C-w>`, pruning, tree float check, status line and tab line escaping, git hardening, chat header) were each caught by the matching test.

**Problem** No CI; the tests use the plugins and Mason packages installed on the machine. Gaps: [TEL-10](telescope.md#tel-10), same-second saves ([CORE-12](core.md#core-12)), session location ([SES-4](sessions-and-chat.md#ses-4)), tree preview and file operations. Deprecation warnings do not fail the startup test.

**Impact** Regressions in the untested paths show up by chance.

**Recommendation**
1. Close the gaps above; run the suite before committing.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| PLAT-1 pins differ from what runs | 🟠 | **Fixed** | Specs, lock and installed commits agree |
| PLAT-2 unversioned plugins | 🟡 | Open as Info, see above | |
| PLAT-3 requirements undocumented | 🟡 | **Fixed** | `README.md` lists tools, variables and first-run steps |
| PLAT-4 no tests or CI | 🟡 | Open as Info, see above | |
| PLAT-5 generated files committed | 🟡 | Partly fixed, see above | |
| PLAT-6 PSGallery left trusted | 🟡 | **Fixed** | Policy restored in `finally` (read only; not run) |
