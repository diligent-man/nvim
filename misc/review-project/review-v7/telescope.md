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
commit pickers ─► <C-t> ─► new tab of the compared buffer (no command names the file)
LSP pickers with "jump_type" ─► vim.cmd replaced by one which escapes the name
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TEL-2](#tel-2) | 🔵 | 8 | First use of the project picker blocks while it scans the source tree | CONFIRMED |
| [TEL-12](#tel-12) | 🔵 | 9 | The name protection replaces private functions of pinned plugins | CONFIRMED |
| [TEL-13](#tel-13) | 🔵 | 1, 4 | `<CR>` in the commit pickers checks out without asking | CONFIRMED |

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| TEL-15 `<C-t>` in `git_bcommits_range` runs backticks | 🟠 Medium | **Fixed** | `telescope/setup.lua:271-273`. Sandbox, a committed file named with backticks, both pickers and `<C-t>`: a second tab opened and no marker appeared. `tests/test_hostile_jobs.py` covers the range picker. |
| TEL-2 project scan | 🔵 Info | CONFIRMED | Measured again, see below. |
| TEL-12 private functions | 🔵 Info | CONFIRMED | `literal_names.lua:19`, `:43`, `:65`, `:107`, `:121`. |
| TEL-13 commit pickers `<CR>` | 🔵 Info | CONFIRMED | Run again, see below. |

---

## Findings

<a id="tel-2"></a>
### 🔵 TEL-2 — First use of the project picker blocks while it scans the source tree
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 8 Performance |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/telescope/setup.lua:133`; scan in `telescope-project.nvim` |

**Evidence** Measurement, sandbox (tmpfs), 20,200 folders under `SOURCE_ROOT`: the first `<leader>fp` took 0.36 s, the second 0.05 s. review-v6 measured 2.32 s for 62,440. Relative comparison only.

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
| **Location** | `lua/plugins/telescope/utils/literal_names.lua:19`, `:43`, `:65`, `:107`, `:121-133` |

**Evidence** Code reading.

**Problem** `Job._create_uv_options`, `change_project_dir`, `to_absolute_path`, a telescope action and the `vim` seen by `builtin/__lsp.lua` are replaced; the plugins are pinned and the comment asks to re-check them.

**Impact** An update can silently remove the protection. The hostile-name tests would show it for the routes they walk.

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
- The hostile-name tests of find files, recent files, buffers, git status, the commit pickers, the project picker and the file browser pass.
- `<leader>flg` and `<leader>Ct` in three hostile folders, with a stand-in `rg` program: it ran in that folder and no marker appeared. (Real `rg` is not installed as a program here.)
- `<C-p>` preview in `git_status` leaves the picker in normal mode.
- The YAML symbol picker: entries without a key are skipped, a non-YAML buffer is refused (reading, tests).
- File browser create, rename, move, copy and delete keys, and the project picker's editing keys, are disabled.
