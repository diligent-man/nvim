# Server config and life cycle

[Back to the README](README.md)

## Overview

- **Scope:** [ServerConfig.lua](../../../lua/plugins/java/ServerConfig.lua), [Readiness.lua](../../../lua/plugins/java/Readiness.lua), [eclipse-format.xml](../../../misc/java/eclipse-format.xml), [Workspace.lua](../../../lua/plugins/java/Workspace.lua) as now used.
- **Assumptions:** the plan's Review Focus: "The same project open in a second Neovim window: jdtls quits there; one message says why and where the log is."
- **Flow:** `build(root)` gives command, settings, bundles, capabilities and handlers; `on_init` hands the client to `Readiness`; `on_exit` reports a failed exit.

**Checked and holding:**
- Command, runtimes, format profile and bundles are as the plan lists them; `test_config_takes_any_bundle_provider` covers them with fakes.
- Lombok members are no error; a Maven import writes no `.project`, `.classpath`, `.settings` or `bin` (`target/` is written, as Maven does).
- The status message is shown as text by our handler.
- `:LspStop` after the import and a forced stop: no message of ours, no process left.

**Rulings of the implementer:**

| Ruling | Judgement |
|---|---|
| `Readiness:watch` takes only the client | Right: nothing uses a root. The plan's Classes table still says `watch(client, root)` |
| No exit report for status 143 | Right. An outside `SIGTERM` is still reported by Neovim itself. No test pins it ([TST-5](tests-and-design-rules.md#tst-5)) |
| `start_or_attach` runs inside `nvim_buf_call` | Right for an upstream which takes the current buffer. No test pins it ([TST-5](tests-and-design-rules.md#tst-5)) |
| The implicit save is left as upstream does it | Not agreed: [JDT-2](server-start.md#jdt-2) |

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [SRV-1](#srv-1) | 🟠 Medium | NEW | A second editor on the same project does not fail: two servers share one workspace, and no message appears |
| [SRV-2](#srv-2) | 🔵 Info | NEW | `:JdtRestart` prints a deprecation warning |
| [SRV-3](#srv-3) | 🔵 Info | NEW | Each project's server may take 4 GB |

<a id="srv-1"></a>
### SRV-1: two servers on one workspace

- **Severity:** 🟠 Medium
- **Categories:** 2 End-to-end flow, 5 Concurrency and idempotency, 11 Testing
- **Status:** NEW
- **Location:** [ServerConfig.lua:93-104](../../../lua/plugins/java/ServerConfig.lua) (the message), [ServerConfig.lua:49-54](../../../lua/plugins/java/ServerConfig.lua) (`-configuration`, `-data`)

**Evidence.** Temporary tests with the real server:
- Two editors on one project: two Java processes run, the second becomes ready and reports diagnostics. No `jdtls stopped` message. The workspace has no `data/.metadata/.lock`, and its log names no lock.
- Quit and open again at once: the old process is still running (it is gone within 15 s), and the new one starts on the same `-data`.
- One round of edits in both editors, then a reopen: **no damage seen**, no new error in the log.

**Problem.** The plan's premise is false for this jdtls: it does not lock its workspace. Two processes write the same index, project state and OSGi configuration. `test_server_exit_is_reported` uses a stand-in which exits 13, so the real case was never run.

**Impact.** The promised message never comes, and its hint ("open in another Neovim?") is shown for other failures only. Eclipse does not support a shared workspace; the likely result is a stale or broken index which needs the folder removed. This was not reproduced. Each server also takes its own heap.

**Recommendation.** This contradicts the plan, so it is for the user to choose:
1. give a second editor a second workspace (a lock file of our own, by process id, then `<name>-<digest>-2`), so both work; or
2. take the lock and, when it is held, start no server and say so; or
3. accept it, and correct the Review Focus line and the exit message.

<a id="srv-2"></a>
### SRV-2: `:JdtRestart` is deprecated upstream

- **Severity:** 🔵 Info
- **Categories:** 7 External integration
- **Status:** NEW
- **Location:** upstream `lua/jdtls/setup.lua` (`M.restart`)

**Evidence.** Temporary test: the restart works and keeps our config; `:messages` shows `vim.lsp.start_client() is deprecated`.

**Problem.** nvim-jdtls uses a function which Neovim will remove.

**Impact.** None today. `:JdtWipeDataAndRestart` uses it too in a non-Java buffer (read).

**Recommendation.** None; recheck when Neovim or the pin moves.

<a id="srv-3"></a>
### SRV-3: memory per project

- **Severity:** 🔵 Info
- **Categories:** 8 Performance
- **Status:** NEW
- **Location:** [ServerConfig.lua:16](../../../lua/plugins/java/ServerConfig.lua)

**Evidence.** Read; the design sets the value. Not measured.

**Problem.** Every root opened starts a server with a heap of up to 4 GB, and it runs until the editor quits.

**Impact.** Files of several projects (or of the root `so-main` leaves outside, [ROOT-10](../../sprint1/v2/README.md#root-10)) can take much of the machine's memory.

**Recommendation.** Tell the user in the README.
