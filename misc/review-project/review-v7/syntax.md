# Feature: Treesitter, Markdown and TODO comments

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/treesitter/**`, `markview/**`, `todo/**`, `queries/**`, `lua/core/lang_highlight/**` |
| **Assumptions** | Regex syntax is deliberately kept under treesitter. Treesitter indentation is deliberately disabled for the languages where it was found wrong (`parsers.lua`), so wrong indentation elsewhere is a defect. |

### End-to-end flow
```text
startup ─► create site dir ─► install missing parsers (async) ─► FileType ─► highlight + syntax + indentexpr
Java LSP token ─► static + readonly property ─► extra highlight group
<leader>Ct ─► rg present? ─► :TodoTelescope
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SYN-3](#syn-3) | 🟠 | 1, 10 | Treesitter indentation puts lines at column 0 in Lua, CMake and Markdown | NEW |
| [SYN-1](#syn-1) | 🔵 | 8 | No size limit for treesitter plus regex syntax | CONFIRMED |
| [SYN-2](#syn-2) | 🔵 | 7 | Missing parsers are downloaded and built at startup | CONFIRMED |

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| SYN-1 no size limit | 🔵 Info | CONFIRMED | Measured again, see below. |
| SYN-2 parser download | 🔵 Info | CONFIRMED | `treesitter/setup.lua:45-48`. |

---

## Findings

<a id="syn-3"></a>
### 🟠 SYN-3 — Treesitter indentation puts lines at column 0 in Lua, CMake and Markdown
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 10 Language idioms |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/treesitter/parsers.lua:33`; `lua/plugins/treesitter/attach.lua:44-50` |

**Evidence** Sandbox, all plugins on, real keys typed top-down, compared with `nvim --clean`, which kept the indentation in the cases below:

| File | Typed | Result |
|---|---|---|
| Lua | `if x then`, `print(x)`, `return x` (block not yet closed) | `return x` at column 0 |
| Lua | `for` loop with `vim.print(i)` twice; a call inside `function` / `if` | the next line loses its level |
| Lua | `o` after a call statement in an unfinished `if` | cursor at column 0 |
| CMake | body of `if(A)` or `function(f)` | column 0, also after `endif()` is typed |
| Markdown | `o` / `<CR>` after a nested list item, a continuation line, a numbered paragraph or inside a fenced `lua` block | column 0 |
| Markdown | move a line (`==`) | `    item one` became `item one`; in a fenced `python` block `    return 1` became `return 1` |

C++ with autopairs was mostly right; a `case` body was not indented relative to its `case`.

**Problem** `indentexpr` from nvim-treesitter (which calls it experimental) replaces the filetype's own indent script for every language with an indent query except the six listed. In unfinished code, which is the normal state while typing, the parse tree is broken and the expression returns 0.

**Impact** Indentation has to be typed again while writing Lua (the language of this configuration), CMake and Markdown, and moving a line in Markdown removes its indentation. Workaround: type the closing word first, or fix the indentation by hand.

**Recommendation**
1. Add `"lua"`, `"cmake"` and `"markdown"` to `INDENT_DISABLED`. Tried on a copy: Lua and CMake then indented as stock Neovim does, `o` in Markdown kept the indentation, and the full suite passed.
2. Moving a line inside a Markdown code fence (`==`) still gave column 0 with that change; to keep it, do not reindent in Markdown.
3. Add tests which type an unfinished block, for the languages that keep treesitter indentation.

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/attach.lua:31-50` |

**Evidence** Measurement, sandbox, a generated 13 MB Lua file: the editor process peaked at 645 MB; with a small file at 40 MB. The language server is not included. Relative comparison only; the figure depends on the file's content.

**Problem** Both highlighters attach to every buffer, whatever its size.

**Impact** More than half a gigabyte for a very large source file.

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
- A filetype without a parser removes the old highlighter and indent expression (`attach.lua:19-26`, code reading).
- With a stand-in `rg`, `<leader>Ct` in three folders with hostile names ran the search in the folder and no code from its name. The real `rg` is not installed on this machine.
- A link in a Markdown file in a hostile folder ran nothing (`test_hostile_browser.py`).
- The queries in `queries/`, the Java highlight and the Markview and TODO options were reviewed by reading; markview rendering was not run.
