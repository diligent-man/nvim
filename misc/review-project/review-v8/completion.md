# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/core/ui_input.lua`, `lua/plugins/luasnip/**`, `friendly_snippets.lua`, `autopairs.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu. `<Tab>` accepts the first item when none is selected (comment in `autocomplete/keymap.lua`). Completing text must not run it; names of files and folders are untrusted data (`core/ui_input.lua`, `tests/hostile.py`). |

### End-to-end flow
```text
typing ─► blink.cmp ─► snippets, lsp, path, buffer ─► fuzzy match ─► sort (exact, score, ...) ─► <Tab> takes item 1, <CR> only a selected one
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

## Re-verification of review-v7
review-v7 listed no finding for this feature. Its "checked" items were run again:

| Item | Result now |
|---|---|
| `<Tab>` takes the best match | Sandbox, real keys, folder with `alpha1.txt`, `alpha2.txt`, `alpine.txt`, `beta.txt`: `:e al<Tab>` gave `alpha1.txt`, the next `<Tab>` `alpha2.txt`, then `alpine.txt`, then back to `al`; `<S-Tab>` went back. `:e alp<Tab>` gave `alpha1.txt`. Stock Neovim cycles in the same order. |
| Hostile names under completion | A folder named with backticks holding files named `a;touch M2.txt`, `` `touch M3`.txt `` and `g$(touch M4).txt`: `<Tab>` twice after `:e `, `:e %:p:h/`, `:e <cfile>/`, `:!cat `, `:e ./`, `:sp a;`, `:r !cat `, `:terminal cat `, then the tree and `<leader>fff`: no marker file appeared. `test_hostile_cmdline.py` (48 tests in 3 shards), `test_shell_completion.py` (7) and `test_completion.py` (14) pass. |
| `<C-j>` / `<C-k>` between snippet fields | `autocomplete/keymap.lua:18-22` (`snippet_forward` / `snippet_backward`); tests pass. The cheat sheet now says so (see [platform](platform.md)). |

---

## Checked, no issue found
- `core/ui_input.lua`: `getcompletion` returns nothing for a text with a backtick, `\=` or a shorthand whose name holds a backtick, and drops names with a line break; `vim.ui.input` loses its `completion` for such a default. Read line by line; `expand()` is only called with fixed shorthands.
- `autocomplete/shell_names.lua`: the escaping is applied only to a command which `nvim_parse_cmd` shows to reach the shell (`:!`, `:terminal`, `:r !`, `:w !`, `:windo`-style wrappers); it relies on two private functions of the pinned blink.cmp (said in its header).
- The own snippets: no autosnippets (`lua/snippets/lua.lua`, `python.lua` have none); the Python ones expand to valid code (test); the Lua ones by reading. `luasnip/example_snippets.lua` is not loaded (the `require` is commented out in `luasnip/setup.lua`).
- `<CR>` without a selected item inserts a new line (typing lines in ten languages with the menu on gave the right lines); `<Tab>` falls back to a tab when the menu is closed.
- `friendly-snippets` is pinned by the lock; its snippets were not reviewed.
