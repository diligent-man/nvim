[Back to the README](README.md)

# Debug session

## Overview

**Scope.** [DebugSession.lua](../../../lua/plugins/java/DebugSession.lua), the global `<leader>d` keys of [JavaKeymaps.lua:75](../../../lua/plugins/java/JavaKeymaps.lua), their wiring in [Container.lua](../../../lua/plugins/java/Container.lua), and the which-key group. Line numbers are those of `ec437ce`. The worst thing found while debugging is filed with the launches: [RUN-1](run-and-test.md#run-1).

**Probed with the real jdtls and java-debug:** breakpoint, step over, into and out of an own method and a JDK method; `du`, `dt` and `dn` without a session; `dc` from the panel and terminal windows; a test while a session is stopped; `da` with nothing listening, with a listening program, from a text file and an empty buffer, and while a session is stopped; `dB` cancelled; `:qa` while stopped and while attached; the keys against those already mapped.

**Works as intended.**

| Probe | Result |
|---|---|
| `<leader>d` maps before the first Java file | none, so nothing is overridden |
| after it | the nine keys of the plan, global; no buffer-local `<leader>d` map |
| `di` and `do` in an own method, `dn` | step as named |
| `dt`, `dn` without a session; `du` without one | nothing; the panel opens |
| `da`, nothing listening | `Error on attach: ... Failed to attach to 127.0.0.1:5005`; the session is closed, and one which was stopped goes on |
| `da` from a text file, program listening | attaches |
| `:qa` while stopped | the program is gone within 0.5 s |
| `:qa` while attached | the program lives on, as it should |

## Findings summary

| ID | Severity | Problem |
|---|---|---|
| [DBG-1](#dbg-1) | 🟡 Low | `dc` without a session, from a panel or terminal window, asks the user to configure nvim-dap |
| [DBG-2](#dbg-2) | 🟡 Low | `<C-c>` at the condition prompt raises a traceback |
| [DBG-3](#dbg-3) | 🔵 Info | `di` into a JDK method shows nothing |

<a id="dbg-1"></a>
## DBG-1: `dc` outside a Java buffer, without a session

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 6 Error handling and resources
- **Status:** NEW
- **Location:** [DebugSession.lua:33-42](../../../lua/plugins/java/DebugSession.lua)

**Evidence.** After a run, `du`, then `dc`:

| Window | Message |
|---|---|
| program's terminal | ``No configuration found for `dap-view-term`. You need to add configs to `dap.configurations.dap-view-term` (See `:h dap-configuration`)`` |
| panel | the same with `dap-view` |

**Problem.** The keys are global so that they work from these windows, but without a session `continue` starts the main class only from a Java buffer. Elsewhere `dap.continue()` looks for configurations of that filetype.

**Impact.** To start again the user has to go back to the Java window, and the message points at the wrong cure. Any non-Java buffer gives it.

**Recommendation.** Outside a Java buffer, either run `dap.run_last()` or say `start from a Java file` through the `notify` which the class already gets and does not use ([DES-2](tests-and-design-rules.md#des-2)). Not tried.

<a id="dbg-2"></a>
## DBG-2: an interrupted prompt ends in a traceback

- **Severity:** 🟡 Low
- **Categories:** 6 Error handling and resources
- **Status:** NEW
- **Location:** [DebugSession.lua:87-93](../../../lua/plugins/java/DebugSession.lua)

**Evidence.** ` dB`, then `<C-c>`: `E5108: Lua: Keyboard interrupt`, with a stack traceback through `DebugSession.lua:88` and `JavaKeymaps.lua`. Esc leaves without a message.

**Problem.** `vim.fn.input` throws on `<C-c>`.

**Recommendation.** `pcall` the input and treat a failure as empty. Not tried.

<a id="dbg-3"></a>
## DBG-3: no source for JDK frames

- **Severity:** 🔵 Info
- **Categories:** 7 External integration
- **Status:** NEW
- **Location:** [DebugSession.lua:67](../../../lua/plugins/java/DebugSession.lua)

`di` on `String.join(...)` stops the program inside `String.join`, but java-debug sends that frame with no source, so the cursor stays on the calling line and nothing is said. `do` comes back. The JDKs here have their `src.zip`. Why no source is sent was not examined, and projects with a build file were not tried.
