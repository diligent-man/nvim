# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/plugins/luasnip/**`, `lua/plugins/friendly_snippets.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu (comment in `mason_lspconfig/autocmd.lua`). The menu stays closed while a snippet jump is pending (comment in `autocomplete/setup.lua`). |

### End-to-end flow
```text
typing ─► blink.cmp (auto_show unless a snippet jump is pending) ─► snippets, lsp, path, buffer (buffer only in comments)
<Tab> accepts · <CR> accepts a selection · <C-j>/<C-k> move or jump
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-5](#cmp-5) | 🔵 | 8 | Ranking by kind and label before score; 9999 items | CONFIRMED |

---

## Findings

<a id="cmp-5"></a>
### 🔵 CMP-5 — Ranking by kind and label before score; 9999 items
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/autocomplete/setup.lua:26`, `:133-139` |

**Evidence** Code reading; no timing taken.

**Problem** A stated style choice: the fuzzy score only breaks ties after `exact`, `kind` and `label`.

**Impact** The best fuzzy match can be far down the list.

**Recommendation**
1. Keep if intended; otherwise move `"score"` after `"exact"`.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| CMP-1 built-in menu shown | 🟠 | **Fixed** | `vim.lsp.completion.enable` removed; `test_typing_opens_only_blinks_menu`, `Tab` and `CR` tests pass |
| CMP-2 `var` placeholder order | 🟡 | **Fixed** | Nodes ordered type, name, value; test passes |
| CMP-3 `def` registered twice | 🟡 | **Fixed** | `test_python_snippets_are_registered_once` passes |
| CMP-4 dead configuration | 🟡 | **Fixed** | Code reading |
| CMP-5 ranking | 🔵 | Open, see above | |

## Checked, no issue found
- The new `auto_show` function: the snippet-jump, finished-snippet and no-jump cases pass their tests.
- The agentic file picker and slash-command menus are not doubled (tests).
