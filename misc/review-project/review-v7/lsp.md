# Feature: LSP, diagnostics and server installation

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/mason.lua`, `lsp.lua`, `lua/plugins/mason_lspconfig/**`, `scripts/install_jdtls.sh`, and the commands nvim-lspconfig adds for the servers listed here |
| **Assumptions** | Missing servers are meant to be installed automatically (`ensure_installed`, `manual_install.lua`). Names of files are untrusted data. |

### End-to-end flow
```text
startup ─► mason-lspconfig ─► ensure servers (Mason | install_jdtls.sh in the background)
                          └─► vim.lsp.config + enable per server
open file ─► client attaches ─► LspAttach ─► keymaps, signature autocmd, symbol highlight,
                                             clangd: header command redefined (literal name)
<A-i> ─► definition: one result ─► show_document; several ─► quickfix ; <A-o> back
gbr / gbi / gbs ─► Telescope ─► result_format entry maker
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-13](#lsp-13) | 🔵 | 6 | Detaching one of two clients removes symbol highlighting | CONFIRMED |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | CONFIRMED |

---

## Re-verification of review-v6
| ID | v6 | Now | Evidence |
|---|---|---|---|
| LSP-14 `:LspClangdSwitchSourceHeader` runs backticks in the header's name | 🟠 Medium | **Fixed** | `mason_lspconfig/autocmd.lua:22-33`, `:53-60`. Sandbox with the installed clangd, a source/header pair named with backticks and one with a line break and Lua behind it: the header opened and no marker appeared in either case. `tests/test_hostile_editor.py` covers the command. |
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
| **Location** | `lua/plugins/mason_lspconfig/mason_lspconfig.lua:27-49`; `scripts/install_jdtls.sh:121`, `:134-145` |

**Evidence** Code reading; downloads not run (no network).

**Problem** Intentional. The jdtls SHA-256 comes from the same server as the archive, so it detects corruption, not tampering. A failing install (for example without JDK 25) is tried again, and reported, at every start until `jdtls` exists.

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
| **Location** | `lua/plugins/mason_lspconfig/utils/on_attach.lua:158`; `utils/utils.lua:78`; `utils/servers.lua:150` |

**Evidence** Code reading. `README.md` requires Neovim 0.12 or newer.

**Problem** The `has("nvim-0.11") == 0` path cannot run, and `"CMakeList.txt"` in a `filetypes` list is a file name.

**Impact** Reading noise only.

**Recommendation**
1. Delete them.

---

## Checked, no issue found
- The replaced clangd command passes the name as an argument with file and bar magic off; a separate check showed such an argument is literal also with a line break, a `|` or a carriage return in it.
- A jump through the quickfix list (`cfirst`) with hostile file names ran nothing.
- `jdtls` status messages are shown as text (test); no other listed server's nvim-lspconfig file builds a command from data (searched).
- Single-definition jump, jump back, signature popup and symbol highlighting pass their tests.
- `install_jdtls.sh`: lock, dependency check, time limits, checksum, extract-then-swap and clean-up are in order; arguments are quoted.
- Whether jdtls runs Gradle build scripts of an untrusted project on open was not verified (no network, no real project).
