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

## Re-verification of review-v7
| ID | v7 | Now | Evidence |
|---|---|---|---|
| LSP-13 | 🔵 Info | CONFIRMED | `utils/utils.lua:36-44` unchanged. |
| LSP-8 | 🔵 Info | CONFIRMED | See below. |
| LSP-10 | 🔵 Info | CONFIRMED | See below. |

(LSP-14 was fixed in review-v7.) Run again: sandbox with the installed clangd, `a`touch M5`.cpp` and `a`touch M5`.h` in one folder, `:LspClangdSwitchSourceHeader`: the header opened (`a`touch M5`.h`), no marker file anywhere. `test_hostile_editor.py` also covers it.

---

## Findings

<a id="lsp-13"></a>
### 🔵 LSP-13 — Detaching one of two clients removes symbol highlighting
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 6 Error handling |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/mason_lspconfig/utils/utils.lua:36-44` |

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
| **Location** | `lua/plugins/mason_lspconfig/mason_lspconfig.lua:25-49`; `scripts/install_jdtls.sh:125-134`, `:139-147` |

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
- The replaced clangd command passes the name as an argument with file and bar magic off (`mason_lspconfig/autocmd.lua:22-35`).
- A jump through the quickfix list (`cfirst`) with hostile file names ran nothing (suite).
- `jdtls` status messages are shown as text (`servers.lua`, handler of `language/status`).
- Single-definition jump, jump back, signature popup and symbol highlighting pass their tests (`test_lsp.py`, 15 tests).
- With the installed lua_ls the Lua file of the cheat-sheet check attached one client in the sandbox. jdtls could not start in the sandbox (exit 127: the wrapper in `~/.local/bin` points to a folder in `~/App` which the sandbox does not mount); that is the sandbox, not the configuration.
- `install_jdtls.sh`: lock, dependency check, time limits, checksum, extract-then-swap and clean-up are in order; arguments are quoted. The wrapper it writes is a here-document without quotes around `$java_home` and `$INSTALL_DIR`, which come from the environment (`JDTLS_ROOT`, `JDTLS_JAVA_HOME`) and a fixed version; a value with `$` or a quote would be expanded when the wrapper runs. Your own environment; nothing here takes data from a project.
- Whether jdtls runs Gradle build scripts of an untrusted project on open was not verified (no network, no real project).
