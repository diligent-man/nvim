# Feature: Shared utilities

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/utils/{init,path,StdPath,Notifier}.lua`, `lua/ext_lua/**` (other helpers are covered in [core](core.md)) |
| **Assumptions** | Internal helpers with no outside callers. |

### End-to-end flow
```text
config module ─► require("utils.*") / require("ext_lua.*") ─► Neovim API
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [UTIL-4](#util-4) | 🔵 | 3 | `LUA_PATH` is appended to `package.path` | CONFIRMED |

---

## Findings

<a id="util-4"></a>
### 🔵 UTIL-4 — `LUA_PATH` is appended to `package.path`
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | CONFIRMED |
| **Location** | `init.lua:8-15` |

**Evidence** Code reading.

**Problem** Intentional and now documented in `README.md`: modules load from wherever the environment points. It is appended, so it cannot shadow earlier entries.

**Impact** Trusts your environment.

**Recommendation**
1. Keep if you use LuaRocks modules.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| UTIL-1 Python process on every save | 🟡 | **Fixed** | `PyScriptCaller.lua` and `py/fs.py` removed; `test_saving_starts_no_python` passes |
| UTIL-2 wrong, duplicated, unused helpers | 🟡 | **Fixed** | `str_ops`, `dict_ops`, `iterator`, `ext_vim_lua` removed; `test_unused_helper_modules_are_gone` passes |
| UTIL-3 global namespace | 🟡 | **Fixed** | `alias.lua` removed; `test_config_defines_no_global_names` and the lua_ls global check pass |
| UTIL-4 `LUA_PATH` | 🔵 | Open, see above | |

## Checked, no issue found
- `utils.keymap.set_mappings` lets a mapping override the defaults (`silent = false`).
- `scrolloff` helpers skip floating windows; the test for window height passes.
