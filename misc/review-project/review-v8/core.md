# Feature: Core editor (startup, options, keymaps, autocmds, backups)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `init.lua`, `indent/markdown.lua`, `lua/core/**` (`ui_input.lua` is judged in [completion](completion.md), `lang_highlight` in [syntax](syntax.md), `line_breaks.lua` with the routes it protects), `lua/plugins/which_key.lua`, `lua/plugins/colorscheme.lua`, `lua/utils/{PluginManager,keymap,utils,tabline,scrolling,constant}.lua` |
| **Assumptions** | A backup keeps the content a file had before a save, the newest 5 different versions per file (comment in `autocmd.lua`). Secrets are not meant to be copied (`global.lua`). Unused Alt keys must not fall through to `<Esc>` plus a command (`core/keymap/init.lua`). Command-line flags keep their stock meaning. Everyday editing (`o`, `O`, `cc`, `==`, `>>`, paste, undo, typing a new line) should behave as stock Neovim unless a comment says otherwise. `smartindent = true` and the other option values are the owner's choices; they are reported only where a defect can be shown. |

### End-to-end flow
```text
init.lua ─► line_breaks (fnameescape refuses CR/LF) ─► pcall(PluginManager ─► lazy ─► plugins)
        └─► core ─► options ─► autocmds (term://, TermOpen, backups, :help) ─► :H ─► vim.ui.input / getcompletion ─► keymaps

new line typed ─► autoindent (stock default) ─► FileType indent script | cindent | smartindent (this config) ─► indent
<A-j> / <A-k> ─► clamp to the buffer ─► :m ─► "==" only where the buffer has an indent rule
:terminal / session restore ─► TermOpen ─► startinsert only for the current terminal and not while a session loads
:w ─► BufWritePre ─► name the backup, UTC (long name: copy it here) ─► write ─► BufWritePost ─► drop repeats, keep 5
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [CORE-30](#core-30) | 🟡 | 1, 10 | `smartindent` indents the line after one that starts with `if`, `for`, `do`, `else`, `while`, and pulls `#` to column 0, in files without an indent script | NEW (owner's option) |
| [CORE-13](#core-13) | 🔵 | 3, 4 | Some secret file names are still copied into the backups | CONFIRMED |
| [CORE-21](#core-21) | 🔵 | 9 | The `term://` override depends on the name of a Neovim-internal group | CONFIRMED |
| [CORE-24](#core-24) | 🔵 | 1, 9 | The option files restate defaults, so `--cmd` settings of those are undone | CONFIRMED |
| [CORE-15](#core-15) | 🔵 | 1 | `<C-h>` is taken in insert mode and in the command line; terminals which send `^H` for Backspace lose it | CONFIRMED, wider |
| [CORE-11](#core-11) | 🔵 | 1 | Silent auto-save, shared clipboard, no undo file, no key to clear search highlight | CONFIRMED |
| [CORE-29](#core-29) | 🔵 | 1 | A line moved up past a closed fold lands inside the folded block | CONFIRMED |
| [CORE-31](#core-31) | 🔵 | 1 | `whichwrap` with `h` and `l`: `5x` near the end of a line also deletes the line break and the next line's start | NEW (owner's option) |
| [CORE-32](#core-32) | 🔵 | 10 | The `TermOpen` guard is also true inside `nvim_buf_call`, so a terminal made that way puts the current buffer in insert mode | NEW |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| CORE-26 `cc` drops indentation, `autoindent` off | 🟡 Low | **Fixed** | `grep autoindent lua` finds no setting; `local_to_buffer.lua` has none. Sandbox, real keys, `.txt`, `.toml`: `cc` then `x` gave `    x`, as `nvim --clean`. In the 12 languages of the battery below `cc`, `o`, `O`, `>>`, `==` equal stock. `test_core.py:570` covers it. Mutant: with `o.autoindent = false` added, the test fails (see [platform](platform.md)). |
| CORE-27 session with a terminal leaves insert mode in the file | 🟡 Low | **Fixed** | `autocmd.lua:101-107` starts insert mode only when `vim.g.SessionLoad ~= 1` and the terminal is the current buffer. Sandbox: file window and terminal window, saved with `persistence.save()`, restored with `<leader>ps`: mode `n`, `dd` removed one line, nothing typed. A new `:terminal` and `:e term://bash` both start in terminal mode (`t`). Mutant with the guard removed: `test_core.py:592` fails. |
| CORE-28 split keys without the space | 🟡 Low | **Fixed** | `windows.lua:19`, `:22` now end in `":vs "` and `":sp "`. Sandbox: `<leader>wvS` left `vs ` on the command line; `new.txt<CR>` opened that file in a second window, `<leader>wsP` and `two.txt` likewise; no `E492`. Mutant with the space removed: `test_core.py:623` fails. |
| CORE-13 | 🔵 Info | CONFIRMED | See below. |
| CORE-21 | 🔵 Info | CONFIRMED | `autocmd.lua:69-93` unchanged. |
| CORE-24 | 🔵 Info | CONFIRMED | Run again, see below. |
| CORE-15 | 🔵 Info | CONFIRMED, wider | See below. |
| CORE-11 | 🔵 Info | CONFIRMED | `global.lua:135`, `:306`; `local_to_buffer.lua:94`; `keymap/common.lua:46-47`. |
| CORE-29 | 🔵 Info | CONFIRMED | Run again, see below. |

---

## Findings

<a id="core-30"></a>
### 🟡 CORE-30 — `smartindent` indents the line after one that starts with `if`, `for`, `do`, `else`, `while`, and pulls `#` to column 0, in files without an indent script
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 10 Language idioms |
| **Status** | NEW. Present before; it only became visible once `autoindent` was back and the tree-sitter indentation was off. `smartindent = true` is the owner's explicit choice, and its comment ("use softtabstop instead") does not describe what it does |
| **Location** | `lua/core/options/local_to_buffer.lua:22` (`smartindent`), `:51` (`cinwords = "if,else,while,do,for,switch"`) |

**Evidence** Sandbox, real keys typed into an empty file (`i`, each line, `<CR>`, then `Z`), plugins' pairs and menu off, compared with `nvim --clean` at the same `shiftwidth`:

| File | Typed lines | This configuration | Stock |
|---|---|---|---|
| `notes.txt` | `if you want this` / `then do it` / `for example` / `do not forget` | each line indented one level more than the one before (`then do it` at 4, `do not forget` at 8) | all at column 0 |
| `COMMIT_EDITMSG` (`gitcommit`) | a body with `for the case ...`, `if it is ...`, `do not crash` | the same staircase | column 0 |
| `f.toml` | `# if you`, `# for the`, `b = {`, `c = 1` | `c = 1` indented (right, after `{`) | column 0 |
| `f.toml`, `f.conf`, `f.ini`, `f.cfg`, `.env`, `notes.txt`, `Dockerfile` | `    key = 1`, then `# note` | `# note` at column 0 | `    # note` |
| `f.conf` | `server {` / `listen 80;` / `location / {` / `root x;` / `}` / `}` | indented by braces | column 0 |

`vim.bo` of those buffers: `indentexpr` empty, `cindent` off, `smartindent` on. With `vim.o.smartindent = false` set in the running session the same typing gave stock results. The `#` and the cinwords rules are those of `:help smartindent`; they apply only where there is neither an `indentexpr` nor `cindent`: here `text`, `gitcommit`, `toml`, `conf`, `dosini`, `csv`, `gitignore`, `dockerfile` and `ps1`. The other languages checked (below) were equal to stock because their own indent script wins.

**Problem** `smartindent` is meant for C-like text. In plain text, commit messages and settings files, a line that begins with a common English word indents the next one, and a comment line starting with `#` loses its indentation.

**Impact** Typing prose, a wrapped commit message (Neovim as `$EDITOR`) or a settings file gives staircase indentation which has to be removed by hand; nothing is lost and it is visible. Workaround: `:set nosmartindent`. Low rather than Medium because the text is plain, the effect is cosmetic and visible, the files are few, and the option is the owner's choice.

**Recommendation**
1. Drop `smartindent` (every language with a real indent rule ignores it), or keep it only for `ps1`, which has no indent script: a `FileType` autocommand with `vim.bo.smartindent = true` for that one. Tried in the running session with `vim.o.smartindent = false`: the typing above matched stock. Not tried as a file change.
2. Add a typing test for a plain-text file (`test_indent.py` has none).

<a id="core-13"></a>
### 🔵 CORE-13 — Some secret file names are still copied into the backups
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:125-128` |

**Evidence** Sandbox, a save of each name after an edit: `.env`, `x.key` and `.npmrc` were not copied; `.git-credentials`, `.pgpass`, `id_ecdsa`, `store.jks`, `secrets.yaml`, `token.json` and `plain.txt` were. The backup folder mode was `0755`. `test_core.py:190` covers the names in the list.

**Problem** `backupskip` is a list of names, which cannot cover every secret.

**Impact** A copy of such a file can outlive the original, outside the folder which protected it. Who can read it depends on the permissions of the home and data folders (not inspected for the real account).

**Recommendation**
1. Add the names you actually edit, e.g. `*/.git-credentials`, `*/.pgpass`, `*/id_ecdsa*`, `*.jks`.

<a id="core-21"></a>
### 🔵 CORE-21 — The `term://` override depends on the name of a Neovim-internal group
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/core/autocmd.lua:69-93` |

**Evidence** Code reading; `:e term://bash` in the sandbox opened a terminal (`buftype=terminal`), and the hostile `term://` tests pass.

**Problem** The handler replaces the autocommand of the group `nvim.terminal` and copies Neovim's parsing of the name.

**Impact** After an upgrade which renames the group or changes the handler, the protection against backticks in folder names could silently stop working.

**Recommendation**
1. Keep, and run the suite after every Neovim upgrade.

<a id="core-24"></a>
### 🔵 CORE-24 — The option files restate defaults, so `--cmd` settings of those are undone
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua` (note 4), e.g. `local_to_buffer.lua:65` |

**Evidence** Sandbox: `--cmd "set nofixeol ignorecase nohlsearch list mouse="` left `fixeol` true, `ignorecase` false, `hlsearch` true, `list` false and `mouse` at `nvic`.

**Problem** An option set to its default undoes a flag or `--cmd`. This is avoided for the options which have a flag; other lines still set a default.

**Impact** Surprises only with lines which change nothing otherwise (`fixendofline` is one which affects file bytes).

**Recommendation**
1. None needed; delete restated defaults when touching those files.

<a id="core-15"></a>
### 🔵 CORE-15 — `<C-h>` is taken in insert mode and in the command line; terminals which send `^H` for Backspace lose it
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED (the insert-mode part is new evidence) |
| **Location** | `lua/core/options/global.lua:183` (`cedit`); `lua/plugins/luasnip/keymap.lua:22` |

**Evidence** Sandbox, insert mode after typing `abc`, byte `0x08` (`^H`): stock Neovim gave `ab`; this configuration left `abc`. Byte `0x7f` (what most terminals send) gave `ab`. `maparg('<C-h>', 'i')` is the LuaSnip choice mapping (`fn_ops.lua:6`). review-v2 measured that `0x08` opens the command-line window.

**Problem** Both mappings are intentional (previous choice of a snippet, `cedit`), but `^H` is Backspace in some terminals, where it now does nothing in insert and select mode and opens the command-line window in the command line.

**Impact** Only on a terminal that sends `^H` for Backspace.

**Recommendation**
1. Keep if your terminals send DEL; else map the choice keys to others.

<a id="core-11"></a>
### 🔵 CORE-11 — Silent auto-save, shared clipboard, no undo file, no key to clear search highlight
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/options/global.lua:135`, `:306`; `lua/core/options/local_to_buffer.lua:94`; `lua/core/keymap/common.lua:46-47` |

**Evidence** Code reading; unchanged. The README lists the clipboard provider as a requirement.

**Problem** Intentional trade-offs: `autowriteall` saves on quit and buffer switch; yanks and deletes go to the system clipboard; no undo file; `<C-l>` moves right, so clearing the search highlight needs `:noh`.

**Impact** Changes are saved which you may have meant to discard (`:q!` still discards); undo history ends with the buffer.

**Recommendation**
1. Keep, or add a key for `:nohlsearch`.

<a id="core-29"></a>
### 🔵 CORE-29 — A line moved up past a closed fold lands inside the folded block
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | CONFIRMED |
| **Location** | `lua/core/keymap/common.lua:3-5`, `:12-31` |

**Evidence** Sandbox: with lines 2-4 closed in a fold and the cursor on line 5, `<A-k>` gave `L1 L2 L3 L5 L4 L6 L7`, between the fold's lines. `:m .-2` in stock Neovim gives the same order.

**Problem** A fold moves as a whole when the cursor is on it, but a neighbouring line does not jump over one.

**Impact** The line stays visible but sits inside the block it was meant to pass. Stock `:m` behaviour; `u` undoes.

**Recommendation**
1. None needed.

<a id="core-31"></a>
### 🔵 CORE-31 — `whichwrap` with `h` and `l`: `5x` near the end of a line also deletes the line break and the next line's start
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic |
| **Status** | NEW (owner's option; present before) |
| **Location** | `lua/core/options/global.lua:430` |

**Evidence** Sandbox, buffer `ab` / `cd` / `ef`, cursor on the last character of line 1, key `3x`: this configuration gave `ad` / `ef`; stock Neovim gave `a` / `cd` / `ef`. `x`, `dl`, `cl`, `yl`, `~`, `r`, `s` and `gUl` on that character were equal to stock.

**Problem** `:help 'whichwrap'` says `h` and `l` are "not recommended" and that with a delete or change operator the line break counts as a character, so a count that reaches past the end of the line joins the next one. Only the counted forms differ.

**Impact** A count larger than the characters left on the line removes the join and some of the next line (`u` restores). It is the option the owner set so that `h` and `l` wrap.

**Recommendation**
1. Keep `<` and `>` and drop `h,l` if the surprise matters; the arrow keys then still wrap.

<a id="core-32"></a>
### 🔵 CORE-32 — The `TermOpen` guard is also true inside `nvim_buf_call`, so a terminal made that way puts the current buffer in insert mode
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 10 Language idioms |
| **Status** | NEW (the guard is new since review-v7's CORE-27 fix) |
| **Location** | `lua/core/autocmd.lua:101-107` |

**Evidence** Sandbox: `:enew`, then `nvim_buf_call(b, function() vim.fn.jobstart("bash", { term = true }) end)` on a new hidden buffer `b`. Afterwards the mode was `i` in the empty buffer. Inside the call `b` is the current buffer, so `args.buf == nvim_get_current_buf()` holds.

**Problem** The guard compares with the current buffer, which `nvim_buf_call` changes for the duration of the call.

**Impact** None found in this configuration: its terminals come from `:terminal`, `:e term://`, session restore and lazy.nvim's own float, which starts insert mode itself. A plugin which makes terminals in a hidden buffer would leave the user in insert mode.

**Recommendation**
1. None needed now. If it matters, also require `vim.api.nvim_get_current_win()` to show `args.buf`.

---

## Checked, no issue found
- Typing, `o`, `O`, `cc`, `>>`, `==`, `gg=G`, paste (`p`, bracketed paste) and undo in Python, Ruby, Java, Bash, YAML, JSON, HTML, Lua, C++, C, PowerShell, CMake, Markdown, CSS, Vim script, TOML, text, Dockerfile, SQL and JavaScript: result equal to `nvim --clean` at the same width in every case except Markdown `=`/`gg=G`, where this configuration keeps the indentation and stock Neovim strips it (`indent/markdown.lua`, an improvement), and the files of [CORE-30](#core-30). Typing was repeated with nvim-autopairs and blink.cmp on in C, C++, Java, Lua, JSON, Python, JavaScript, CSS, HTML and Bash: the indentation of the lines typed was right (the closing brackets which autopairs had already inserted stay below, as the plugin does).
- Line moves: `<A-j>`/`<A-k>` in normal, insert and visual mode on Python, text and a fold; the cursor stays on the moved text in insert mode (`X` typed after the move landed in the right place); one `u` restores the move. `test_core.py:421-575` and `test_indent.py` pass. Whether a moved Python line gets the right level after `==` is the indent script's answer (stock).
- Makefile and Go keep real tabs (their ftplugins set `noexpandtab`), as stock.
- `line_breaks.lua`: the override is still the first line of `init.lua`; its tests pass.
- A first start with a failing, missing or interrupted plugin manager loads the core settings (`test_broken_plugins.py`).
- Backups of symlinked files, long names, unchanged saves, large files, failed writes and future-dated names pass their tests.
- `vim.cmd.edit` and `vim.cmd.diffsplit` with names holding a line break, a carriage return, `|` or a backtick took the name literally (suite).
- Modelines: odd `ft=` values ran nothing (suite).
- The window keys, `<C-w>` removal and `disable_unused_alt_keys` (`common.lua:73-90`) read without finding a problem.
