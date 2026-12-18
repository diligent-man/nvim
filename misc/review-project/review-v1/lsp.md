# Feature: LSP, diagnostics and server installation

[← Back to overview](README.md)

## Overview
| | |
|---|---|
| **Scope** | `lua/plugins/mason.lua`, `lua/plugins/lsp.lua`, `lua/plugins/mason_lspconfig/**`, `scripts/install_jdtls.sh` |
| **Assumptions** | Inline diagnostic text is wanted (`virtual_text` is configured). The signature popup is wanted in every LSP buffer. |

### End-to-end flow
```text
startup ─► mason-lspconfig config ─► ensure servers installed (Mason | install script)
                                  └─► vim.lsp.config + enable per server
open file ─► client attaches ─► on_attach (keymaps, signature autocmd)
                             └─► LspAttach (built-in completion, symbol highlight)
```

---

## Findings Summary
| ID | Severity | Categories | Title | Status |
|---|---|---|---|---|
| [LSP-1](#lsp-1) | 🟠 | 1, 10 | Inline diagnostic text never appears | NEW |
| [LSP-2](#lsp-2) | 🟠 | 2, 10 | Signature popup works only in the last-attached buffer | NEW |
| [LSP-3](#lsp-3) | 🟠 | 7, 9 | Server-specific `on_attach` hooks are overwritten | NEW |
| [LSP-4](#lsp-4) | 🟡 | 1, 6 | Signature trigger check is wrong at column 0 and crashes without triggers | NEW |
| [LSP-5](#lsp-5) | 🟡 | 6, 10 | `LspDetach` highlight cleanup is not tied to its buffer | NEW |
| [LSP-6](#lsp-6) | 🟡 | 6, 12 | Missing `flock` is reported as "another install is running" | NEW |
| [LSP-7](#lsp-7) | 🟡 | 9, 10 | Leftover expressions and unused state | NEW |
| [LSP-8](#lsp-8) | 🔵 | 3, 7 | `jdtls` is downloaded and installed automatically | NEW |

---

## Findings

<a id="lsp-1"></a>
### 🟠 LSP-1 — Inline diagnostic text never appears
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 1 Business logic, 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/diagnostic.lua:28-36` |

**Evidence** With `lua_ls` attached, set one error diagnostic: **0** virtual-text extmarks. Removing only `format` from the config: **1**.

**Problem** Inside `format`, the parameter is `diag`, but the body reads `diagnostic.severity`, which is the global alias for `vim.diagnostic`. The lookup returns `nil`, and `nil` hides the diagnostic.

**Impact** Errors show only as signs; the message is never inline.

**Recommendation**
1. Delete the `format` function (it returns the message unchanged anyway).

<a id="lsp-2"></a>
### 🟠 LSP-2 — Signature popup works only in the last-attached buffer
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 2 End-to-end flow, 10 Language idioms |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/on_attach.lua:113-140` |

**Evidence** Autocmds in group `LspSignature` after opening `a.lua`: 4, all for buffer 1. After opening `b.lua`: 4, all for buffer 2.

**Problem** `cr_augroup("LspSignature", { clear = true })` runs on each attach and removes the autocmds of every earlier buffer.

**Impact** The popup silently stops working in buffers opened earlier.

**Recommendation**
1. Create the group with `clear = false`, then `nvim_clear_autocmds({ group = group, buffer = bufnr })` before adding.

<a id="lsp-3"></a>
### 🟠 LSP-3 — Server-specific `on_attach` hooks are overwritten
| | |
|---|---|
| **Severity** | Medium |
| **Categories** | 7 External integration, 9 Design |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/on_attach.lua:159-163` |

**Evidence** nvim-lspconfig defines `on_attach` for `pyright` and `clangd`, but the resolved `vim.lsp.config[...]` uses this config's function. Running the upstream `pyright` hook by hand created `:LspPyrightOrganizeImports` and `:LspPyrightSetPythonPath`, which the config never creates.

**Problem** A per-server `on_attach` replaces the upstream one. The same override also sets the full default capabilities per server, which takes precedence over the global ones blink.cmp registers (observed difference: `resolveSupport` lacks `data`).

**Impact** Commands such as organize-imports and clangd's source/header switch are unavailable.

**Recommendation**
1. Move the keymaps and signature setup into the existing `LspAttach` autocmd and stop setting `on_attach`.
2. Set `capabilities` only when a server entry actually overrides something.

<a id="lsp-4"></a>
### 🟡 LSP-4 — Signature trigger check is wrong at column 0 and crashes without triggers
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 1 Business logic, 6 Error handling |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/utils.lua:45-57` |

**Evidence** Line `local x = f(` with the cursor at column 0 returned `true`. A `nil` trigger list raised `bad argument #1 to 'ipairs'`.

**Problem** `sub(pos - 1, pos - 1)` with `pos = 0` reads the last character of the line. `triggerCharacters` is optional in the protocol.

**Impact** Spurious popups; an error on each `CursorHold` with a server that omits the list.

**Recommendation**
1. Return `false` when `pos == 0` or the list is `nil`.

<a id="lsp-5"></a>
### 🟡 LSP-5 — `LspDetach` highlight cleanup is not tied to its buffer
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 10 |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/utils.lua:30-39` |

**Evidence** After two buffers, group `highlight_symbol` held two `LspDetach` autocmds with no buffer.

**Problem** The autocmd has no `buffer`, so it fires when any client detaches from any buffer, and the per-buffer clear on re-attach does not remove it.

**Impact** Autocmds accumulate, and a detach elsewhere disables symbol highlighting in this buffer.

**Recommendation**
1. Add `buffer = bufnr` to that autocmd.

<a id="lsp-6"></a>
### 🟡 LSP-6 — Missing `flock` is reported as "another install is running"
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 6 Error handling, 12 Operations |
| **Status** | NEW |
| **Location** | `scripts/install_jdtls.sh:65-69`, `:76-81` |

**Evidence** Ran the script with a `PATH` without `flock`: `flock: command not found`, then `ERROR: another jdtls install is running`.

**Problem** `acquire_lock` runs before `check_dependencies`.

**Impact** Misleading message on systems without `flock` (for example macOS).

**Recommendation**
1. Call `check_dependencies` before `acquire_lock`.

<a id="lsp-7"></a>
### 🟡 LSP-7 — Leftover expressions and unused state
| | |
|---|---|
| **Severity** | Low |
| **Categories** | 9 Design, 10 Language idioms |
| **Status** | NEW |
| **Location** | `diagnostic.lua:10,41-44,52-57`, `utils/jump.lua:88`, `lua/plugins/mason.lua:25` |

**Evidence** Code reading.

**Problem** `"✘" and "󰅚"` and `false and {...}` are toggles left in place. `linehl` groups set only `sp`, so they should have no visible effect. `history.forward` is recorded but nothing reads it. `math.floor(#cpu / 2)` is `0` on a one-CPU machine.

**Impact** Harder to read; installs may stall on a single CPU (not tested).

**Recommendation**
1. Keep only the chosen values; use `math.max(1, ...)`.

<a id="lsp-8"></a>
### 🔵 LSP-8 — `jdtls` is downloaded and installed automatically
| | |
|---|---|
| **Severity** | Info |
| **Categories** | 3 Security, 7 External integration |
| **Status** | NEW |
| **Location** | `lua/plugins/mason_lspconfig/utils/manual_install.lua:36-52`, `scripts/install_jdtls.sh:130-141` |

**Evidence** Code reading. The download was not run (no network in the sandbox).

**Problem** Intentional. The SHA-256 comes from the same server as the archive, so it detects corruption, not tampering.

**Impact** Starting Neovim on a new machine downloads and installs without asking.

**Recommendation**
1. Keep; optionally record the expected SHA-256 in the repository next to the version.

---

## Checked, no issue found
- `<A-i>` jumped to a definition and `<A-o>` returned to the exact position.
- `gbr` listed 3 references in Telescope with `lua_ls`.
- The install script extracts to a staging folder before swapping it in, and locks against parallel runs.
