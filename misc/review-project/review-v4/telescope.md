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
| [TEL-2](#tel-2) | 🔵 | 8 | First use of the project picker blocks while it scans the source tree | CONFIRMED |
| [TEL-12](#tel-12) | 🔵 | 9 | The name protection replaces private functions of pinned plugins | CONFIRMED |
| [TEL-13](#tel-13) | 🔵 | 1, 4 | `<CR>` in the buffer-commits picker overwrites the file with the old revision | NEW |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| TEL-11 YAML entry without a key crashes | 🟡 Low | **Fixed** | `find_yaml_node.lua:12` handles a missing key. Own runs of `<leader>fy` with an empty key, a block key, a two-line key, a flow-mapping key and a half-typed file: the picker opened each time. |
| TEL-2 project scan | 🔵 Info | CONFIRMED | Measured again, see below. |
| TEL-12 private functions | 🔵 Info | CONFIRMED | `literal_names.lua:19`, `:43`, `:65`. |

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

**Evidence** Measurement, sandbox, about 61,000 folders under `SOURCE_ROOT`: the first `<leader>fp` took 2.15 s, the second 0.10 s. Startup does not scan. Relative comparison only.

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
### 🔵 TEL-13 — `<CR>` in the buffer-commits picker overwrites the file with the old revision
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 1 Business logic, 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/keymap/nvim.lua:39` (`<leader>fgb`); `setup.lua:268-270` |

**Evidence** Sandbox: a file with an uncommitted line, `<leader>fgb`, `<CR>`: the file held the committed text again, with no question and no message.

**Problem** This is Telescope's default action for `git_bcommits` (`git checkout <commit> -- <file>`). The picker opens in normal mode, so one `<CR>` is enough. The configuration replaces only the new-tab action.

**Impact** Uncommitted changes of that file are lost; the backups hold earlier versions, not necessarily this one.

**Recommendation**
1. If you use the picker only to look, map `<CR>` in `git_bcommits` to the diff action.

---

## Checked, no issue found
- `live_multigrep` passes pattern and glob with `-e` and `-g` in an argument list; without `rg` it warns.
- Files named ``%:s+^+\=…`` (the shape of [CMP-7](completion.md#cmp-7)): find files, git status, file browser and the tree opened them without running anything.
- The hostile-name tests of the project picker, file browser and git pickers pass.
- File browser create, rename, move, copy and delete keys are disabled.
- The preview skips files over 25 MB.
- Real `rg` was not exercised: it is not installed as a program on this machine.
