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

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| UTIL-4 | 🔵 Info | CONFIRMED | `init.lua:8-15` unchanged; documented at `README.md:50`. |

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

**Problem** Intentional and documented: modules load from wherever the environment points. It is appended, so it cannot shadow earlier entries.

**Impact** Trusts your environment.

**Recommendation**
1. Keep if you use LuaRocks modules.

---

## Checked, no issue found
- `utils.keymap.set_mappings` lets a mapping override the defaults (`silent = false`).
- `utils.path.ensure_local_bin_on_path` adds `~/.local/bin` once.
- `scrolloff` helpers skip floating windows.
- `tests/test_utils.py` (7 tests) passes.
