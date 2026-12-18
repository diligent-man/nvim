# Feature: Treesitter, Markdown and TODO comments

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/treesitter/**`, `markview/**`, `todo/**`, `indent/markdown.lua`, `queries/**`, `lua/core/lang_highlight/**` |
| **Assumptions** | Regex syntax is deliberately kept under treesitter. Treesitter indentation is deliberately disabled for the languages where it was found wrong (`parsers.lua:28-40`), so wrong indentation elsewhere is a defect. Neovim has no indent script for Markdown (`indent/markdown.lua`, comment). |

### End-to-end flow
```text
startup ─► create site dir ─► install missing parsers (async) ─► FileType ─► highlight + syntax
                                                                          └─► indentexpr: filetype's own script (treesitter's only for a language not in INDENT_DISABLED)
markdown ─► indent/markdown.lua ─► indentexpr = "-1" (keep the line's indentation)
Java LSP token ─► static + readonly property ─► extra highlight group
<leader>Ct ─► rg present? ─► :TodoTelescope
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SYN-4](#syn-4) | 🔵 | 9 | Treesitter indentation is now off for every installed parser, so its code path never runs | NEW |
| [SYN-1](#syn-1) | 🔵 | 8 | No size limit for treesitter plus regex syntax | CONFIRMED |
| [SYN-2](#syn-2) | 🔵 | 7 | Missing parsers are downloaded and built at startup | CONFIRMED |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| SYN-3 treesitter indentation at column 0 in Lua, CMake and Markdown | 🟠 Medium | **Fixed** | `parsers.lua:37-40` now lists `lua`, `cmake`, `markdown`, `c`, `cpp`, `powershell`, `html`, `xml` too, and `indent/markdown.lua` sets `indentexpr = "-1"`. Sandbox, real keys, unfinished blocks typed top-down, this configuration against `nvim --clean` at width 4: Lua (function, `if`, `for`, a table with a nested table), CMake (`foreach`, `if`, `else`), C, C++ (`namespace`, `class`, `case`), PowerShell, HTML, XML and Markdown (list, nested list, numbered paragraph, fenced block): **identical in all eleven cases**. `o`, `O`, `cc`, `>>`, `==`, `gg=G`, paste and undo in 20 file types: identical to stock, except Markdown `gg=G`, which keeps the indentation instead of stripping it (see [core](core.md), checked list). `tests/test_indent.py` (9 tests) passes; two mutants (Lua put back, `indent/markdown.lua` deleted) are listed in [platform](platform.md). |
| SYN-1 | 🔵 Info | CONFIRMED | Measured again, see below. |
| SYN-2 | 🔵 Info | CONFIRMED | `treesitter/setup.lua:45-48`. |

---

## Findings

<a id="syn-4"></a>
### 🔵 SYN-4 — Treesitter indentation is now off for every installed parser, so its code path never runs
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | NEW (a result of the fix of SYN-3) |
| **Location** | `lua/plugins/treesitter/parsers.lua:37-40`; `lua/plugins/treesitter/attach.lua:12`, `:44-50` |

**Evidence** Sandbox, one file per type: the installed parsers are `bash c cmake cpp dockerfile dtd gitignore html java lua markdown markdown_inline powershell python ruby xml yaml` (`site/parser`). Of those only `dockerfile` and `gitignore` have no `indents` query, and all the others are in `INDENT_DISABLED`. `indentexpr` of the buffers: Python `python#GetIndent(v:lnum)`, Ruby `GetRubyIndent`, Java `GetJavaIndent()` (with `cindent`), shell `GetShIndent()`, YAML `GetYAMLIndent`, HTML `HtmlIndent()`, XML `XmlIndentGet`, CMake `CMakeGetIndent`, Lua `GetLuaIndent()`, Markdown `-1`; C, C++, Dockerfile, PowerShell and gitignore empty. The string `v:lua.require'nvim-treesitter'.indentexpr()` (`TS_INDENTEXPR`) was set in none. `css` in the list has no parser installed here.

**Problem** The tree-sitter indentation code (`TS_INDENTEXPR`, the "left over from a previous filetype" reset, the comments in `setup.lua` and `attach.lua`) is live only for a parser which someone adds later.

**Impact** Reading noise today; when a parser is added (the comment asks to test it against `nvim --clean` first) the code is useful again.

**Recommendation**
1. Keep it, with the comment already in `parsers.lua`, or delete the path and the list and say in the README that indentation comes from Neovim's own scripts.

<a id="syn-1"></a>
### 🔵 SYN-1 — No size limit for treesitter plus regex syntax
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/treesitter/attach.lua:31-42` |

**Evidence** Measurement, sandbox, a generated 13 MB Lua file: the editor process peaked at 713 MB (`VmHWM`) after 25 s; with a small file at 42 MB. The language server is not included. Relative comparison only; the figure depends on the file's content.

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
- `indent/markdown.lua`: `b:did_indent` guard, `undo_indent` set; `:set filetype=text` clears the expression (test). In a Markdown file `o`, `<CR>`, `==`, `gg=G` and `<A-j>`/`<A-k>` keep list and fence indentation; `smartindent` is ignored there because an `indentexpr` is set.
- A filetype without a parser removes the old highlighter and indent expression (`attach.lua:19-26`, code reading).
- With a stand-in `rg` program, `<leader>Ct` in folders with hostile names ran the search in the folder and no code from its name (`test_hostile_pickers.py`). The real `rg` is not installed on this machine.
- A link in a Markdown file in a hostile folder ran nothing (`test_hostile_browser.py`).
- The queries in `queries/`, the Java highlight and the Markview and TODO options were read; markview rendering was not run.
