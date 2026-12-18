# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**` |
| **Assumptions** | Sessions belong in `stdpath("state")/sessions`. The chat agent is meant to ask before acting (`default_mode = "default"`). Names sent by the agent are untrusted. |

### End-to-end flow
```text
quit ─► persistence saves session ─► <leader>p* / dashboard restores
<leader>a* ─► agentic.nvim ─► claude-agent-acp ─► headers (quota, model, mode), escaped for the winbar
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-4](#ses-4) | 🟡 | 1, 4, 11 | Session files are written next to the sessions folder, not in it | NEW |
| [SES-5](#ses-5) | 🟡 | 6, 7 | A malformed quota message raises a Lua error | NEW |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers rely on private plugin functions | CONFIRMED |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | CONFIRMED |
| [SES-6](#ses-6) | 🔵 | 3 | Local Claude Code settings here allow every command without asking | NEW |

---

## Findings

<a id="ses-4"></a>
### 🟡 SES-4 — Session files are written next to the sessions folder, not in it
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 4 Transactions & data, 11 Testing |
| **Status** | NEW (the value predates the review-v1 fixes) |
| **Location** | `lua/plugins/persistence.lua:22` |

**Evidence** Sandbox: after `:qa`, `stdpath("state")/sessions/` was empty and `stdpath("state")` held `sessions%home%…%sess-1.vim`.

**Problem** `dir` has no trailing separator, and persistence concatenates `dir .. name`.

**Impact** Session files clutter the state root. Restore and select still work because they use the same prefix. The suite only checks that persistence is active.

**Recommendation**
1. `dir = std_path.state .. sep .. "sessions" .. sep`.
2. Move the existing `sessions%*.vim` files into the folder and drop the `sessions` prefix from their names.

<a id="ses-5"></a>
### 🟡 SES-5 — A malformed quota message raises a Lua error
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/agentic/UsageQuotaChecker.lua:72-73` |

**Evidence** Calling `update({pools = 5})` raised `bad argument #1 to 'ipairs'`; `update({pools = {5}})` raised `attempt to index local 'pool'`.

**Problem** Data from the adapter is used without type checks.

**Impact** An adapter change shows an internal error on each quota message. No code execution.

**Recommendation**
1. Return unless `type(status.pools) == "table"`, and skip entries that are not tables.

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/agentic/UsageQuotaChecker.lua`, `PromptHeader.lua` |

**Evidence** Code reading. Opening the chat in the sandbox built the headers and reached a session with the installed adapter; no prompt was sent (no network).

**Problem** Intentional and documented: `_handle_notification` is replaced, `_send_request` and `_build_default_header` are called. The npm adapter has no pinned version.

**Impact** A plugin or adapter update can break the chat.

**Recommendation**
1. Record the adapter version that works.

<a id="ses-3"></a>
### 🔵 SES-3 — Sessions are saved automatically, even empty ones
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/persistence.lua:23` |

**Evidence** Code reading.

**Problem** Intentional: `need = 0`, and `sessionoptions` includes `terminal`.

**Impact** "Restore last session" can restore an empty one.

**Recommendation**
1. Use `need = 1` if that bothers you.

<a id="ses-6"></a>
### 🔵 SES-6 — Local Claude Code settings here allow every command without asking
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security |
| **Status** | NEW |
| **Location** | `.claude/settings.local.json` (ignored by git, so only on this machine) |

**Evidence** Code reading: the allow list includes `Bash`, `Edit` and `Write` without restriction. **Not verified** that the chat adapter applies this file.

**Problem** A personal choice, but it may override the chat's "Manual" mode when the chat runs in this folder.

**Impact** An agent working on this configuration could run any command unprompted.

**Recommendation**
1. Narrow the list if that is not what you want.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| SES-1 spec fails on first install | 🟡 | **Fixed** | `require` moved into the key callbacks; `test_session_spec_loads_before_the_plugin_is_installed` passes |
| SES-2 private functions | 🔵 | Open, see above | |
| SES-3 empty sessions | 🔵 | Open, see above | |

## Checked, no issue found
- Model, mode and title strings are shown literally in the winbar (tests; removing the escaping in a copy made the test fail).
- Saving and restoring a session in a folder named with backticks ran nothing.
