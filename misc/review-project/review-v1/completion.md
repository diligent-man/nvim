# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/plugins/luasnip/**`, `lua/plugins/friendly_snippets.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is meant to be the completion UI (its keymaps define accept, navigation and quick select). |

### End-to-end flow
```text
typing ─► built-in LSP autotrigger (LspAttach) ─► built-in popup menu
<C-Space> ─► blink.cmp ─► sources: snippets, lsp, path, buffer (buffer only inside comments)
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-1](#cmp-1) | 🟠 | 1, 2, 9 | The built-in menu appears instead of blink's | NEW |
| [CMP-2](#cmp-2) | 🟡 | 1 | `var` snippet fills the placeholders in the wrong order | NEW |
| [CMP-3](#cmp-3) | 🟡 | 1, 9 | Python `def` snippet is registered twice | NEW |
| [CMP-4](#cmp-4) | 🟡 | 9, 10 | Dead configuration | NEW |
| [CMP-5](#cmp-5) | 🔵 | 8 | Ranking by kind and label before score; 9999 items | NEW |

---

## Findings

<a id="cmp-1"></a>
### 🟠 CMP-1 — The built-in menu appears instead of blink's
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 2 End-to-end flow, 1 Business logic, 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/autocmd.lua:25-28`, `lua/plugins/autocomplete/setup.lua:36` |

**Evidence** (TUI test, `lua_ls`). After typing `string.`: built-in popup visible with 17 items; blink menu not visible. `<Tab>` then left `string. ` (whitespace inserted, nothing accepted). `<CR>` accepted an item (`string.byte`).

**Problem** `vim.lsp.completion.enable(..., { autotrigger = true })` runs a second completion engine, while blink's `menu.auto_show` is `false`.

**Impact** Menu styling, numbering, `<A-0..9>`, `<Tab>` accept and snippet sources do not apply to what you see while typing.

**Recommendation**
1. Remove the `lsp.completion.enable` block and set blink's `menu.auto_show = true`.
2. If on-demand blink is intended, keep `auto_show = false` and still remove the built-in autotrigger.

<a id="cmp-2"></a>
### 🟡 CMP-2 — `var` snippet fills the placeholders in the wrong order
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/snippets/lua.lua:84-90` |

**Evidence** Expansion produced `---@type name` / `local val = dtype`.

**Problem** `fmt` fills `{}` in the order of the node list, which is `name, val, dtype`.

**Impact** Every use needs manual correction.

**Recommendation**
1. Order the nodes as `i(1, "dtype"), i(2, "name"), i(3, "val")`.

<a id="cmp-3"></a>
### 🟡 CMP-3 — Python `def` snippet is registered twice
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | NEW |
| **Location** | `lua/snippets/python.lua:163-184`, `:187` |

**Evidence** Loaded snippets for `python`: `def` = 2.

**Problem** The same block appears twice; `cls` also carries the description "Define function".

**Impact** Duplicate completion entries.

**Recommendation**
1. Delete the second block and correct the `cls` description.

<a id="cmp-4"></a>
### 🟡 CMP-4 — Dead configuration
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design, 10 Language idioms |
| **Status** | NEW |
| **Location** | `autocomplete/keymap.lua:32`, `autocomplete/setup.lua:71-80`, `mason_lspconfig/keymap.lua:19` |

**Evidence** In insert mode, `maparg('<C-Space>')` resolved to blink.cmp, not to the global `Autocomplete` mapping. The rest is code reading.

**Problem** `"hide" or "canel"` always evaluates to `"hide"`. The `kind` component is defined but not in `columns`. The global insert `<C-Space>` is shadowed by blink.

**Impact** Suggests behavior that does not exist.

**Recommendation**
1. Remove all three.

<a id="cmp-5"></a>
### 🔵 CMP-5 — Ranking by kind and label before score; 9999 items
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | NEW |
| **Location** | `autocomplete/setup.lua:28`, `:133-139` |

**Evidence** Code reading; no timing taken.

**Problem** A stated style choice: the fuzzy score only breaks ties after kind and label.

**Impact** The best fuzzy match can be far down the list.

**Recommendation**
1. Keep if intended; otherwise move `"score"` after `"exact"`.

---

## Checked, no issue found
- `forn`, `fn`, `cls` and `req` (first choice) expanded correctly. The other choices and most Python snippets were not expanded.
