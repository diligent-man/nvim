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
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-9](#lsp-9) | 🟡 | 6, 7 | Downloads in the jdtls installer have no time limit | NEW |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | NEW |

---

## Findings

<a id="lsp-9"></a>
### 🟡 LSP-9 — Downloads in the jdtls installer have no time limit
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 7 External integration |
| **Status** | NEW |
| **Location** | `scripts/install_jdtls.sh:121`, `:134-135`; `lua/plugins/mason_lspconfig/utils/manual_install.lua:38` |

**Evidence** Code reading. **Not exercised** (no network in the sandbox).

**Problem** The three `curl` calls set no `--connect-timeout`, `--max-time` or low-speed limit, and `vim.system` sets no timeout. The script holds its lock while it waits.

**Impact** A stalled connection can leave the process waiting; later starts would then report "another jdtls install is running".

**Recommendation**
1. Add `--connect-timeout 20 --speed-limit 1000 --speed-time 60` to the `curl` calls.

<a id="lsp-8"></a>
### 🔵 LSP-8 — Servers are downloaded and installed automatically
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 7 External integration |
| **Status** | CONFIRMED |
| **Location** | `lua/plugins/mason_lspconfig/mason_lspconfig.lua:24-50`; `scripts/install_jdtls.sh:128-142` |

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
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/on_attach.lua:158`; `utils/utils.lua:78`; `utils/servers.lua:143` |

**Evidence** Code reading. `README.md` requires Neovim 0.12 or newer.

**Problem** The `has("nvim-0.11") == 0` paths cannot run (one is marked `not tested`), and `"CMakeList.txt"` in a `filetypes` list is a file name.

**Impact** Reading noise only.

**Recommendation**
1. Delete them.

---

## Re-verification of review-v1
| ID | v1 | Now | Evidence |
|---|---|---|---|
| LSP-1 no inline diagnostics | 🟠 | **Fixed** | `format` removed; `test_diagnostics_show_their_message_inline` passes |
| LSP-2 signature only in last buffer | 🟠 | **Fixed** | Group is `clear = false` and cleared per buffer; two tests pass |
| LSP-3 upstream `on_attach` overwritten | 🟠 | **Fixed** | Setup moved to `LspAttach`; pyright and clangd command tests pass (the pyright one through the sandbox's limits stated in v1) |
| LSP-4 trigger check | 🟡 | **Fixed** | Guards for column 0 and `nil`; test passes |
| LSP-5 `LspDetach` without buffer | 🟡 | **Fixed** | `buffer = bufnr`; test passes |
| LSP-6 missing `flock` message | 🟡 | **Fixed** | Dependency check precedes the lock; test passes |
| LSP-7 leftovers | 🟡 | **Fixed** | Toggles and unused history removed; installers use `math.max(1, …)` |
| LSP-8 auto install | 🔵 | Open, see above | |

## Checked, no issue found
- Go to definition and jump back pass their test.
- Built-in LSP completion is no longer enabled next to blink.cmp.
