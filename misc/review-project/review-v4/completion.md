# Feature: Completion and snippets

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/autocomplete/**`, `lua/core/ui_input.lua`, `lua/plugins/luasnip/**`, `lua/plugins/friendly_snippets.lua`, `lua/snippets/**` |
| **Assumptions** | blink.cmp is the only completion menu. Completing text must not run it, and names of files and folders are untrusted data (`core/ui_input.lua`, `tests/hostile.py`). |

### End-to-end flow
```text
typing ─► blink.cmp (auto_show unless a snippet jump is pending) ─► snippets, lsp, path, buffer (buffer only in comments)
: / @ command line, prompts ─► blink "cmdline" source ─► vim.fn.getcompletion (wrapped in core/ui_input.lua)
     wrapper: every "%", "#", "<" in the text ─► vim.fn.expand(rest of the text) ─► backtick? give nothing : complete
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-7](#cmp-7) | 🔴 | 3, 2, 6 | A file or folder name runs a command through the new `getcompletion()` wrapper: one key in the tree's rename or create prompt | NEW |
| [CMP-8](#cmp-8) | 🟡 | 1 | The Python `__` snippet produces invalid code | NEW |
| [CMP-5](#cmp-5) | 🔵 | 8 | Ranking by kind and label before score; 9999 items | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| CMP-6 typed `%:p:h/` runs backticks | 🟠 Medium | **Fixed**, but the fix brought [CMP-7](#cmp-7) | `ui_input.lua:92-113`. The 8 tests of `test_hostile_cmdline.py` pass. Own runs with 13 further forms (`:gs`, `<cfile>`, `<amatch>`, `vert sb`, `TOhtml`, an unnamed buffer, `$PWD/`, `*/`, `**/`, accepting a completion and typing on) ran nothing. Control: with the wrapper taken out of a copy, `:e %:p:h/` ran the backticks again. |
| CMP-5 | 🔵 Info | CONFIRMED | `autocomplete/setup.lua:26`, `:133-139` unchanged. |

---

## Findings

<a id="cmp-7"></a>
### 🔴 CMP-7 — A file or folder name runs a command through the new `getcompletion()` wrapper
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 2 End-to-end flow, 6 Error handling |
| **Status** | NEW (introduced by the fix of CMP-6) |
| **Location** | `lua/core/ui_input.lua:97-113`, in particular `:99` |

**Evidence** Sandbox, real keys, a file or folder named ``a%:s+^+\=system('id>M')+`` (a legal name; the command only writes a marker):

| Route | Result |
|---|---|
| Tree, cursor on such a **file**, `<F2>` (rename), then one key | **command ran** |
| Tree, cursor on such a **folder**, `n` (create), then one key | **command ran** |
| Command line: `:grep `, then `<C-r>%` (that file is open) or `<C-r><C-a>` (the name is in the text), then another key | **command ran** |
| The same name typed by hand behind `:grep `, then another key | **command ran** |
| `getcompletion()` with `/w/dir/a%:s+…` or `a#:s+…`: stock Neovim | nothing ran |
| `getcompletion()` with the same: this configuration | **command ran** |
| Rename prompt of stock Neovim, and of this configuration without the wrapper | nothing ran |
| Accepting the name from the completion menu (it is escaped) | nothing ran |

**Problem** The wrapper looks for a backtick behind every `%`, `#` and `<` by handing **the rest of the text, modifiers included**, to `vim.fn.expand()`. The modifier `:s?pattern?\=expression?` evaluates the expression. Neovim's own completion expands a shorthand only at the start of an argument; the wrapper does it at any position, so also in the middle of a path or file name. The tree's prompts are pre-filled with names, and `ui_input.lua:79` removes completion only for a backtick.

**Impact** Opening a cloned repository or unpacked archive and starting to rename a file in it, or to create a file in a folder of it, runs a shell command chosen by whoever named the file. A name cannot contain `/`, which limits the command but does not prevent one. The name looks odd, but no confirmation and no `<CR>` is needed.

**Recommendation**
1. Never pass modifiers to `expand()`, and give no completions for a shorthand followed by an expression. Tried on a copy of the configuration: the rename, create and typed cases ran nothing, and the 8 tests of `test_hostile_cmdline.py` passed.
   ```lua
   local function stands_for_backtick(text)
       -- ":s?x?\=...?" holds an expression: never complete such a text
       if text:find("[%%#<]") and text:find("\\=", 1, true) then
           return true
       end
       for start in text:gmatch("()[%%#<]") do
           local rest = text:sub(start)
           -- the shorthand alone, without the modifiers which the text gives it
           local item = rest:match("^##") or rest:match("^%%") or rest:match("^#<?%d*") or rest:match("^<%a+>")
           if item then
               local ok, name = pcall(vim.fn.expand, item == "##" and item or item .. ":p")
               if ok and tostring(name):find("`", 1, true) then
                   return true
               end
           end
       end
       return false
   end
   ```
2. Add this name shape to `SHAPES` in `tests/hostile.py`, so every route which the hostile tests walk gets it.
3. Until fixed: do not rename or create in the tree inside folders you have not looked at.

<a id="cmp-8"></a>
### 🟡 CMP-8 — The Python `__` snippet produces invalid code
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/snippets/python.lua:115` |

**Evidence** Sandbox, the snippet expanded: `def __name__(self, ) -> dtype` followed by the body; `compile()` rejects it with `expected ':'`.

**Problem** The template `"def __{}__(self, {}) -> {}\n\t{}\n\treturn "` has no colon after the return type.

**Impact** Every use of the snippet needs a manual fix.

**Recommendation**
1. `"def __{}__(self, {}) -> {}:\n\t{}\n\treturn "`.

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
- Prompts pre-filled with a name holding a backtick have no completion (`ui_input.lua:78-84`).
- The quick-select keys `<A-0>` to `<A-9>` accept by index (code reading).
- Every other own snippet (Lua and the rest of Python), each choice, expands to the intended text.
- `friendly-snippets` is the owner's fork, pinned by the lock file; its snippets were not reviewed.
