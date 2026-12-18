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
<A-i> ─► definition ─► quickfix ; gbr / gbi ─► Telescope ─► result_format entry maker
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-12](#lsp-12) | 🟡 | 1, 9 | Go to definition never takes its direct path: each jump replaces the quickfix list | NEW |
| [LSP-13](#lsp-13) | 🔵 | 6 | Detaching one of two clients removes symbol highlighting | NEW |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | CONFIRMED |

---

## Re-verification of review-v3
| ID | v3 | Now | Evidence |
|---|---|---|---|
| LSP-11 code line cut at its last `\|` | 🟡 Low | **Fixed** | The `gsub` is gone from `result_format.lua`; `test_results_show_the_whole_code_line` passes. |
| LSP-8 | 🔵 Info | CONFIRMED | See below. |
| LSP-10 | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="lsp-12"></a>
### 🟡 LSP-12 — Go to definition never takes its direct path
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/jump.lua:73-81` |

**Evidence** Sandbox with `lua_ls`: a quickfix list titled `mine` was replaced by one titled `Definition` after one `<A-i>`. Neovim 0.13 `runtime/lua/vim/lsp/buf.lua:281` passes `context = { bufnr, method }` to `on_list`, with no `client_id`.

**Problem** `opts.context.client_id` is always `nil`, so `client` is `nil` and the `show_document` branch cannot run. Every jump, also to a single definition, goes through `setqflist` and `cfirst`.

**Impact** A quickfix list you were working through (search results) is replaced by each definition jump. Neovim's own default does the same; the code intends otherwise.

**Recommendation**
1. For one item, jump without the quickfix list: `vim.lsp.util.show_document(item.user_data, "utf-8", { reuse_win = true, focus = true })` needs the client's encoding, so take it from `vim.lsp.get_clients({ bufnr = origin.buf, method = "textDocument/definition" })[1]`; or set the cursor from `item.filename`, `item.lnum`, `item.col`.
2. Add a check of the quickfix title to `test_go_to_definition_and_jump_back`.

<a id="lsp-13"></a>
### 🔵 LSP-13 — Detaching one of two clients removes symbol highlighting
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/utils.lua:35-45` |

**Evidence** Sandbox: a buffer with `lua_ls` had 5 highlight autocommands; a second, empty client was attached and detached; 0 were left while `lua_ls` was still attached.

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
| **Location** | `lua/plugins/mason_lspconfig/mason_lspconfig.lua:26-50`; `scripts/install_jdtls.sh:136-148` |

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
- Signature popup across buffers and clients, jump back, and symbol highlighting after a detach elsewhere pass their tests.
- `install_jdtls.sh`: lock, dependency check, time limits, checksum, extract-then-swap and clean-up are in order; arguments are quoted. The values written into the wrapper come from the user's environment.
- A missing Telescope falls back to the quickfix list with one warning (code reading).
- Real language servers other than the installed ones were not started against projects.
