# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/core/ui_input.lua`, `lua/plugins/luasnip/**`, `lua/plugins/friendly_snippets.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu. `<Tab>` accepts the first item when none is selected (comment in `autocomplete/keymap.lua`). Completing text must not run it, and names of files and folders are untrusted data (`core/ui_input.lua`, `tests/hostile.py`). |

### End-to-end flow
```text
typing ─► blink.cmp ─► snippets, lsp, path, buffer ─► fuzzy match (typos allowed) ─► sort ─► <Tab> takes item 1
: command line ─► <Tab> ─► blink "cmdline" source ─► vim.fn.getcompletion (wrapped in core/ui_input.lua)
     wrapper: backtick, "\=", or a shorthand which stands for a name with a backtick ─► nothing, else complete
     result ─► vim.fn.fnameescape ─► shell_names escapes it again for ":!" and ":terminal" ─► inserted
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-5](#cmp-5) | 🟠 | 1, 4 | `<Tab>` inserts the alphabetically first loose match, not the best one | UPGRADED (Info → Medium) |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| CMP-9 guard misses `%:p:h/` and `#<-1` | 🟠 Medium | **Fixed** | `ui_input.lua:36-38` looks at all old files; the unnamed buffer counts as the folder. Sandbox, folder with a backtick name: `:e %:p:h/`, `%:p/`, `##/`, `<cfile>:p:h/` typed in an unnamed buffer and `#<-1/` through `getcompletion` ran nothing. `$PWD/` and `${PWD}/`, typed and with `<Tab>`, ran nothing. |
| CMP-10 completed name not escaped for the shell | 🟠 Medium | **Fixed** | `shell_names.lua`. 16 hostile names (`;`, `&`, `( )`, `<>`, pipe, `$()`, backtick, `^`, braces, quotes, `%`, tab, CR, and others) with `:!ls`, `:terminal ls`, `:!./`: nothing ran. Also `:sil! !`, `vert term`, `argdo !`, `1,1!`, `au ... !`, `windo terminal`, `:w !`, `:r !`: escaped as stock Neovim does. Removing `transform_items` on a copy fails 5 of the 7 tests of `test_shell_completion.py`. |
| CMP-5 | 🔵 Info | **Upgraded** | See below. |

---

## Findings

<a id="cmp-5"></a>
### 🟠 CMP-5 — `<Tab>` inserts the alphabetically first loose match, not the best one
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | UPGRADED (Info → Medium): earlier reviews read the sort order and took it for a style choice in a long menu. Running it shows that the wrong file is inserted and can be acted on. |
| **Location** | `lua/plugins/autocomplete/setup.lua:138-141` (`sorts`); with `keymap.lua:28` (`<Tab>`), `setup.lua:33` |

**Evidence** Sandbox, real keys, the same folder for both editors: `Makefile`, `draft-notes.txt`, `notes.txt`, `readme.md`, `a-reader.lua`, `test.py`, `attest.py`, `deploy.sh`, `destroy.sh`. Typed, then one `<Tab>`:

| Typed | Stock Neovim | This configuration | With the fix below |
|---|---|---|---|
| `:e note` | `notes.txt` | `draft-notes.txt` | correct file |
| `:e read` | `readme.md` | `a-reader.lua` | correct file |
| `:e test`, `:!rm test` | `test.py` | `attest.py` | `test.py` |
| `:!sh depl` | `deploy.sh` | `a-reader.lua` | correct file |
| `:!cat no` | `notes.txt` | `draft-notes.txt` | correct file |
| `:!gre`, `:!tru` | `grep`, `true` | `aa-features-abi` (both) | correct program |

- `:!rm test<Tab><CR>` deleted `attest.py`; `test.py` was left on disk.
- With other files present: `:e config` gave `app_config.yaml`, `:e main` gave `domain.py`.
- Ex commands: `:q<Tab>` gave `cquit` (quits and discards), `:mess` gave `menutranslate`, `:help fold` gave `'autocompletedelay'`.
- Insert mode: `tot<Tab>` gave `antotal`; in Lua, `return pri<Tab>` gave `pairs()` and `return str<Tab>` gave `select()`.

**Problem** The configuration sorts by `kind` and `label` before `score`. The matcher is deliberately loose (it allows typos, and matches letters spread over the word), so the candidate set holds weak matches. Among items of one kind, which is every command-line item, the alphabetically first one wins, however weak. blink.cmp's own default is `score` first. The command-line menu is not shown before `<Tab>`, so the choice cannot be seen in advance.

**Impact** The common "type a few letters, `<Tab>`, `<CR>`" habit opens, runs or deletes another file than the one typed, and in insert mode writes another function. The inserted name is on the line before `<CR>`, so it can be noticed; that is the only guard.

**Recommendation**
1. Put the score first (tried on a copy: every command-line and insert case above then gave the expected item, and the whole suite passed, 361):
   ```lua
   sorts = { "exact", "score", "sort_text", "kind", "label" },
   ```
   This is "Style 2", already written in a comment below the line.
2. Add a test: `test.py` and `attest.py` in one folder, `:!ls test<Tab>`, expect `test.py`.

---

## Checked, no issue found
- Command-line completion of files, variables and shorthands under `:!` and `:terminal` matches what stock Neovim inserts, apart from the ranking above.
- Inside `:global` and `:vglobal` blink.cmp completes nothing on `<Tab>` where stock Neovim would; harmless.
- The quick-select keys `<A-0>` to `<A-9>` accept by index (code reading).
- `<C-j>` and `<C-k>` jump between snippet fields when the menu is closed. `<Tab>` does not: see [PLAT-10](platform.md#plat-10) for the cheat sheet which says it does.
- Every own snippet expands to the intended text (suite for Python; Lua by reading).
- `friendly-snippets` is pinned by commit; its snippets were not reviewed.
