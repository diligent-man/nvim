# Feature: Treesitter, Markdown and TODO comments

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/treesitter/**`, `markview/**`, `todo/**`, `queries/**`, `lua/core/lang_highlight/**` |
| **Assumptions** | Regex syntax is deliberately kept under treesitter; indentation is deliberately disabled for some languages. |

### End-to-end flow
```text
startup ─► create site dir ─► install missing parsers (async) ─► FileType ─► highlight + syntax + indent
Java LSP token ─► static + readonly property ─► extra highlight group
<leader>Ct ─► rg present? ─► :TodoTelescope
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SYN-1](#syn-1) | 🔵 | 8 | No size limit for treesitter plus regex syntax | CONFIRMED |
| [SYN-2](#syn-2) | 🔵 | 7 | Missing parsers are downloaded and built at startup | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| SYN-1 | 🔵 Info | CONFIRMED, cost re-measured and lower than recorded | `treesitter/attach.lua:31-42` unchanged; see [SYN-1](#syn-1). |
| SYN-2 | 🔵 Info | CONFIRMED | `treesitter/setup.lua:48` calls `treesitter.install(PARSERS)` when the `tree-sitter` program is found; all 14 listed parsers are installed on this machine, so nothing is downloaded here. |

---

## Findings

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/attach.lua:31-42` |

**Evidence** Sandbox, real terminal UI, a generated 14 MB Lua file of 150,000 lines: the editor was ready 0.5 s after the start and the editor process peaked at 196 MB; a 500-line file peaked at 45 MB. Neovim parses only the visible region, so this is much lower than the 3.0 s and 680 MB which review-v2 measured for a 12 MB file (headless, with `lua_ls` counted). The language server's own memory is not included in either figure, and a file with other content (very long lines) may behave differently.

**Problem** Both highlighters attach to every buffer, whatever its size.

**Impact** Extra memory on very large source files; no slowdown seen.

**Recommendation**
1. Only if you notice lag, skip `attach` above a size threshold.

<a id="syn-2"></a>
### 🔵 SYN-2 — Missing parsers are downloaded and built at startup
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/setup.lua:48` |

**Evidence** Code reading; the install path was not run (no network).

**Problem** Intentional, with a warning when `tree-sitter` is missing.

**Impact** The first start needs network access and a C compiler (documented in `README.md`).

**Recommendation**
1. None needed.

---

## Checked, no issue found
- The custom queries for Python, YAML and Dockerfile load without error (`vim.treesitter.query.get` for each in the sandbox), and so do the Lua and Markdown ones.
- Modelines which set `ft=` to a dotted or odd name (`a.b`, `..`, `python.json`) end in no error message; `syntax=../x` and an `expand()` expression as `ft` are rejected by Neovim (E474) and ran nothing.
- A filetype without a parser removes the old highlighter and indent expression (`attach.lua:19-26`, code reading).
- The TODO search says so when `rg` is missing (`todo/keymap.lua`, code reading). `rg` is a shell function on this machine, so the search itself could not be run.
- A link in a Markdown file in a hostile folder ran nothing (`tests/test_hostile_browser.py`).
- Markview options and the TODO options were reviewed by reading only.
