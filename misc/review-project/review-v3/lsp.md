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
gbr / gbi ─► Telescope ─► result_format entry maker
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-11](#lsp-11) | 🟡 | 1 | References and implementations cut the code line at its last `\|` | NEW |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | CONFIRMED |

---

## Re-verification of review-v2
| ID | v2 | Now | Evidence |
|---|---|---|---|
| LSP-9 downloads without time limit | 🟡 Low | **Fixed** | `scripts/install_jdtls.sh:120-122`: every download goes through `fetch` with `--connect-timeout 20 --speed-limit 1000 --speed-time 60`; `test_install_script_gives_up_on_a_stalled_download` passes. It checks the options given to `curl`; a real stalled server was not tried (no network). |
| LSP-8 auto install | 🔵 Info | CONFIRMED | See below. |
| LSP-10 dead branches | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="lsp-11"></a>
### 🟡 LSP-11 — References and implementations cut the code line at its last `|`
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/result_format.lua:42` |

**Evidence** Sandbox: the entry maker was given the line `    int mask = FLAG_A | FLAG_B;`. The list showed `/tmp/F.java:3:5:FLAG_B;`.

**Problem** `text:gsub(".* | ", "")` removes everything up to the last ` | `. The line is copied from Telescope's own quickfix entry maker, but here the text is a line of source code, where ` | ` is common (bit operators, shell pipes, union types).

**Impact** The `gbr` / `gbi` lists show a misleading fragment. Jumping and the preview are unaffected.

**Recommendation**
1. Delete line 42: LSP results carry no `file|line|` prefix to strip.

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

**Problem** The `has("nvim-0.11") == 0` paths cannot run (one is marked `not tested`), and `"CMakeList.txt"` in a `filetypes` list is a file name.

**Impact** Reading noise only.

**Recommendation**
1. Delete them.

---

## Checked, no issue found
- Go to definition and jump back, the signature popup across buffers and clients, and symbol highlighting after a detach pass their tests.
- `install_jdtls.sh`: lock, dependency check, extract-then-swap and clean-up of the temporary folder are in order; variables are quoted.
- A missing Telescope falls back to the quickfix list with one warning (code reading).
- Real language servers were not started against projects: none can be installed without network.
