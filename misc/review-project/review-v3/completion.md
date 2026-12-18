# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/plugins/luasnip/**`, `lua/plugins/friendly_snippets.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu (comment in `mason_lspconfig/autocmd.lua`). Completing text must not run it: the configuration protects its own prompts for this (`core/ui_input.lua`). |

### End-to-end flow
```text
typing ─► blink.cmp (auto_show unless a snippet jump is pending) ─► snippets, lsp, path, buffer (buffer only in comments)
: / @ command line ─► blink "cmdline" source ─► getcompletion() on every keystroke (ghost text)
<Tab> accepts · <CR> accepts a selection · <C-j>/<C-k> move or jump
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-6](#cmp-6) | 🟠 | 2, 3, 7 | Typing `%:p:h/` on the command line runs the backticks in the folder's name | NEW |
| [CMP-5](#cmp-5) | 🔵 | 8 | Ranking by kind and label before score; 9999 items | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| CMP-5 | 🔵 Info | CONFIRMED | `autocomplete/setup.lua:26`, `:133-139` unchanged. |

---

## Findings

<a id="cmp-6"></a>
### 🟠 CMP-6 — Typing `%:p:h/` on the command line runs the backticks in the folder's name
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security, 2 End-to-end flow, 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/autocomplete/setup.lua:166`; blink.cmp `lua/blink/cmp/sources/cmdline/init.lua:80`, `:86` (`vim.fn.getcompletion`) |

**Evidence** Sandbox, a file opened in a folder named ``bt`id>M_type` ``:

- Typing `:e %:p:h/`, with no `<Tab>` and no `<CR>`, **ran the command** in the backticks. The same for `:w %:p:h/`, for `<leader>wvS` followed by ` %:p:h/`, and for `:e %:h/` when the file was opened by a relative name from the parent folder.
- Stock Neovim (`--clean`) in the same folder: typing the text ran nothing; `<Tab>` ran it; `<CR>` on `:e %:p:h/b.txt` ran nothing.
- Backticks which the user types himself did not run while typing.
- Turning the command line's ghost text off did not help: the completions are still fetched.

**Problem** blink.cmp asks Neovim for completions while the command line is typed. Neovim's file completion expands `%:p:h` and then runs any backticks in the result. So an action that stock Neovim takes only on `<Tab>` happens by just writing a common path shorthand.

**Impact** A folder name from a cloned repository or an unpacked archive runs as a shell command when you type a path relative to the current file. It needs a file opened inside that folder, and a name cannot contain `/`, which limits the command but does not prevent one (`curl host|sh` fits).

**Recommendation**
1. Give the source no completions when the line uses `%`, `#` or `<` and the current or alternate file's path holds a backtick, in `autocomplete/setup.lua` after `setup()`:
   ```lua
   local source = require("blink.cmp.sources.cmdline")
   local enabled = source.enabled
   source.enabled = function(self)
     local line = vim.fn.getcmdline()
     if line:find("[%%#<]") and (vim.fn.expand("%:p") .. vim.fn.expand("#:p")):find("`", 1, true) then return false end
     return enabled(self)
   end
   ```
   Tested in the sandbox: typing no longer ran the command. `<Tab>` behaves as in stock Neovim.
2. Add the typed (not submitted) command line to `tests/test_hostile_names.py`.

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

## Checked, no issue found
- The `auto_show` function: the snippet-jump, finished-snippet and no-jump cases pass their tests.
- Prompts pre-filled with a name containing a backtick have no completion (`core/ui_input.lua`); the suite covers the tree's rename, create, move and paste prompts.
- Snippets: placeholders of the Lua and Python class and function snippets refer to the intended nodes (code reading).
- `friendly-snippets` is a personal fork, pinned by the lock file.
