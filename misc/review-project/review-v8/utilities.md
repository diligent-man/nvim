# Feature: Shared utilities

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/utils/{init,path,StdPath,Notifier}.lua`, `lua/ext_lua/**` (the other helpers are covered in [core](core.md)) |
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
| [UTIL-5](#util-5) | 🔵 | 10 | `partial()` drops the arguments after a `nil` | NEW |

---

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| UTIL-4 | 🔵 Info | CONFIRMED | `init.lua:11-18` unchanged; documented in `README.md`. |

---

## Findings

<a id="util-4"></a>
### 🔵 UTIL-4 — `LUA_PATH` is appended to `package.path`
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | CONFIRMED |
| **Location** | `init.lua:11-18` |

**Evidence** Code reading.

**Problem** Intentional and documented: modules load from wherever the environment points. It is appended, so it cannot shadow earlier entries.

**Impact** Trusts your environment.

**Recommendation**
1. Keep if you use LuaRocks modules.

<a id="util-5"></a>
### 🔵 UTIL-5 — `partial()` drops the arguments after a `nil`
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 10 Language idioms |
| **Status** | NEW (latent; present before) |
| **Location** | `lua/ext_lua/fn_ops.lua:6-19` |

**Evidence** Sandbox, `nvim --clean --headless`: `partial(f, nil, "x")("y")` called `f` with one argument, `"y"`; `partial(f, "a", false, "b")("c")` passed all four.

**Problem** The fixed and the later arguments are collected with `ipairs`, which stops at the first `nil`.

**Impact** None today: its callers (`autocomplete/keymap.lua`, `luasnip/keymap.lua`, `lualine/cosmic.lua`, `StatusBar.lua`) pass non-nil values.

**Recommendation**
1. Use `table.pack` and `unpack(all, 1, n)` if a caller ever needs a `nil` in the middle.

---

## Checked, no issue found
- `utils.keymap.set_mappings` lets a mapping override the defaults (silent, non-recursive).
- `utils.path.ensure_local_bin_on_path` adds `~/.local/bin` once.
- `utils.StdPath`, `Notifier`, `tabline`, `scrolling`: read; `%` in a file name is doubled in the tab line.
- `tests/test_utils.py` (7 tests) passes.
