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

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| SYN-1 no size limit | 🔵 Info | CONFIRMED | Measured again, see below. |
| SYN-2 parser download | 🔵 Info | CONFIRMED | `treesitter/setup.lua:45-46`. |

---

## Findings

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/attach.lua:31-50` |

**Evidence** Measurement, sandbox, a generated 13 MB Lua file: the editor process peaked at 597 MB; with a small file at 57 MB. The language server is not included. Relative comparison only; the figure depends on the file's content.

**Problem** Both highlighters attach to every buffer, whatever its size.

**Impact** About half a gigabyte for a very large source file.

**Recommendation**
1. Only if you notice lag or memory pressure, skip `attach` above a size threshold.

<a id="syn-2"></a>
### 🔵 SYN-2 — Missing parsers are downloaded and built at startup
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/setup.lua:45-46` |

**Evidence** Code reading; the install path was not run (no network).

**Problem** Intentional, with a warning when `tree-sitter` is missing.

**Impact** The first start needs network access and a C compiler (documented in `README.md`).

**Recommendation**
1. None needed.

---

## Checked, no issue found
- A filetype without a parser removes the old highlighter and indent expression (`attach.lua:19-26`, code reading).
- The TODO search warns when there is no `rg` program (`todo/keymap.lua:11-12`). `rg` is not a real program on this machine, so the search itself could not be run.
- A link in a Markdown file in a hostile folder ran nothing (`test_hostile_browser.py`).
- The queries in `queries/` and the Markview and TODO options were reviewed by reading; markview rendering was not run.
