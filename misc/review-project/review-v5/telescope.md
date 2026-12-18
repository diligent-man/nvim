# Feature: Search (Telescope)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/telescope/**`, and the third-party calls this config reaches with file and folder names (telescope-project, telescope-file-browser, plenary) |
| **Assumptions** | A file or folder name is untrusted data and must never be run (`utils/literal_names.lua`). Projects live under `$HOME/$SOURCE_ROOT` (`README.md`). The project scan depth of 20 is the owner's choice. |

### End-to-end flow
```text
startup ─► config ─► literal_names (overrides) ─► keymaps ─► setup ─► load fzf, emoji, file_browser
<leader>fp ─► project picker ─► <CR> / <C-b> / <C-p> / <C-s> ─► change_project_dir ─► vim.fn.chdir
<leader>fg* / file_browser ─► plenary.job(cwd, taken literally) ─► git
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TEL-14](#tel-14) | 🔴 | 3, 2 | Opening a name with a line break from a picker runs the rest of the name | NEW |
| [TEL-2](#tel-2) | 🔵 | 8 | First use of the project picker blocks while it scans the source tree | CONFIRMED |
| [TEL-12](#tel-12) | 🔵 | 9 | The name protection replaces private functions of pinned plugins | CONFIRMED |
| [TEL-13](#tel-13) | 🔵 | 1, 4 | `<CR>` in the commit pickers checks out without asking | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| TEL-2 project scan | 🔵 Info | CONFIRMED | Measured again, see below. |
| TEL-12 private functions | 🔵 Info | CONFIRMED | `literal_names.lua:19`, `:43`, `:65`. |
| TEL-13 buffer-commits `<CR>` | 🔵 Info | CONFIRMED | Run again; the repository-commits picker behaves alike. |

---

## Findings

<a id="tel-14"></a>
### 🔴 TEL-14 — Opening a name with a line break from a picker runs the rest of the name
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 2 End-to-end flow |
| **Status** | NEW (present before; missed) |
| **Location** | `lua/plugins/telescope/keymap/nvim.lua:25,27,40`; `lua/plugins/telescope/utils/literal_names.lua` (where the other name protections are); `telescope.nvim` `actions/set.lua` (`edit`: `pcall(vim.cmd, string.format("%s %s", command, fnameescape(filename)))`) |

**Evidence** Sandbox, real keys. A file or folder named `x<line break>lua(io.open)(string.char(...))--`; the payload writes a marker.

| Route | Result |
|---|---|
| Recent files (`<leader>ffb`), `<CR>` or `<C-t>` | **command ran** |
| Git status (`<leader>fgs`), `<CR>` or `<C-t>` | **command ran** |
| `:Telescope file_browser`, `<CR>` or `<C-t>` on the file | **command ran** |
| Project picker (`<leader>fp`), `<C-t>` on the folder | **command ran** |
| Recent files, split keys `<C-v>s` or `<C-s>p` | **command ran** |
| Recent files, `<C-o>` | nothing |

`fnameescape` puts a backslash before the line break, but `vim.cmd` still ends the command there.

**Problem** Telescope builds the command as text. `literal_names.lua` replaces the other such places, not this one, and the hostile-name tests of the pickers use no name with a line break.

**Impact** Code of the attacker's choice runs as the user when such a file is picked in a cloned or unpacked project. Git stores the name. The diagnostics and LSP pickers use the same function (read in the code, not run). Find files and grep are not affected: they read names line by line, so such a name is split into harmless pieces.

**Recommendation**
1. Add the `fnameescape` override of [SES-8](sessions-and-chat.md#ses-8), step 1. Tried on a copy of the configuration: the recent files, git status, file browser and project picker routes above (not the split keys) then ran nothing, and the whole suite still passed (322).
2. Add a line-break shape which needs no backtick to `tests/hostile.py`, and use it in the picker tests, not only in the typed ones.

<a id="tel-2"></a>
### 🔵 TEL-2 — First use of the project picker blocks while it scans the source tree
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/setup.lua:133`; scan in `telescope-project.nvim` |

**Evidence** Measurement, sandbox, about 62,000 folders under `SOURCE_ROOT`: the first `<leader>fp` took 2.22 s, the second 0.05 s. Startup does not scan. Relative comparison only.

**Problem** The scan is synchronous and walks everything down to the depth of 20, which is the owner's documented choice.

**Impact** A pause on first use which grows with the source tree.

**Recommendation**
1. Keep. If the pause becomes annoying, lower the depth.

<a id="tel-12"></a>
### 🔵 TEL-12 — The name protection replaces private functions of pinned plugins
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/utils/literal_names.lua:19`, `:43`, `:65` |

**Evidence** Code reading.

**Problem** `Job._create_uv_options`, `change_project_dir` and `to_absolute_path` are internals; the plugins are pinned and the comment asks to re-check them.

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
| **Location** | `lua/plugins/telescope/keymap/nvim.lua:38-39` (`<leader>fgc`, `<leader>fgb`); `setup.lua:268-270` |

**Evidence** Sandbox:
- `<leader>fgb`, `<CR>` on a file with an uncommitted line: the file held the committed text again, with no question.
- `<leader>fgc`, `<C-j>`, `<CR>`: the repository was left on a detached HEAD at the older commit.

**Problem** These are Telescope's default actions (`git checkout`). The pickers open in normal mode, so one `<CR>` is enough. The configuration replaces only the new-tab action.

**Impact** Uncommitted changes of the file are lost (`fgb`); the work tree moves to another commit (`fgc`). The backups hold earlier versions, not necessarily this one.

**Recommendation**
1. If you use the pickers only to look, map `<CR>` in `git_bcommits` to the diff action and in `git_commits` to nothing.

---

## Checked, no issue found
- The hostile-name tests of find files, recent files, buffers, git status, the project picker and the file browser pass over all their name shapes (none with a line break, see [TEL-14](#tel-14)).
- `utils.path_expand`, the fallback of `to_absolute_path`, expands only a text which starts with `%`, `#` or `<`; project paths are absolute.
- `live_multigrep` passes pattern and glob with `-e` and `-g` in an argument list; without `rg` it warns.
- File browser create, rename, move, copy and delete keys, and the project picker's editing keys, are disabled.
- The YAML symbol picker handles entries without a key (test).
- The preview skips files over 25 MB.
- Real `rg` was not exercised: it is not installed as a program on this machine.
- The buffers picker switches by buffer number (`buffer %d`), so it names no file (read in the code).
