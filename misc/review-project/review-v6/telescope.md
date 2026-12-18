# Feature: Search (Telescope)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/telescope/**`, and the third-party calls this config reaches with file and folder names (telescope.nvim, telescope-project, telescope-file-browser, plenary) |
| **Assumptions** | A file or folder name is untrusted data and must never be run (`utils/literal_names.lua`, `core/line_breaks.lua`). Projects live under `$HOME/$SOURCE_ROOT` (`README.md`). The project scan depth of 20 is the owner's choice. |

### End-to-end flow
```text
startup ─► config ─► literal_names (overrides) ─► keymaps ─► setup ─► load fzf, emoji, file_browser
<leader>fp ─► project picker ─► <CR> / <C-b> / <C-p> / <C-s> ─► change_project_dir ─► vim.fn.chdir
<leader>fg* / file_browser ─► plenary.job(cwd, taken literally) ─► git
commit pickers ─► <C-t> ─► "tabedit " .. name  (replaced for git_bcommits, not for git_bcommits_range)
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TEL-15](#tel-15) | 🟠 | 3 | `<C-t>` in `git_bcommits_range` runs backticks in the file's name | NEW |
| [TEL-2](#tel-2) | 🔵 | 8 | First use of the project picker blocks while it scans the source tree | CONFIRMED |
| [TEL-12](#tel-12) | 🔵 | 9 | The name protection replaces private functions of pinned plugins | CONFIRMED |
| [TEL-13](#tel-13) | 🔵 | 1, 4 | `<CR>` in the commit pickers checks out without asking | CONFIRMED |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| TEL-14 a line break in a picked name runs code | 🔴 High | **Fixed** | `core/line_breaks.lua` makes `fnameescape` refuse such a name. Own run: Recent files with `<C-v>s`, `<C-s>p` and `<C-t>` ran nothing and showed the error. The other routes are covered by `test_line_breaks.py`; without the `require` on a copy, 8 of its 14 tests fail. |
| TEL-2 project scan | 🔵 Info | CONFIRMED | Measured again, see below. |
| TEL-12 private functions | 🔵 Info | CONFIRMED | `literal_names.lua:19`, `:43`, `:65`. |
| TEL-13 buffer-commits `<CR>` | 🔵 Info | CONFIRMED | Run again, see below. |

---

## Findings

<a id="tel-15"></a>
### 🟠 TEL-15 — `<C-t>` in `git_bcommits_range` runs backticks in the file's name
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/telescope/setup.lua:268-270` (only `git_bcommits` gets the replacement); `lua/plugins/telescope/utils/literal_names.lua:103-118`; telescope.nvim `builtin/__git.lua:180-185` (`vim.cmd("tabedit " .. ...)`), `:211` (`git.bcommits_range`) |

**Evidence** Sandbox. A committed file whose name is ``bt`id>marker` `` (the command only writes a marker), opened literally:

| Picker | Key | Result |
|---|---|---|
| `:Telescope git_bcommits_range` | `<C-t>` | **command ran** |
| `:Telescope git_bcommits` | `<C-t>` | nothing |

With the fix below on a copy: nothing ran.

**Problem** Both pickers share one function in telescope.nvim which builds `tabedit <name>` without escaping. The configuration replaces the action for `git_bcommits` only.

**Impact** In a cloned or unpacked repository with such a file, the new-tab key of this picker runs a command as the user. No key of this configuration opens the picker: it has to be called by name, which limits the reach. The picker is the plugin's, not stock Neovim.

**Recommendation**
1. Give the range picker the same replacement (tried on a copy, the whole suite passed, 361):
   ```lua
   git_bcommits_range = {
       attach_mappings = literal_names.diff_in_new_tab
   },
   ```
2. Add it to the picker test which covers `git_bcommits`.

<a id="tel-2"></a>
### 🔵 TEL-2 — First use of the project picker blocks while it scans the source tree
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/setup.lua:133`; scan in `telescope-project.nvim` |

**Evidence** Measurement, sandbox, 62,440 folders under `SOURCE_ROOT`: the first `<leader>fp` took 2.32 s, the second 0.05 s. Startup does not scan. Relative comparison only.

**Problem** The scan is synchronous and walks everything down to the depth of 20, which is the owner's choice.

**Impact** A pause on first use which grows with the source tree.

**Recommendation**
1. None needed. This is intentional.

<a id="tel-12"></a>
### 🔵 TEL-12 — The name protection replaces private functions of pinned plugins
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/utils/literal_names.lua:19`, `:43`, `:65`, `:106-118` |

**Evidence** Code reading.

**Problem** `Job._create_uv_options`, `change_project_dir`, `to_absolute_path` and a telescope action are replaced; the plugins are pinned and the comment asks to re-check them.

**Impact** An update can silently remove the protection. The hostile-name tests would show it.

**Recommendation**
1. Keep, and run the suite after every plugin update.

<a id="tel-13"></a>
### 🔵 TEL-13 — `<CR>` in the commit pickers checks out without asking
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/keymap/nvim.lua:38-39` (`<leader>fgc`, `<leader>fgb`) |

**Evidence** Sandbox:
- `<leader>fgb`, `<CR>` on a file with an uncommitted line: the line was gone, with no question.
- `<leader>fgc`, `<C-j>`, `<CR>`: the repository was left on a detached HEAD.

**Problem** These are Telescope's default actions (`git checkout`). The pickers open in normal mode, so one `<CR>` is enough.

**Impact** Uncommitted changes of the file are lost (`fgb`); the work tree moves to another commit (`fgc`).

**Recommendation**
1. If you use the pickers only to look, map `<CR>` in `git_bcommits` to the diff action and in `git_commits` to nothing.

---

## Checked, no issue found
- The hostile-name tests of find files, recent files, buffers, git status, the project picker and the file browser pass.
- `:Telescope tags` with a tags file whose file name is an expression, including the `<C-p>` preview: nothing ran.
- The LSP pickers run a name through an unescaped `vim.cmd` only when `jump_type` is passed, which no mapping here does (read in the plugin, not run).
- The YAML symbol picker works on a file.
- `live_multigrep` passes pattern and glob with `-e` and `-g` in an argument list; without `rg` it warns.
- File browser create, rename, move, copy and delete keys, and the project picker's editing keys, are disabled.
- Real `rg` was not exercised: it is not installed as a program on this machine.
