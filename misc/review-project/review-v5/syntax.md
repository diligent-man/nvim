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

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| SYN-1 no size limit | 🔵 Info | CONFIRMED, memory higher than v4 recorded | `treesitter/attach.lua:31-51` unchanged; see [SYN-1](#syn-1). |
| SYN-2 parser download | 🔵 Info | CONFIRMED | `treesitter/setup.lua:45-48`; all 15 listed parsers are installed here, so nothing is downloaded. |

---

## Findings

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/attach.lua:31-51` |

**Evidence** Sandbox, real terminal UI, a generated 12 MB Lua file of 150,000 lines: ready 0.2 s after the start, `G` answered in 0.08 s, and the editor process peaked at 515 MB; a 500-line file peaked at 44 MB. The language server's memory is not included. v4 recorded 196 MB for a 14 MB file with other content, so the figure depends on what the file holds.

**Problem** Both highlighters attach to every buffer, whatever its size.

**Impact** About half a gigabyte for a very large source file; no slowdown seen.

**Recommendation**
1. Only if you notice lag or memory pressure, skip `attach` above a size threshold.

<a id="syn-2"></a>
### 🔵 SYN-2 — Missing parsers are downloaded and built at startup
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/setup.lua:45-48` |

**Evidence** Code reading; the install path was not run (no network).

**Problem** Intentional, with a warning when `tree-sitter` is missing.

**Impact** The first start needs network access and a C compiler (documented in `README.md`).

**Recommendation**
1. None needed.

---

## Checked, no issue found
- The `highlights`, `injections`, `indents` and `folds` queries of Python, YAML, Dockerfile (custom queries in `queries/`), Lua and Markdown load without error (sandbox).
- A filetype without a parser removes the old highlighter and indent expression (`attach.lua:19-26`, code reading).
- The TODO search warns when there is no `rg` program (`todo/keymap.lua:8-14`, code reading). `rg` is not a real program on this machine, so the search itself could not be run.
- `gx` in a Markdown buffer is Markview's `:Markview open`. Links holding a bar, backticks and an `expand()` expression ran nothing (sandbox). This relies on the plugin's default `experimental.prefer_nvim = false`: with it on, Markview builds an Ex command from the link (read in the plugin, not run).
- A link in a Markdown file in a hostile folder ran nothing (`tests/test_hostile_browser.py`).
- The treesitter spec is now pinned (`pin = true`), and the two keymap files use the shared mapping helper (diff since `HEAD`).
- Markview options and the TODO options were reviewed by reading only.
