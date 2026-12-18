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
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SYN-1](#syn-1) | 🔵 | 8 | No size limit for treesitter plus regex syntax | CONFIRMED |
| [SYN-2](#syn-2) | 🔵 | 7 | Missing parsers are downloaded and built at startup | CONFIRMED |

---

## Findings

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED, now measured |
| **Location** | `lua/plugins/treesitter/attach.lua:42` |

**Evidence** (headless, each figure includes a fixed 1.5 s wait; relative only)

| File | Full config | `--clean` |
|---|---|---|
| Lua, 100,000 lines, 12 MB | 3.0 s, 680 MB (includes `lua_ls`) | 1.5 s, 27 MB |
| JSON, 11 MB | 1.6 s, 63 MB | 1.5 s, 35 MB |
| One line of 3 MB | 1.6 s, 44 MB | 1.5 s, 19 MB |

**Problem** Both highlighters attach to every buffer. Redraw and typing latency in a real terminal were not measured.

**Impact** Extra memory and load time on very large source files; acceptable in this measurement.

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
- Startup with a Lua file raises no error (`test_start_with_lua_file`).
- Markview, todo-comments keymaps and the custom queries were reviewed by reading only in this round.
