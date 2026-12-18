# Feature: Sessions and AI chat

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/persistence.lua`, `lua/plugins/agentic/**` |
| **Assumptions** | The chat agent is meant to ask before acting (`default_mode = "default"`). |

### End-to-end flow
```text
quit ─► persistence saves session ─► <leader>p* / dashboard restores
<leader>a* ─► agentic.nvim ─► claude-agent-acp (ACP) ─► quota + prompt headers
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [SES-1](#ses-1) | 🟡 | 6, 10, 12 | Session plugin spec fails on a first install | NEW |
| [SES-2](#ses-2) | 🔵 | 7, 9 | Chat headers rely on private plugin functions | NEW |
| [SES-3](#ses-3) | 🔵 | 4 | Sessions are saved automatically, even empty ones | NEW |

---

## Findings

<a id="ses-1"></a>
### 🟡 SES-1 — Session plugin spec fails on a first install
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 10 Language idioms, 12 Operations |
| **Status** | NEW |
| **Location** | `lua/plugins/persistence.lua:4-5` |

**Evidence** Started without `persistence.nvim` on disk: `Failed to load plugins.persistence … module 'persistence' not found`. The spec's `keys`, `event` and `opts` were all missing from lazy's plugin table.

**Problem** The spec file calls `require("persistence")` while lazy is still reading specs.

**Impact** On a new machine the first session has an error and no session keys or settings.

**Recommendation**
1. Require inside each key callback: `function() require("persistence").load() end`.

<a id="ses-2"></a>
### 🔵 SES-2 — Chat headers rely on private plugin functions
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 7 External integration, 9 Design |
| **Status** | NEW |
| **Location** | `agentic/UsageQuotaChecker.lua:39-52`, `agentic/PromptHeader.lua:60`, `agentic/setup.lua:1-2` |

**Evidence** At the pinned commit the functions exist, and feeding a sample quota produced `Chat | 5h 49% · wk 87%`. **Not tested against a live agent.**

**Problem** Intentional and documented in the file headers. The npm adapter is installed globally with no version.

**Impact** A plugin or adapter update can break the chat.

**Recommendation**
1. Record the adapter version that works, and re-check when moving the pin.

<a id="ses-3"></a>
### 🔵 SES-3 — Sessions are saved automatically, even empty ones
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 4 Transactions & data |
| **Status** | NEW |
| **Location** | `lua/plugins/persistence.lua:23-25`, `lua/core/options/global.lua:375` |

**Evidence** Code reading.

**Problem** Intentional: `need = 0`, and `sessionoptions` includes `terminal`.

**Impact** "Restore last session" can restore an empty one.

**Recommendation**
1. Use `need = 1` if that bothers you.
