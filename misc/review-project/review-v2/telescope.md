# Feature: Search (Telescope)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/telescope/**`, and the third-party calls this config reaches with file and folder names (telescope-project, telescope-file-browser, plenary) |
| **Assumptions** | A file or folder name is untrusted data and must never be run (the pin comment in `setup.lua` states this aim for the preview). Projects live under `$HOME/$SOURCE_ROOT`. |

### End-to-end flow
```text
startup ─► config ─► keymaps ─► setup ─► load fzf, emoji, file_browser   (project: on first :Telescope project)
<leader>fp ─► project picker ─► <CR> / <C-b> / <C-p> / <C-s> ─► change_project_dir ─► ":tcd|:lcd " .. path
<leader>fg* / file_browser ─► plenary.job(cwd) ─► vim.fn.expand(cwd) ─► git
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TEL-7](#tel-7) | 🔴 | 3, 7 | A folder name is run as a command when the config changes into it | NEW |
| [TEL-8](#tel-8) | 🔴 | 3, 7 | Git pickers and the file browser run backticks in the current folder's name | NEW |
| [TEL-2](#tel-2) | 🟡 | 8 | First use of the project picker scans the source tree to depth 99 | DOWNGRADED |
| [TEL-9](#tel-9) | 🟡 | 6, 7, 12 | `rg` is missing as a program on the reviewed machine; live multigrep fails with a traceback | NEW |
| [TEL-10](#tel-10) | 🟡 | 11 | No test gives a hostile folder name to the directory-changing paths | NEW |

---

## Findings

<a id="tel-7"></a>
### 🔴 TEL-7 — A folder name is run as a command when the config changes into it
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW (present before the review-v1 fixes too; review-v1 did not find it) |
| **Location** | `lua/plugins/telescope/utils/utils.lua:57-69` (call at `:64`); `lua/plugins/telescope/setup.lua:127-139`, `:152-154`, `:165-167`, `:197`, `:227`; installed `telescope-project.nvim/.../project/utils.lua:176`, `telescope-file-browser.nvim/.../file_browser/actions.lua:676` |

**Evidence** (sandbox TUI tests; each payload only writes a marker file with the output of `id`)

| Folder(s) under `SOURCE_ROOT` or in the browser | Keys | Result |
|---|---|---|
| ``bt`id>PWNED_BT` `` containing `.git`, alone | `<leader>fp`, select, `<CR>` | `PWNED_BT` created |
| the same | `<leader>fp` then `<C-b>`, `<C-p>`, `<C-s>` | created by each of the three keys |
| `pw` and `pw\|!id>PWNED_TCD`, both containing `.git` | `<leader>fp`, select the second, `<CR>` | `pw/PWNED_TCD` created |
| `x` and `x\|!id>PWNED_CD` | `:Telescope file_browser`, select the second, `<M-]>` | `x/PWNED_CD` created |
| control: `vim.fn.chdir(path, "tabpage")` on both name shapes | | directory changed, nothing run |

**Problem** The path is concatenated, unescaped, into an Ex command (`"tcd " .. path`, `"cd " .. path`). Ex file arguments run backticks through the shell, and `|` starts the next command. The config wires these calls to its own keys: `open_proj_in_new_tab` calls `change_project_dir`, and the config maps the plugin actions that do the same.

**Impact** A folder under your source folder with such a name runs commands as you when you open it from the project picker. The picker lists any folder that holds a `.git` entry, at any depth, so an unpacked archive can deliver one; a plain `git clone` does not create `.git` entries from repository content (the submodule route was not tested). Backticks, `|`, `!` and `>` are all legal in Linux folder names.

**Recommendation**
1. In `open_proj_in_new_tab`, replace `change_project_dir(proj_path)` with `vim.fn.chdir(proj_path, "tabpage")` (`sync_root_with_cwd` already moves the tree; call `update_last_accessed_project_time` if you want the ordering kept).
2. The `<C-b>`, `<C-p>`, `<C-s>` actions go through the same plugin function: override it once before the extension loads, as `git_dashboard.lua` does for its plugin, with `require("telescope._extensions.project.utils").change_project_dir = <a function using vim.fn.chdir>`.
3. Remove the two `["<M-]>"] = fb_actions.change_cwd` lines, or map your own action that uses `vim.fn.chdir`.
4. Add a test with both name shapes ([TEL-10](#tel-10)).

<a id="tel-8"></a>
### 🔴 TEL-8 — Git pickers and the file browser run backticks in the current folder's name
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW (present before the review-v1 fixes too) |
| **Location** | `lua/plugins/telescope/keymap/nvim.lua:38-40`; `lua/plugins/telescope/setup.lua:273`; installed `plenary.nvim/lua/plenary/job.lua:65-72`, `:272` (commit `74b06c6`) |

**Evidence** (sandbox TUI tests, Neovim started inside a folder named ``br`id>PWNED_<tag>` ``)
- `<leader>fgc`, `<leader>fgb`, `<leader>fgs` and `:Telescope file_browser` each created the marker. `<leader>fgs` did so even though the folder was not a git repository.
- A wrapper around `vim.fn.expand` recorded the call with the folder path coming from `plenary/job.lua:272`, via `set_opts_cwd` (git pickers) and `file_browser/git.lua` (browser).
- No marker from: plain start, opening and saving a file, `<leader>fff`, `ffp`, `fbl`, `fvc`, `fht`, `fe`, `fp`, the tree, the chat, Mason, the dashboard, `:TodoTelescope` or `<leader>flg` (both with a stand-in `rg`).
- Related, lower reach: `:Gitsigns diffthis` (typed command, no key mapped) in such a folder also created the marker.

**Problem** `plenary.job` passes the working directory through `vim.fn.expand()`, which runs backtick expressions in a shell. plenary announces its own archival (commit `74b06c6`), so an upstream fix should not be expected.

**Impact** Entering a folder from a cloned or unpacked project and asking for git history or the file browser runs commands as you.

**Recommendation**
1. Patch the one method in the telescope config, before any picker runs (tested in the sandbox: no marker, git status and file browser still list their entries):
   ```lua
   local Job = require("plenary.job")
   local create = Job._create_uv_options
   Job._create_uv_options = function(self)
       local cwd = self._raw_cwd
       self._raw_cwd = nil
       local options = create(self)
       self._raw_cwd, options.cwd = cwd, cwd
       return options
   end
   ```
   This stops `~` expansion of a job's `cwd`; if a caller needs it, replace a leading `~` with the home folder yourself.
2. Add a test that opens `<leader>fgs` inside a backtick folder ([TEL-10](#tel-10)).

<a id="tel-2"></a>
### 🟡 TEL-2 — First use of the project picker scans the source tree to depth 99
| | |
|---|---|
| **Severity** | Low (was Medium) |
| **Categories** | 8 Performance |
| **Status** | DOWNGRADED: the scan no longer runs at startup |
| **Location** | `lua/plugins/telescope/setup.lua:124`, `:272` |

**Evidence** (measurement, sandbox) About 60,000 directories under `SOURCE_ROOT`: the editor did not answer for 1.6 s after the first `:Telescope project`. Startup is no longer affected (`load_extension("project")` was removed). Relative comparison only.

**Problem** `max_depth = 99` with hidden folders still walks `node_modules` and build output, synchronously.

**Impact** A freeze on first use that grows with the source tree. A deep scan also widens what [TEL-7](#tel-7) lists.

**Recommendation**
1. Set `max_depth` to the real layout, for example `3`.

<a id="tel-9"></a>
### 🟡 TEL-9 — `rg` is missing as a program on the reviewed machine; live multigrep fails with a traceback
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 7 External integration, 12 Operations |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/utils/multigrep.lua`; `lua/plugins/telescope/keymap/nvim.lua:57`; `lua/plugins/todo/setup.lua` (`search.command = "rg"`) |

