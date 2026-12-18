# Feature: Treesitter, Markdown and TODO comments

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/treesitter/**`, `markview/**`, `todo/**`, `queries/**` |
| **Assumptions** | Regex syntax is deliberately kept under treesitter for the color scheme. Indentation is deliberately disabled for some languages (comment with test date). |

### End-to-end flow
```text
startup ─► create site dir ─► install missing parsers (async) ─► FileType ─► attach: highlight + syntax + indent
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SYN-1](#syn-1) | 🔵 | 8 | No size limit for treesitter plus regex syntax | NEW |
| [SYN-2](#syn-2) | 🔵 | 7 | Missing parsers are downloaded and built at startup | NEW |

---

## Findings

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | NEW |
| **Location** | `lua/plugins/treesitter/attach.lua:38-42` |

**Evidence** Code reading. **Not measured**, so this is not a confirmed problem.

**Problem** Both highlighters run for every buffer, whatever its size.

**Impact** Very large files may be slow.

**Recommendation**
1. If you notice lag, skip `attach` above a size threshold.

<a id="syn-2"></a>
### 🔵 SYN-2 — Missing parsers are downloaded and built at startup
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/treesitter/setup.lua:44-56` |

**Evidence** Code reading; the install path was not run (no network in the sandbox).

**Problem** Intentional, with a warning when `tree-sitter` is missing.

**Impact** The first start needs network access and a C compiler.

**Recommendation**
1. No change needed; see [PLAT-3](platform.md#plat-3) for documentation.

---

## Checked, no issue found
- The custom `python`, `yaml` and `dockerfile` highlight queries load without errors.
- The treesitter highlighter is active on a YAML buffer.
- Markview and todo-comments configuration and keymaps were reviewed by reading only.
