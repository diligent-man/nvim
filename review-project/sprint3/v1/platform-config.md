# Platform, config and deployment

[Back to the README](README.md)

## Overview

- **Scope:** [mason_lspconfig.lua](../../../lua/plugins/mason_lspconfig/mason_lspconfig.lua), the jdtls entry of [servers.lua](../../../lua/plugins/mason_lspconfig/utils/servers.lua), [init.lua](../../../lua/plugins/java/init.lua), [Container.lua](../../../lua/plugins/java/Container.lua), `lazy-lock.json`, [sandbox.sh](../../../tests/sandbox.sh).
- **Assumptions:** the user restarts the language server with `:LspRestart`, as the comment in [on_attach.lua:58](../../../lua/plugins/mason_lspconfig/utils/on_attach.lua) says.
- **Flow:** `servers.lua` marks jdtls `enable = false`, so `mason_lspconfig.lua` neither configures nor enables it; the lazy.nvim spec loads nvim-jdtls on the first Java buffer; `Container` wires the classes.

**Checked and holding:**
- `nvim-jdtls` is at the pin `6e9d953f`, and `lazy-lock.json` gained only that line.
- Only `Container.lua` and `init.lua` of `lua/plugins/java/` use `require(`.
- Other servers are configured as before: the new condition `cfg.enable ~= false` is true for every other entry.
- `sandbox.sh` mounts jdtls and `~/.m2/repository` read-only; `test_sandbox` passes.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [CFG-1](#cfg-1) | 🔴 High | NEW | `:LspRestart` replaces the server with nvim-lspconfig's jdtls, which runs code from status messages and writes files into the project |
| [CFG-2](#cfg-2) | 🔵 Info | NEW | The test README does not name what the Java tests now need |

<a id="cfg-1"></a>
### CFG-1: `:LspRestart` brings up nvim-lspconfig's jdtls instead of ours

- **Severity:** 🔴 High
- **Categories:** 2 End-to-end flow, 3 Security, 7 External integration, 12 Operations and build
- **Status:** NEW
- **Location:** [servers.lua:101](../../../lua/plugins/mason_lspconfig/utils/servers.lua), [mason_lspconfig.lua:56](../../../lua/plugins/mason_lspconfig/mason_lspconfig.lua), [on_attach.lua:58](../../../lua/plugins/mason_lspconfig/utils/on_attach.lua)

**Evidence.** Temporary test with the real server: `.git` at the top, a Maven project in `app/`, `app/src/main/java/Main.java` open and ready, then `:LspRestart`.

| | Before | After `:LspRestart` |
|---|---|---|
| Command | `jdtls`, Lombok agent, `-Xmx4G`, no metadata files, per-project `-data` | `jdtls -configuration ~/.cache/jdtls/config -data ~/.cache/jdtls/workspace` |
| Root | `app/` | the top folder |
| Files in `app/` | `pom.xml`, `src`, `target` | also `.classpath`, `.project`, `.settings` |
| A `language/status` message `x" . writefile([], "...") . "` given to the client's handler | shown as text (`test_lsp.py`) | **the file is written** |

Opening `Other.java` afterwards gave that buffer **two** jdtls clients (nvim-lspconfig's and ours).

**Problem.** `:LspRestart` of nvim-lspconfig v2.4.0 on this Neovim is `vim.lsp.enable(name, false)` then `vim.lsp.enable(name)`. With no argument it does this for every running client. `vim.lsp.enable("jdtls")` takes the config from the `lsp/jdtls.lua` files of nvim-lspconfig and nvim-jdtls. This sprint removed the two things which made that config harmless: the override of `language/status` in `servers.lua`, and the `vim.lsp.config("jdtls", ...)` call (skipped by `enable = false`). `:LspStart jdtls` takes the same route (read, not run).

**Impact.**
- The status handler runs `echo "<message>"`: a quote in a message which the server builds, also from names in the project, is evaluated. This is the hole `test_jdtls_status_is_shown_as_text` guards; the test now checks only our own config.
- Metadata files appear in the user's repositories (an anti-goal of the design).
- No Lombok, so false errors; a second server appears with the next file.
- It is a regression of this sprint: before, the override applied to restarts too.

**Recommendation.** Register `jdtls` with Neovim so that enabling it hands over to our server, at startup (for example in the `init` of the lazy.nvim spec): `vim.lsp.config("jdtls", { root_dir = function(bufnr) <server>:start(bufnr) end })`, never calling `on_dir`, and give that config the safe `language/status` handler too. Tried in a temporary test (`root_dir` only, set after startup): `:LspRestart` then restarted our server with the same root and workspace, and no metadata file appeared. Add a test which runs `:LspRestart` and checks for one client, our command and the safe handler.

<a id="cfg-2"></a>
### CFG-2: test requirements not written down

- **Severity:** 🔵 Info
- **Categories:** 11 Testing, 12 Operations and build
- **Status:** NEW
- **Location:** [tests/README.md](../../../tests/README.md), [sandbox.sh:36-39](../../../tests/sandbox.sh)

**Evidence.** Read.

**Problem.** The Java tests need jdtls in `~/App`, a JDK in `/usr/lib/jvm` and `lombok-1.18.46.jar` in `~/.m2`. The README says "plugins and Mason packages" only.

**Impact.** On another machine the suite, and so the `pre-push` hook, fails without saying why in advance (`lombok_jar` does name the missing jar).

**Recommendation.** One sentence in the test README. The plan's Task 8 covers only the main README.
