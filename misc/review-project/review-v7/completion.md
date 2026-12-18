# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/core/ui_input.lua`, `lua/plugins/luasnip/**`, `friendly_snippets.lua`, `autopairs.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu. `<Tab>` accepts the first item when none is selected (comment in `autocomplete/keymap.lua`). Completing text must not run it; names of files and folders are untrusted data (`core/ui_input.lua`, `tests/hostile.py`). |

### End-to-end flow
```text
typing ─► blink.cmp ─► snippets, lsp, path, buffer ─► fuzzy match ─► sort (exact, score, ...) ─► <Tab> takes item 1
: command line ─► <Tab> ─► blink "cmdline" source ─► vim.fn.getcompletion (wrapped in core/ui_input.lua)
     wrapper: backtick, "\=", or a shorthand which stands for a name with a backtick ─► nothing, else complete
     result ─► vim.fn.fnameescape ─► shell_names escapes it again for ":!" and ":terminal" ─► inserted
```

---

## Findings Summary
No open findings.

| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| CMP-5 `<Tab>` inserts the alphabetically first loose match | 🟠 Medium | **Fixed** | `autocomplete/setup.lua` `sorts` is now `exact, score, sort_text, kind, label`. Sandbox, real keys, the same folder of near-equal names: `:e note`, `:e read`, `:!rm test`, `:!sh depl`, `:!cat no`, `:e main`, `:!gre` and insert-mode `tot` each gave the expected item. `tests/test_completion.py` (`test_tab_takes_the_best_match_on_the_command_line`) covers it. |

---

## Checked, no issue found
- Command-line completion of hostile names, variables and shorthands, also under `:!` and `:terminal`: `test_hostile_cmdline.py` and `test_shell_completion.py` pass.
- A name with a line break is left out of `getcompletion()` results.
- The quick-select keys `<A-0>` to `<A-9>` accept by index (code reading).
- `<C-j>` and `<C-k>` jump between snippet fields when the menu is closed (tests). The cheat sheet's PDF still names `<Tab>`: see [PLAT-10](platform.md#plat-10).
- Own snippets: Python ones expand to valid code (test); Lua ones by reading.
- `friendly-snippets` is pinned by the lock; its snippets were not reviewed.
