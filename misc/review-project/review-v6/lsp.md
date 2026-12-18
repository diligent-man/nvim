# Feature: LSP, diagnostics and server installation

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/mason.lua`, `lua/plugins/lsp.lua`, `lua/plugins/mason_lspconfig/**`, `scripts/install_jdtls.sh`, and the commands nvim-lspconfig adds for the servers listed here |
| **Assumptions** | Missing servers are meant to be installed automatically (`ensure_installed`, `manual_install.lua`). Names of files are untrusted data. |

### End-to-end flow
```text
startup ─► mason-lspconfig ─► ensure servers (Mason | install_jdtls.sh in the background)
                          └─► vim.lsp.config + enable per server
open file ─► client attaches ─► LspAttach ─► keymaps, signature autocmd, symbol highlight
          └─► nvim-lspconfig on_attach ─► buffer commands (:LspClangdSwitchSourceHeader, ...)
<A-i> ─► definition: one result ─► show_document; several ─► quickfix ; <A-o> back
gbr / gbi ─► Telescope ─► result_format entry maker
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-14](#lsp-14) | 🟠 | 3, 7 | `:LspClangdSwitchSourceHeader` runs backticks in the header's name | NEW |
| [LSP-13](#lsp-13) | 🔵 | 6 | Detaching one of two clients removes symbol highlighting | CONFIRMED |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | Servers are downloaded and installed automatically | CONFIRMED |
| [LSP-10](#lsp-10) | 🔵 | 9 | Unreachable pre-0.11 branches and a value that is not a filetype | CONFIRMED |

---

## Re-verification of review-v5
| ID | v5 | Now | Evidence |
|---|---|---|---|
| LSP-13 | 🔵 Info | CONFIRMED | `utils/utils.lua:36-42` unchanged. |
| LSP-8 | 🔵 Info | CONFIRMED | See below. |
| LSP-10 | 🔵 Info | CONFIRMED | See below. |

---

## Findings

<a id="lsp-14"></a>
### 🟠 LSP-14 — `:LspClangdSwitchSourceHeader` runs backticks in the header's name
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW (present before; missed) |
| **Location** | nvim-lspconfig `lsp/clangd.lua:30` (`vim.cmd.edit(vim.uri_to_fname(result))`); `lua/plugins/mason_lspconfig/utils/servers.lua:65-73` enables clangd |

**Evidence** Sandbox with the installed clangd. A folder holding ``x`id>marker`.c`` and ``x`id>marker`.h`` (the command only writes a marker). The `.c` file was opened literally, then `:LspClangdSwitchSourceHeader`: **command ran**. With the fix below on a copy: nothing ran and the right header opened.

**Problem** `vim.cmd.edit(name)` expands `%` and backticks in its argument. The name comes from the files of the project.

**Impact** In a cloned or unpacked C or C++ project with such a pair of files, this command runs code as the user. It has to be typed (no key maps to it), which limits the reach. The command is nvim-lspconfig's; stock Neovim has none.

**Recommendation**
1. Define the command again after the server's own `on_attach`, opening the name literally. In `mason_lspconfig/autocmd.lua`, inside the `LspAttach` callback (tried on a copy, the whole suite passed, 361):
   ```lua
   if client and client.name == "clangd" then
       vim.schedule(function()
           vim.api.nvim_buf_create_user_command(bufnr, "LspClangdSwitchSourceHeader", function()
               local params = vim.lsp.util.make_text_document_params(bufnr)
               client:request("textDocument/switchSourceHeader", params, function(err, result)
                   if err or not result then
                       vim.notify("corresponding file cannot be determined")
                       return
                   end
                   vim.cmd.edit({ args = { vim.uri_to_fname(result) }, magic = { file = false, bar = false } })
               end, bufnr)
           end, { desc = "Switch between source/header" })
       end)
   end
   ```
2. Add a test which skips when clangd is not installed.
3. Report it upstream to nvim-lspconfig; `lsp/ccls.lua` and `lsp/zk.lua` match the same search (servers not listed here; not run).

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

**Problem** The `has("nvim-0.11") == 0` path cannot run, and `"CMakeList.txt"` in a `filetypes` list is a file name.

**Impact** Reading noise only.

**Recommendation**
1. Delete them.

---

## Checked, no issue found
- Single-definition jump, several definitions, signature popup, jump back and symbol highlighting pass their tests.
- `install_jdtls.sh`: lock, dependency check, time limits, checksum, extract-then-swap and clean-up are in order; arguments are quoted.
- Whether jdtls runs Gradle build scripts of an untrusted project on open was not verified (no network, no real project).