**Evidence** In the reviewer's shell `type -a rg` reports only a shell function; no `rg` binary was found in the usual folders. In the sandbox (`executable('rg') = 0`), typing in `<leader>flg` printed a `plenary/job.lua … Failed to spawn` traceback. Whether the shell that normally starts Neovim has another `PATH` was not checked.

**Problem** The requirement is documented in `README.md` (which also warns that a shell function is not enough), but nothing checks it.

**Impact** `<leader>flg` and the TODO search do not work, with an internal error instead of a reason.

**Recommendation**
1. Install ripgrep on the `PATH`.
2. In `live_multigrep`, `vim.notify` and return when `vim.fn.executable("rg") == 0`.

<a id="tel-10"></a>
### 🟡 TEL-10 — No test gives a hostile folder name to the directory-changing paths
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 11 Testing |
| **Status** | NEW |
| **Location** | `tests/test_telescope.py` |

**Evidence** Code reading of the suite. `test_preview_runs_no_command` and `test_project_opened_without_tree_focus` exist; no test uses a folder name with backticks or `|`. All 89 tests pass while [TEL-7](#tel-7) and [TEL-8](#tel-8) are present.

**Problem** The "names are data" rule is tested for titles, previews, status line and git data, not for changing or inheriting the working directory.

**Impact** Both High findings can come back unnoticed after they are fixed.

**Recommendation**
1. Add one test per route: project picker, `<M-]>`, `<leader>fgs` in a backtick folder.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| TEL-1 preview runs a file name | 🔴 | **Fixed** | Installed and locked commit `1e1bab7` uses `vim.system({"file", ...})`; own run with four hostile file names created no marker; `test_preview_runs_no_command` passes |
| TEL-2 startup scan | 🟠 | Reduced, see above | |
| TEL-3 no `SOURCE_ROOT` | 🟠 | **Fixed** | `get_src_root` returns `nil` and `base_dirs` is omitted; `test_setup_without_source_root` passes |
| TEL-4 1 GB preview limit | 🟡 | **Fixed** | `default_setup.lua`: `filesize_limit = 25`; `test_preview_skips_huge_files` passes |
| TEL-5 labels, duplicates, deprecations | 🟡 | **Fixed** | Code reading: `ffb` is labelled "Recent Files" (now the same picker as `ffp`), duplicate keys and deprecated calls are gone, YAML picker checks the filetype |
| TEL-6 wrong pin comment | 🔵 | **Fixed** | Comment at `setup.lua:28-32` now gives the security reason |

## Checked, no issue found
- `live_multigrep` passes the pattern with `-e` in an argument list.
- Selecting a file whose name contains backticks (`<leader>fff`, `<CR>`) opened it without running anything.
