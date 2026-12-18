# Feature: LSP, diagnostics and server installation

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/mason.lua`, `lua/plugins/lsp.lua`, `lua/plugins/mason_lspconfig/**`, `scripts/install_jdtls.sh` |
| **Assumptions** | Missing servers are meant to be installed automatically (`ensure_installed`, `manual_install.lua`). |

### End-to-end flow
```text
startup ─► mason-lspconfig ─► ensure servers (Mason | install_jdtls.sh in the background)
                          └─► vim.lsp.config + enable per server
open file ─► client attaches ─► LspAttach ─► keymaps, signature autocmd, symbol highlight
<A-i> ─► definition: one result ─► show_document; several ─► quickfix ; <A-o> back
gbr / gbi ─► Telescope ─► result_format entry maker
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-13](#lsp-13) | 🔵 | 6 | Detaching one of two clients removes symbol highlighting | CONFIRMED |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | CONFIRMED |

---

## Re-verification of review-v4
| ID | v4 | Now | Evidence |
|---|---|---|---|
| LSP-12 definition replaces the quickfix list | 🟡 Low | **Fixed** | `utils/jump.lua:72-76` takes the client from `get_clients`; `test_go_to_definition_and_jump_back` checks that a single definition leaves the list `mine` alone. |
| LSP-13 | 🔵 Info | CONFIRMED | `utils/utils.lua:36-42` unchanged. |
| LSP-8 | 🔵 Info | CONFIRMED | See below. |
| LSP-10 | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="lsp-13"></a>
### 🔵 LSP-13 — Detaching one of two clients removes symbol highlighting
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 6 Error handling |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/mason_lspconfig/utils/utils.lua:36-42` |

**Evidence** Code reading; unchanged since review-v4, which measured it.

**Problem** The `LspDetach` handler clears the buffer's autocommands without looking for another client which supports highlighting.

**Impact** Only with two clients on one buffer, which this configuration does not set up by itself.

**Recommendation**
1. None needed unless you add a second server for a filetype.

<a id="lsp-8"></a>
### 🔵 LSP-8 — Servers are downloaded and installed automatically
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/mason_lspconfig/mason_lspconfig.lua:31-47`; `scripts/install_jdtls.sh:134-148` |

**Evidence** Code reading; downloads not run.

**Problem** Intentional. The jdtls SHA-256 comes from the same server as the archive, so it detects corruption, not tampering.

**Impact** Starting Neovim on a new machine downloads and installs without asking.

**Recommendation**
1. Optionally record the expected SHA-256 in the repository next to the version.

<a id="lsp-10"></a>
### 🔵 LSP-10 — Unreachable pre-0.11 branches and a value that is not a filetype
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 9 Design |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/mason_lspconfig/utils/on_attach.lua:158`; `utils/utils.lua:78`; `utils/servers.lua:143` |

**Evidence** Code reading. `README.md` requires Neovim 0.12 or newer.

**Problem** The `has("nvim-0.11") == 0` paths cannot run, and `"CMakeList.txt"` in a `filetypes` list is a file name.

**Impact** Reading noise only.

**Recommendation**
1. Delete them.

---

## Checked, no issue found
- The new single-definition jump: the offset encoding is that of the first client which supports definitions. This configuration sets up one server per filetype; with two servers the column of a result from the second could be off (code reading, not set up).
- Several definitions fill the quickfix list and open it; no result says so.
- Signature popup across buffers and clients, jump back, and symbol highlighting after a detach elsewhere pass their tests.
- `install_jdtls.sh`: lock, dependency check, time limits, checksum, extract-then-swap and clean-up are in order; arguments are quoted.
- A missing Telescope falls back to the quickfix list with one warning (code reading).
