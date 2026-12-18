# Feature: Search (Telescope)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/telescope/**`, and the third-party calls this config reaches with file and folder names (telescope-project, telescope-file-browser, plenary) |
| **Assumptions** | A file or folder name is untrusted data and must never be run (`utils/literal_names.lua`). Projects live under `$HOME/$SOURCE_ROOT`. The project scan depth of 20 is the owner's choice. |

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
| [TEL-11](#tel-11) | 🟡 | 6 | The YAML symbols picker crashes on a mapping entry without a key | NEW |
| [TEL-2](#tel-2) | 🔵 | 8 | First use of the project picker blocks while it scans the source tree | DOWNGRADED |
| [TEL-12](#tel-12) | 🔵 | 9 | The name protection replaces private functions of pinned plugins | NEW |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| TEL-7 folder name run on change of folder | 🔴 High | **Fixed** | `utils/literal_names.lua:43` uses `vim.fn.chdir`; `setup.lua:206`, `:236` map the replacement for `<M-]>`. Own run with three name shapes the suite does not use (a newline; backtick with braces and spaces; `%`, `!`, `\|`): project picker, file browser and tree ran nothing. The suite's hostile-name tests pass. |
| TEL-8 backticks in the current folder's name | 🔴 High | **Fixed** | `literal_names.lua:19` passes a job's folder literally. Own run of `<leader>fgs`, `fgc`, `fgb`, `fff` in the same folders created no marker. |
| TEL-2 scan depth 99 | 🟡 Low | Owner decision, Info | See [TEL-2](#tel-2). |
| TEL-9 missing `rg` | 🟡 Low | **Fixed** | `multigrep.lua:8-11` warns and returns; own run showed a warning for `<leader>flg` and `<leader>Ct`; `test_searches_without_ripgrep_say_so` passes. |
| TEL-10 no hostile folder tests | 🟡 Low | **Fixed** | `tests/test_hostile_names.py` (45 tests, all pass) covers the project picker, file browser, git pickers and more. What it does not cover is [CMP-6](completion.md#cmp-6) and [SES-7](sessions-and-chat.md#ses-7). |

---

## Findings

<a id="tel-11"></a>
### 🟡 TEL-11 — The YAML symbols picker crashes on a mapping entry without a key
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/utils/find_yaml_node.lua:12-13` |

**Evidence** Sandbox: `<leader>fy` on a YAML file holding `a: 1` and `: 2` raised a Lua traceback from this file instead of opening the picker.

**Problem** A `block_mapping_pair` may have no `key` field (valid YAML with an empty key, or a half-typed line). `get_node_text` is then given `nil`.

**Impact** No symbol list for that file until the line is completed.

**Recommendation**
1. `key = field_key and vim.treesitter.get_node_text(field_key, bufnr) or ""`.
2. Add the two-line file to `test_yaml_nodes_of_a_yaml_file`.

<a id="tel-2"></a>
### 🔵 TEL-2 — First use of the project picker blocks while it scans the source tree
| | |
|---|---|
| **Severity** | Info (was Low) |
| **Categories** | 8 Performance |
| **Status** | DOWNGRADED: the depth is now a deliberate choice of the owner (20, documented in the code and tested) |
| **Location** | `lua/plugins/telescope/setup.lua:133`; scan in `telescope-project.nvim` `git.lua` |

**Evidence** Measurement, sandbox, about 60,000 directories under `SOURCE_ROOT`: the first `<leader>fp` blocked for 2.3 s, later ones took 0.05 s. Startup does not scan. Relative comparison only.

**Problem** The scan is synchronous and also walks hidden folders, `node_modules` and build output down to the chosen depth.

**Impact** A pause on first use that grows with the source tree.

**Recommendation**
1. Keep. If the pause becomes annoying, lower the depth.

<a id="tel-12"></a>
### 🔵 TEL-12 — The name protection replaces private functions of pinned plugins
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/utils/literal_names.lua:19`, `:43`, `:65` |

**Evidence** Code reading.

**Problem** `Job._create_uv_options`, `change_project_dir` and `to_absolute_path` are internals. The comment asks to re-check them when a pinned commit moves; the plugins are pinned.

**Impact** An update can silently remove the protection. The hostile-name tests are what would show it.

**Recommendation**
1. Keep, and run `tests/test_hostile_names.py` after every plugin update.

---

## Checked, no issue found
- `live_multigrep` passes the pattern with `-e` in an argument list.
- File selection uses `fnameescape`; the buffer-commit diff opens its tab without naming the file in a command.
- Remaining project-picker keys (`b`, `s`, `R` in normal mode) go through the replaced `change_project_dir`. Own run: `<CR>`, `<C-b>`, `<C-p>`, `<C-s>` on a folder named with `%`, `!` and `|` changed into it and ran nothing.
- The preview does not run a file name (pinned commit; `test_preview_runs_no_command`) and skips files over 25 MB.
- File browser create, rename, move, copy and delete keys are disabled.
