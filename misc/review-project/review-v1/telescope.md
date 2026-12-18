# Feature: Search (Telescope)

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/telescope/**` |
| **Assumptions** | Projects live under `$HOME/$SOURCE_ROOT`. The pin in `setup.lua` is meant to be what runs. |

### End-to-end flow
```text
startup ─► post_init requires "telescope" ─► config ─► keymaps ─► setup ─► load fzf, emoji, project, file_browser
                                                                        └─► project: scan SOURCE_ROOT for .git
<leader>f* ─► picker ─► (<C-p>) previewer ─► `file --mime-type` ─► render
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [TEL-1](#tel-1) | 🔴 | 3, 12 | Previewing a crafted file name runs code | NEW |
| [TEL-2](#tel-2) | 🟠 | 8 | Startup scans the whole source tree | NEW |
| [TEL-3](#tel-3) | 🟠 | 6, 12 | Without `SOURCE_ROOT`, Telescope is left unconfigured | NEW |
| [TEL-4](#tel-4) | 🟡 | 6, 8 | Preview size limit is 1 GB | NEW |
| [TEL-5](#tel-5) | 🟡 | 1, 9, 10 | Mislabelled, duplicated and fragile mappings and pickers | NEW |
| [TEL-6](#tel-6) | 🔵 | 7 | The crash cited for the pin did not reproduce | NEW |

---

## Findings

<a id="tel-1"></a>
### 🔴 TEL-1 — Previewing a crafted file name runs code
| | |
|---|---|
| **Severity** | High |
| **Categories** | 3 Security, 12 Operations & build |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/setup.lua:27-32`, `lazy-lock.json:29`; installed `telescope.nvim/lua/telescope/previewers/buffer_previewer.lua:171-173` |

**Evidence** (sandbox TUI test). In a folder containing a file literally named `$(id>PWNED_PREVIEW)`: `<leader>fff` alone did nothing; `<C-p>` (show preview) created `PWNED_PREVIEW` holding the output of `id`.

**Problem** The installed telescope is `5255aa2` (v0.2.2), which builds `file --mime-type -b "<path>"` for a shell. The spec pins the newer `1e1bab7`, whose commit title is "don't run file names through the shell in the mime check". It was never installed; see [PLAT-1](platform.md#plat-1). That the newer commit fixes this is taken from its title; I could not run it.

**Impact** Browsing a cloned or downloaded folder with preview on can execute commands as you. The check runs only for files whose filetype is not recognised (for example, a name without an extension).

**Recommendation**
1. Immediately: add `check_mime_type = false` under `preview` in `utils/default_setup.lua`.
2. Then update `lazy-lock.json` to the pinned commit (remove `pin` temporarily, `:Lazy update telescope.nvim`, confirm with `git -C <plugin dir> rev-parse HEAD`), and repeat the test above.

<a id="tel-2"></a>
### 🟠 TEL-2 — Startup scans the whole source tree
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 8 Performance |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/setup.lua:118-120`, `:268`; `lua/utils/PluginManager.lua:156` |

**Evidence** (median of 5 headless starts, generated directories without repositories)

| Directories under `SOURCE_ROOT` | Startup |
|---|---|
| 0 | 142 ms |
| 5,000 | 214 ms |
| 50,000 | 2,176 ms |
| 200,000 | 26,389 ms |
| 200,000, project extension not loaded (control) | 123 ms |

The reviewed machine has about 11,500 directories there (not timed). Numbers are only good for relative comparison.

**Problem** `load_extension("project")` synchronously scans `base_dirs` to depth 99, including hidden folders, and it runs on every startup.

**Impact** Startup grows faster than linearly with your source tree (`node_modules`, build output).

**Recommendation**
1. Set `max_depth` to the real layout, for example `3`.
2. Load Telescope on demand (`cmd` / `keys` in the spec), and set the highlights in `post_init` without `require("telescope")`.

<a id="tel-3"></a>
### 🟠 TEL-3 — Without `SOURCE_ROOT`, Telescope is left unconfigured
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 6 Error handling, 12 Operations |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/utils/utils.lua:45`, `setup.lua:119` |

**Evidence** Unset `SOURCE_ROOT`: `Failed to run config for telescope.nvim … SOURCE_ROOT not in env`. `fzf` was not loaded and `initial_mode` was the default `insert`.

**Problem** An `assert` evaluated while building the setup table aborts the whole configuration.

**Impact** On a new machine every start shows an error and Telescope runs with none of your settings. The variable is not documented.

**Recommendation**
1. When unset, return `nil` and omit `base_dirs`.
2. Document the variable ([PLAT-3](platform.md#plat-3)).

<a id="tel-4"></a>
### 🟡 TEL-4 — Preview size limit is 1 GB
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 8 Performance, 6 Resources |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/utils/default_setup.lua:25-27` |

**Evidence** Code reading; not measured. `filesize_limit` is in MB.

**Problem** `filesize_limit = 1024` with a 10 s timeout.

**Impact** Previewing a very large file may freeze the editor.

**Recommendation**
1. Use the default (25 MB) or lower.

<a id="tel-5"></a>
### 🟡 TEL-5 — Mislabelled, duplicated and fragile mappings and pickers
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design, 10 |
| **Status** | NEW |
| **Location** | `keymap/nvim.lua:29`, `keymap/telescope.lua:20,42,82-108`, `setup.lua:180-189`, `utils/utils.lua:64-65`, `utils/find_yaml_node.lua:73-75` |

**Evidence** `<leader>ffb` is described "File Browser" but its callback is `builtin.oldfiles`. `<leader>fy` on a non-YAML buffer raised `attempt to index a nil value`. The rest is code reading.

**Problem** Duplicate table keys (`<C-k>`, `<M-k>`, `<PageUp>`, `<C-s>`) silently keep the last value. `focus_tree or true` ignores `false`. Deprecated calls (`vim.tbl_flatten`, `table.maxn`, `nvim_buf_get_option`) are used.

**Impact** Confusing labels and an unhelpful error.

**Recommendation**
1. Fix the label or point it at the file browser.
2. Check `vim.bo.filetype == "yaml"` and notify otherwise.
3. Remove the duplicate keys.

<a id="tel-6"></a>
### 🔵 TEL-6 — The crash cited for the pin did not reproduce
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/telescope/setup.lua:26-30` |

**Evidence** With the installed v0.2.2 on Neovim 0.13.0, `gbr` listed 3 references. `git tag --contains 2eca9ba` includes `v0.2.2`. `gbi` was not tested.

**Problem** The comment says v0.2.2 predates the `offset_encoding` fix; the tag contains it.

**Impact** Misleading rationale. The pin is still worth applying, for [TEL-1](#tel-1).

**Recommendation**
1. Reword the comment with the security reason.

---

## Checked, no issue found
- `live_multigrep` passes the pattern with `-e` in an argument list (no shell). Reviewed by reading.
- The YAML symbol picker listed 3 symbols for a 3-key file.
