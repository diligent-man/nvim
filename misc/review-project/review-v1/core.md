# Feature: Core editor (startup, options, keymaps, autocmds)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `lua/core/**`, `lua/plugins/which_key.lua` (its `<C-w>` mapping), `lua/plugins/colorscheme.lua`, `lua/utils/tabline.lua`, `lua/utils/scrolling.lua`, `lua/utils/utils.lua` |
| **Assumptions** | Backups are meant to keep at most 5 copies per file (`MAX_NUM_BAK_FILES` and the autocmd's `desc`). `<C-w>` built-ins are meant to be disabled (comment in `which_key.lua`). `:H` and the `CmdlineLeave` hook are meant to act on `:h` / `:help` only (their `desc`). |

### End-to-end flow
```text
init.lua ─► utils.PluginManager ─► lazy bootstrap ─► plugin specs ─► colorscheme + highlights
        └─► core ─► options ─► autocmds ─► :H ─► keymaps ─► spell setup ─► Java highlight

:w ─► BufWritePre ─► python3 list_dir(backupdir) ─► prune ─► set 'backupext' ─► Neovim writes backup
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-1](#core-1) | 🔴 | 3 | A crafted file name runs code through `titlestring` | NEW |
| [CORE-2](#core-2) | 🔴 | 1, 10 | `<C-w>` inserts a `P` line, which is then saved | NEW |
| [CORE-3](#core-3) | 🟠 | 1, 3, 4 | Backups are never pruned and same names collide | NEW |
| [CORE-4](#core-4) | 🟠 | 1, 4 | Pruning order is not chronological | NEW |
| [CORE-5](#core-5) | 🟠 | 1 | Commands and searches starting with `h` open help tabs | NEW |
| [CORE-6](#core-6) | 🟡 | 1, 5, 6, 10 | Spell-file linking never works | NEW |
| [CORE-7](#core-7) | 🟡 | 1 | `<leader>qq` / `<leader>qa` fail in visual mode | NEW |
| [CORE-8](#core-8) | 🟡 | 9, 10 | `silent` is dropped from every mapping loop | NEW |
| [CORE-9](#core-9) | 🟡 | 1 | Window title never updates and can read `nil` | NEW |
| [CORE-10](#core-10) | 🟡 | 4 | Swap, undo and view paths contain `nvim/nvim` | NEW |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no key to clear search highlight | NEW |

---

## Findings

<a id="core-1"></a>
### 🔴 CORE-1 — A crafted file name runs code through `titlestring`
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:153`, `lua/utils/utils.lua:34-48` |

**Evidence** (temporary TUI test in a sandbox). Created a file named `%{writefile([],'PWNED_TITLE')}.txt` and ran `nvim <that file>`. The marker file `PWNED_TITLE` was created.

**Problem** `make_title_str()` pastes the absolute path of the first file into `titlestring`. That option is parsed as a status line format, so `%{...}` in a file name is evaluated as a Vimscript expression.

**Impact** Opening an untrusted file by name (argument, tab completion, `nvim *`) runs any command as you.

**Recommendation**
1. Stop building the path in Lua. Use the built-in item, which is not re-evaluated: `o.titlestring = make_title_prefix():gsub("%%", "%%%%") .. " --- %F"`. This also fixes [CORE-9](#core-9).

<a id="core-2"></a>
### 🔴 CORE-2 — `<C-w>` inserts a `P` line, which is then saved
| | |
|---|---|
| **Severity** | High |
| **Categories** | 1 Business logic, 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/plugins/which_key.lua:4` |

**Evidence** (temporary TUI test, full config with which-key loaded). On a file containing `alpha` / `beta`: searched `/alpha`, pressed `<C-w>`, waited 3 s. Buffer became `P` / `alpha` / `beta`, in insert mode. After `<Esc>:q` the file on disk was `P\nalpha\nbeta\n`. Without an earlier search, nothing happened.

**Problem** The mapping's right side is `"NOP"`, not `"<NOP>"`, so it types `N` (previous search), `O` (open a line above), `P` (the letter). `N` fails when there is no search pattern, which hides the bug in a fresh session.

**Impact** Pressing `<C-w>` alone, or typing an unmapped `<C-w>` sequence too slowly, adds text to your file. `autowriteall` ([CORE-11](#core-11)) then saves it on quit without asking.

**Recommendation**
1. Change the line to `keymap("n", "<C-w>", "<Nop>")`.

<a id="core-3"></a>
### 🟠 CORE-3 — Backups are never pruned and same names collide
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 4 Transactions & data, 1 Business logic, 3 Security |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:95-135`, `lua/core/options/global.lua:117-121` |

**Evidence** (temporary TUI tests).
- 8 writes of `a.txt` left **8** backups (limit is 5). Names were `a.txt.<timestamp>.bak`, with no directory part.
- Wrote `one/a.txt` then `two/a.txt` within one second. Only one backup remained, holding `TWO original`. The `one/a.txt` backup was overwritten.
- Editing `.env` left a `.env.<timestamp>.bak` copy in the backup folder.
- On the reviewed machine the folder held 11 files, none yet over the limit.

**Problem** Pruning searches for the full path with `/` replaced by `%`. Neovim only writes such names when the `backupdir` entry ends in `//`; this one ends in `/`. The match never succeeds.

**Impact** Every saved version of every file, including secrets, stays in `stdpath("data")/backup` indefinitely. Files with the same name share one namespace.

**Recommendation**
1. Fix [CORE-4](#core-4) first. Fixing only the match would start deleting the wrong files.
2. Set `o.backupdir = std_path.data .. "/backup//"`, and match each name exactly (`^<encoded path>%.%d%-%d+%-%d+%.bak$`), not as a substring.
3. Skip sensitive files with `o.backupskip:append({ "*/.env*", "*.pem", "*.key" })`.
4. Take the path from the autocmd's `args.match`, and create the folder with `vim.fn.mkdir(dir, "p")`.

<a id="core-4"></a>
### 🟠 CORE-4 — Pruning order is not chronological
| | |
|---|---|
| **Severity** | Medium (latent behind CORE-3) |
| **Categories** | 4 Transactions & data, 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:126`, `:134` |

**Evidence** (temporary script reproducing the name format and the descending string sort). Kept-as-newest order: `31 Jan`, then `16 Dec`, then `01 Feb` (all 2026).

**Problem** The timestamp is `weekday-DDMMYY-HHMMSS`. Sorting these strings orders by weekday, then day of month.

**Impact** Once pruning matches, it deletes recent backups and keeps old ones.

**Recommendation**
1. Use a sortable format: `os.date("%Y%m%d-%H%M%S")`.
2. Delete or rename the old-format files once, so the two formats are not sorted together.

<a id="core-5"></a>
### 🟠 CORE-5 — Commands and searches starting with `h` open help tabs
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/autocmd.lua:142-189` |

**Evidence** (temporary TUI test). Each of these opened an extra help tab: `/hello`, `/highlight`, `/history`, `?he`, `:hi`, `:history`, `:h` then `<Esc>`, `/hash` then `<Esc>`. `:h motion` also opens a new tab, as intended.

**Problem** The pattern `h[elp]*`, followed by an optional space and a topic, matches any single word beginning with `h`. The autocmd also fires for searches and for aborted command lines.

**Impact** Ordinary searches and `:hi` / `:history` pull you into an unrelated help tab.

**Recommendation**
1. Delete the autocmd and use `:H`, which already exists.
2. If you keep it: return early unless `vim.fn.getcmdtype() == ":"` and `not vim.v.event.abort`, and require a space: `^h%a*%s+(%S+)$` with the command word checked against `h`, `he`, `hel`, `help`.

<a id="core-6"></a>
### 🟡 CORE-6 — Spell-file linking never works
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1, 5 Concurrency, 6 Error handling, 10 |
| **Status** | NEW |
| **Location** | `lua/core/spellcheck.lua:16-55`, `py/fs.py:18-19` |

**Evidence** With an empty `HOME`, two startups left `~/.vim/spell` with mode `0o1565` (`dr-xrw-r-t`) and **no entries**. The reviewed machine's real `~/.vim/spell` has the same mode. `~/.vim` is not on Neovim's `runtimepath`.

**Problem** `mode: int = 0x777` is hexadecimal (octal `3567`), so the owner cannot write into the folder. `make_dirs` and `make_symlink` also run concurrently with no ordering, and errors are discarded. Even with links in place, Neovim would not read that folder.

**Impact** A process or two on every startup for no effect, and an oddly-permissioned folder in your home.

**Recommendation**
1. Delete `core/spellcheck.lua`. Neovim already reads `$VIMRUNTIME/spell`.
2. Run `chmod u+w ~/.vim/spell` and remove the folder.

<a id="core-7"></a>
### 🟡 CORE-7 — `<leader>qq` / `<leader>qa` fail in visual mode
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/keymap/common.lua:13-14` |

**Evidence** `V` then `<leader>qq`: Neovim stayed open with `E16: Invalid range` (`qa` uses the same form; not run separately).

**Problem** `:` in visual mode prefills `'<,'>`.

**Impact** The key does nothing but raise an error.

**Recommendation**
1. Use `<Cmd>q<CR>` and `<Cmd>qa<CR>`.

<a id="core-8"></a>
### 🟡 CORE-8 — `silent` is dropped from every mapping loop
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 10 Language idioms, 9 Design |
| **Status** | NEW |
| **Location** | `lua/core/keymap/common.lua:36`, `windows.lua:170`, `toggling.lua:17`; same pattern in the telescope, tree, todo, markview, luasnip, agentic and LSP keymap files |

**Evidence** `maparg()` reported `silent = 0` for `<leader>wsp`, `<leader>tS`, `<leader>fff`.

**Problem** `vim.keymap.set` takes four arguments. `keymap(modes, lhs, rhs, other, OPTS)` passes `OPTS` as an ignored fifth.

**Impact** `:` mappings echo on the command line; the shared options have no effect. (Do not simply add `silent` to `<leader>wv<S-s>` / `ws<S-p>`, which must show the command line.)

**Recommendation**
1. Merge before calling: `keymap(modes, lhs, rhs, vim.tbl_extend("force", OPTS, other))`, in one shared helper.

<a id="core-9"></a>
### 🟡 CORE-9 — Window title never updates and can read `nil`
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:153`, `lua/utils/utils.lua:42` |

**Evidence** After `:e second.txt`, the title still showed `first.txt`. With a Debian-style kernel string, the format yields `host (Linux-nil)`.

**Problem** The title is computed once at startup, and the version pattern expects Ubuntu's `~` form.

**Impact** Misleading window title.

**Recommendation**
1. Use `%F` as in [CORE-1](#core-1), and default the version part to `""`.

<a id="core-10"></a>
### 🟡 CORE-10 — Swap, undo and view paths contain `nvim/nvim`
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:94`, `:417`, `:422` |

**Evidence** `~/.local/state/nvim/nvim/swap` exists on the reviewed machine.

**Problem** `stdpath("state")` already ends in `nvim`.

**Impact** Unexpected location; default swap recovery tooling and cleanup look elsewhere.

**Recommendation**
1. Remove the extra `/nvim`. Check for leftover swap files in the old folder first.

<a id="core-11"></a>
### 🔵 CORE-11 — Silent auto-save, shared clipboard, no key to clear search highlight
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/core/options/global.lua:130`, `:301`; `lua/core/keymap/common.lua:17-20` |

**Evidence** Code reading; auto-save was also observed in [CORE-2](#core-2).

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch without asking; every yank and delete goes to the system clipboard (including copied secrets); `<C-l>` now moves right, so no key clears `hlsearch`.

**Impact** Unwanted edits are persisted easily.

**Recommendation**
1. Keep if intended. Otherwise set `autowriteall = false` and map a key to `:nohlsearch`.

---

## Checked, no issue found
- `scrolloff` / `sidescrolloff` follow the window size (8 of 43 lines, 24 of 160 columns).
- The tab line escapes `%` in file names (`q%1.txt`).
- `:H`, the yank highlight and the Java static-final highlight were reviewed by reading only.
