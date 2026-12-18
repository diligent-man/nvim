# Feature: Shared utilities and Python helper

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/utils/**` (except those covered in [core](core.md)), `lua/ext_lua/**`, `lua/ext_vim_lua/**`, `py/fs.py` |
| **Assumptions** | These are internal helpers with no outside callers. |

### End-to-end flow
```text
caller ─► PyScriptCaller.new(module, fn, args, mode) ─► python3 py/fs.py <fn> <args> ─► stdout
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [UTIL-1](#util-1) | 🟡 | 6, 8, 9 | Every save starts a Python process | NEW |
| [UTIL-2](#util-2) | 🟡 | 1, 9 | Helpers that are wrong, duplicated or unused | NEW |
| [UTIL-3](#util-3) | 🟡 | 9, 10 | Aliases and locals live in the global namespace | NEW |
| [UTIL-4](#util-4) | 🔵 | 3 | `LUA_PATH` is appended to `package.path` | NEW |

---

## Findings

<a id="util-1"></a>
### 🟡 UTIL-1 — Every save starts a Python process
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 8 Performance, 6 Error handling, 9 Design |
| **Status** | NEW |
| **Location** | `lua/utils/PyScriptCaller.lua:84-100`, `lua/core/autocmd.lua:113-117` |

**Evidence** (measurement, 50 writes of a 200-line file)

| Case | Median per `:write` | Max |
|---|---|---|
| With the backup autocmd | 18.0 ms | 81.9 ms |
| Autocmd removed | 1.2 ms | 1.9 ms |
| With the autocmd, 20,000 files in the backup folder (20 writes) | 29.0 ms | 35.0 ms |

Numbers are only good for relative comparison.

**Problem** A directory listing that `vim.fs.dir` can do in-process is delegated to `python3`. The synchronous call has no timeout and its exit code is not checked. What happens when `python3` is missing was not tested.

**Impact** Slower saves, and saving depends on an external interpreter.

**Recommendation**
1. Replace `list_dir` with `vim.fs.dir`, and drop `PyScriptCaller` once [CORE-6](core.md#core-6) is removed.

<a id="util-2"></a>
### 🟡 UTIL-2 — Helpers that are wrong, duplicated or unused
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | NEW |
| **Location** | `lua/ext_lua/str_ops.lua:12-35`, `lua/ext_lua/dict_ops.lua`, `lua/ext_vim_lua/dict_ops.lua`, `lua/ext_lua/iterator.lua` |

**Evidence** `lstrip("  a  ")` and `rstrip("  a  ")` both returned `a`. `grep` found no user of `ext_vim_lua`, `iterator`, `interpolate_color` or `get_middle_color` outside their own modules.

**Problem** `strip` compares the function `strip` (not `strip_type`) with `"lstrip"`, then ignores the pattern it built. `dict_ops` exists twice with different signatures; `Notifier` calls the one that ignores its third argument.

**Impact** A future caller of `lstrip` / `rstrip` gets wrong results.

**Recommendation**
1. Use `vim.trim`, `vim.split`, `vim.tbl_keys` and delete the unused modules.

<a id="util-3"></a>
### 🟡 UTIL-3 — Aliases and locals live in the global namespace
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design, 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/utils/alias.lua`, `lua/utils/constant.lua`, `lua/utils/scrolling.lua:7,14`, `lua/utils/utils.lua:36-46`, `lua/ext_vim_lua/dict_ops.lua:14` |

**Evidence** Code reading.

**Problem** `alias.lua` defines globals with common names (`fn`, `map`, `split`, `mode`, `count`, `index`, `keymap`, `system`, `log`, `json`, `lsp`). Several variables are global by omission (`get_scrolloff`, `sys_info`, `infra`, `abs_fname`, `res`). Modules depend on a `require` having run earlier.

**Impact** Plugins and your own code can collide with these names without any error.

**Recommendation**
1. Add the missing `local`s.
2. Replace `alias.lua` with `local api = vim.api` style locals per file, over time.

<a id="util-4"></a>
### 🔵 UTIL-4 — `LUA_PATH` is appended to `package.path`
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | NEW |
| **Location** | `init.lua:8-15` |

**Evidence** Code reading.

**Problem** Intentional: modules become loadable from wherever the environment points. It is appended, so it cannot shadow earlier entries.

**Impact** Trusts your environment.

**Recommendation**
1. Keep if you use LuaRocks modules; otherwise remove.
