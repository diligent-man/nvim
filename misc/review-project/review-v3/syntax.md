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

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| SYN-1 | 🔵 Info | CONFIRMED (code reading; not re-measured) | `treesitter/attach.lua:42` |
| SYN-2 | 🔵 Info | CONFIRMED (code reading) | `treesitter/setup.lua:48` |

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

**Evidence** The code is unchanged. Figures measured in review-v2 (headless, with a fixed 1.5 s wait): a 12 MB Lua file took 3.0 s and 680 MB with this configuration (including `lua_ls`) against 1.5 s and 27 MB with `--clean`. Not measured again.

**Problem** Both highlighters attach to every buffer.

**Impact** Extra memory and load time on very large source files.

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
- Startup with a Lua file raises no error.
- A filetype without a parser removes the old highlighter and indent expression (code reading).
- The TODO search says so when `rg` is missing.
- A link in a Markdown file in a hostile folder ran nothing (`tests/test_hostile_names.py`).
- Markview options and the custom queries were reviewed by reading only.
