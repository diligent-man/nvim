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
     wrapper: backtick, "\=", or a shorthand which stands for a name with a backtick ─► nothing, else complete
<Tab> on the menu ─► vim.fn.fnameescape(name) is inserted into the line
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CMP-9](#cmp-9) | 🟠 | 3, 6 | The completion guard misses two shorthand forms: `%:p:h/` in an unnamed buffer runs the folder's name | NEW |
| [CMP-10](#cmp-10) | 🟠 | 3, 1 | A completed name is not escaped for the shell in `:!` and `:terminal` | NEW |
| [CMP-5](#cmp-5) | 🔵 | 8 | Ranking by kind and label before score; 9999 items | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| CMP-7 names run through the wrapper's `expand()` | 🔴 High | **Fixed** | `ui_input.lua:21-45` asks `expand()` with fixed strings only and `:65` refuses `\=`. The 13 tests of `test_hostile_cmdline.py` and the prompt tests pass over all name shapes. Own `strace` runs: names with quotes, braces, `$(...)` or a line break which reach Neovim's shell globbing are escaped, nothing ran. The rewrite opened [CMP-9](#cmp-9). |
| CMP-8 Python `__` snippet | 🟡 Low | **Fixed** | `lua/snippets/python.lua:115` has the colon; `test_expanded_python_snippets_are_valid_code` passes. |
| CMP-5 | 🔵 Info | CONFIRMED | `autocomplete/setup.lua:26`, `:133-139`. |

---

## Findings

<a id="cmp-9"></a>
### 🟠 CMP-9 — The completion guard misses two shorthand forms
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security, 6 Error handling |
| **Status** | NEW (CMP-6 of review-v3 is open again for an unnamed buffer) |
| **Location** | `lua/core/ui_input.lua:69-70` (empty name skipped), `:36-38` (`#<` with digits only) |

**Evidence** Sandbox, a folder whose name holds a backtick command which only writes a marker:

| Where Neovim was started in that folder | Typed, no `<Tab>`, no `<CR>` | Result |
|---|---|---|
| Dashboard | `:e %:p:h/` | **command ran** |
| `n` (New File) on the dashboard | `:e %:p:h/` | **command ran** |
| `:enew` | `:e %:p:h/`, also `%:p/` | **command ran** |
| the same with `#:p:h`, `##`, `<cfile>`, `<sfile>`, `<amatch>` | | nothing ran |
| `getcompletion("e #<-1/", ...)` with such a name in the old files (not typed) | | **command ran** |

**Problem**
1. For an unnamed buffer `expand("%")` is empty, and `:70` skips an empty name. Neovim still expands `%:p:h` there, to the current folder.
2. `#<-1` counts from the end of the old files; the pattern `#<(%d+)` does not match it.

**Impact** In a cloned or unpacked folder with such a name, completing the usual "file next to this one" idiom from an empty buffer runs a command. It needs the typed text, not just one key. The second form is exotic.

**Recommendation** (tried on a copy: the typed cases ran nothing, and the tests of `test_hostile_cmdline.py` passed)
1. Drop `name ~= "" and` in `:70`: `fnamemodify("", ":p")` is the current folder.
2. Check all old files for any `#<`:
   ```lua
   if text:find("#<", 1, true) then
       table.insert(names, table.concat(vim.v.oldfiles, "\n"))
   end
   ```
3. Add the unnamed-buffer case to `test_typed_command_lines`.

<a id="cmp-10"></a>
### 🟠 CMP-10 — A completed name is not escaped for the shell in `:!` and `:terminal`
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security, 1 Business logic |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/autocomplete/setup.lua:166` (`cmdline = {}`: blink's command-line completion with its defaults); blink.cmp `sources/cmdline/init.lua` (`new_text = vim.fn.fnameescape(completion)`) |

**Evidence** Sandbox, real keys, typed the start of the name, `<Tab>`, `<CR>`:

| File name | Command | Stock Neovim inserts | This configuration inserts | Result here |
|---|---|---|---|---|
| `yy&id>M` | `:!cat ` | `yy\&id\>M` | `yy&id>M` | **command ran** |
| `zz;id>M` | `:!cat `, `:terminal cat ` | `zz\;id\>M` | `zz;id>M` | **command ran** |
| `zz (1).txt` | `:!cat ` | `zz\ \(1\).txt` | `zz\ (1).txt` | shell syntax error |

**Problem** Neovim's own `<Tab>` escapes a name for the shell in these commands. blink.cmp takes over `<Tab>` and escapes only for Ex, so `;`, `&`, `(`, `)` and `>` stay active.

**Impact** `:!git add <Tab>` or `:!cat <Tab>` in an untrusted folder can run a command carried in a file name. The name is visible on the line before `<CR>`. Harmless names with brackets break the command.

**Recommendation**
1. Escape the items of the `cmdline` source for shell commands. Tried on a copy: `:!` and `:terminal` then inserted what stock Neovim inserts and nothing ran; `:e` was unchanged.
   ```lua
   sources = {
       providers = {
           cmdline = {
               transform_items = function(_, items)
                   local ok, parsed = pcall(vim.api.nvim_parse_cmd, vim.fn.getcmdline(), {})
                   local shell = ok and (parsed.cmd == "!" or parsed.cmd == "terminal"
                       or ((parsed.cmd == "read" or parsed.cmd == "write") and (parsed.args[1] or ""):sub(1, 1) == "!"))
                   for _, item in ipairs(shell and items or {}) do
                       if item.textEdit then
                           item.textEdit.newText = item.textEdit.newText:gsub("[;&()<>]", "\\%0")
                       end
                   end
                   return items
               end,
           },
       },
   },
   ```
2. Add a test with a name such as `yy&id>M` (no shape of `tests/hostile.py` is completed into a shell command).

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
- Prompts pre-filled with a name holding a backtick have no completion (`ui_input.lua:83-91`); tree rename and create with every name shape ran nothing (`test_hostile_prompts.py`).
- blink.cmp's other callers of `expand()` (path source, snippet variables) use fixed strings.
- The quick-select keys `<A-0>` to `<A-9>` accept by index (code reading).
- Every own snippet expands to the intended text (suite for Python; Lua unchanged since review-v4).
- `friendly-snippets` is the owner's fork, pinned by the lock file; its snippets were not reviewed.
- A name holding a line break and an Ex command, completed after `:e`, `:tabe`, `:sp` or `:source` and run with `<CR>`, ran nothing: the inserted text stops at the break (sandbox).
