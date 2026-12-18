# Feature: Platform, config and deployment

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lazy-lock.json`, plugin pinning, `.gitignore`, `.luarc.json`, `README.md`, `misc/**`, `graphify-out/`, `.idea/` |
| **Assumptions** | A pin in a spec is meant to decide what runs. The repository is meant to set up a new machine. |

### End-to-end flow
```text
clone repo ─► start nvim ─► bootstrap lazy.nvim (stable) ─► install at lazy-lock.json commits ─► servers, parsers
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [PLAT-1](#plat-1) | 🟠 | 12 | Three version pins do not match what runs | NEW |
| [PLAT-2](#plat-2) | 🟡 | 12 | Several plugins have no version in their spec | NEW |
| [PLAT-3](#plat-3) | 🟡 | 12 | Setup requirements are not documented | NEW |
| [PLAT-4](#plat-4) | 🟡 | 11 | No automated tests or CI | NEW |
| [PLAT-5](#plat-5) | 🟡 | 9, 12 | Generated and IDE files are committed | NEW |
| [PLAT-6](#plat-6) | 🟡 | 3, 12 | Windows font script trusts PSGallery permanently | NEW |

---

## Findings

<a id="plat-1"></a>
### 🟠 PLAT-1 — Three version pins do not match what runs
| | |
|---|---|
| **Severity** | Medium (the security consequence is [TEL-1](telescope.md#tel-1)) |
| **Categories** | 12 Operations & build |
| **Status** | NEW |
| **Location** | `lazy-lock.json`, `telescope/setup.lua:31`, `mason_lspconfig/mason_lspconfig.lua:12`, `persistence.lua:18` |

**Evidence** (lazy.nvim's own `Git.get_target` and `Lock.get`)

| Plugin | Spec | Lock and installed |
|---|---|---|
| `telescope.nvim` | `1e1bab7` | `5255aa2` (v0.2.2), 30 commits behind |
| `mason-lspconfig.nvim` | `2.0.1` (resolves to `761d376`) | `5e085ef` (v2.1.0 + 4) |
| `persistence.nvim` | `v3.1.0` (`c45ff86`) | `166a79a` |

**Problem** In lazy.nvim, `pin = true` stops updates from moving an installed plugin, and installs use the lock file (`lazy/manage/task/git.lua`, `manage/init.lua`, `core/loader.lua:84`). Editing a spec version therefore changes nothing until the lock changes.

**Impact** Fixes you believe are applied are not, on this machine or a new one.

**Recommendation**
1. For each row, decide which revision you want and make spec and lock agree.
2. After changing a pin, verify with `git -C <plugin dir> rev-parse HEAD` and commit the lock.
3. Consider a small check script that compares the two.

<a id="plat-2"></a>
### 🟡 PLAT-2 — Several plugins have no version in their spec
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 12 Operations & build |
| **Status** | NEW |
| **Location** | `colorscheme.lua`, `friendly_snippets.lua`, `hl_chunk.lua`, `mini_icons.lua`, `treesitter/setup.lua`, `lualine/init.lua:9` |

**Evidence** Lazy's plugin table: no commit, tag or fixed version for `dracula-pro.nvim`, `friendly-snippets`, `hlchunk.nvim`, `lazy.nvim`, `lualine-time`, `mini.icons`, `nvim-treesitter`, `plenary.nvim`.

**Problem** Only the lock file holds them; `:Lazy update` moves those not marked `pin`. `lazy.nvim` itself is bootstrapped from the `stable` branch.

**Impact** An update can bring unreviewed changes.

**Recommendation**
1. Keep committing the lock and review it on update.

<a id="plat-3"></a>
### 🟡 PLAT-3 — Setup requirements are not documented
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 12 Operations & build |
| **Status** | NEW |
| **Location** | `README.md`, `misc/requirements-configNvim-1.rockspec` |

**Evidence** Code reading. The README's only instruction installs a rockspec with no dependencies, and its second section is empty.

**Problem** Needed but unlisted: `SOURCE_ROOT`, `PYCHARM`, `INTELLIJ`, `python3`, `git`, `rg`, `file`, `make` and a C compiler, `tree-sitter`, Node with `claude-agent-acp`, a JDK 25, a Nerd Font, a clipboard provider.

**Impact** A new machine fails step by step ([TEL-3](telescope.md#tel-3), [SES-1](sessions-and-chat.md#ses-1)).

**Recommendation**
1. Replace the README body with a requirements list and first-run steps.

<a id="plat-4"></a>
### 🟡 PLAT-4 — No automated tests or CI
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | NEW |
| **Location** | Repository-wide |

**Evidence** No test files or CI configuration in `git ls-files`.

**Problem** Many findings here are silent failures (LSP-1, UI-2, CORE-3, CORE-6) that one headless assertion each would catch.

**Impact** Regressions are found by chance.

**Recommendation**
1. Add one headless smoke script: start with no errors, then assert diagnostics text, gitsigns attach and backup pruning.

<a id="plat-5"></a>
### 🟡 PLAT-5 — Generated and IDE files are committed
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design, 12 Operations |
| **Status** | NEW |
| **Location** | `graphify-out/` (120 files, 1.2 MB), `.idea/`, `.gitignore:48` |

**Evidence** `git ls-files`; `graphify-out/.graphify_root` and `.graphify_python` hold absolute home-directory paths.

**Problem** `.idea/` is listed in `.gitignore` but already tracked; graphify output is regenerated data. A search for secret-like names in these and the source found no credential values.

**Impact** Noisy history and a disclosed local user name if the repository is public.

**Recommendation**
1. `git rm -r --cached graphify-out .idea` and add `graphify-out/` to `.gitignore`.

<a id="plat-6"></a>
### 🟡 PLAT-6 — Windows font script trusts PSGallery permanently
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 3 Security, 12 Operations |
| **Status** | NEW |
| **Location** | `misc/font_setup/win/font_setup.ps1:1-13` |

**Evidence** Code reading; not run (no Windows).

**Problem** Sets the gallery to `Trusted` and leaves it so, installs modules for all users without versions, and writes the console font registry key without installing the font.

**Impact** Later module installs skip the confirmation prompt.

**Recommendation**
1. Restore `Untrusted` at the end, or install with `-Force` for those modules only.
