[Back to the README](README.md)

# Running and testing

## Overview

**Scope.** [JavaRunner.lua](../../../lua/plugins/java/JavaRunner.lua), the keys `jr`, `jt`, `jT`, `jd`, `jD` in [JavaKeymaps.lua](../../../lua/plugins/java/JavaKeymaps.lua), the nvim-dap and nvim-dap-view specs in [init.lua](../../../lua/plugins/java/init.lua), and the contracts they call: `jdtls.dap`, `dap.run`, the terminal of a launch, and the config's own `TermOpen` autocmd in [autocmd.lua](../../../lua/core/autocmd.lua). Line numbers are those of `ec437ce`.

**Flow.** Key, then `Readiness:check`, then nvim-jdtls asks jdtls for the main class or the test, then `dap.run`. java-debug asks Neovim to start the program in a terminal buffer. nvim-dap-view shows that buffer when the session is configured.

**Assumptions.** "Run" means the code the user sees, and its output is visible. The plan says "program output shows in a split".

**Probed with the real jdtls, in unmanaged folders:** one and several main classes, the list cancelled, a key pressed twice, unsaved changes, save and run at once, compile errors in the main class and in another file, a passing and a failing test, a run while a session is active, `:qa` during a run.

**Works as intended.** A cancelled list starts nothing and says nothing. A passing test gives `1 succeeded`; a failing one fills the quickfix list. `:w` followed at once by `jr` ran the new code, 4 of 4 times in a one-class project. `:qa` during a run kills the program.

## Findings summary

| ID | Severity | Problem |
|---|---|---|
| [RUN-1](#run-1) | 🔴 High | A launch leaves the editor in insert mode in the Java file; the next keys are typed into the source |
| [RUN-2](#run-2) | 🟠 Medium | `jr` shows no program output at all, and says nothing |
| [RUN-3](#run-3) | 🟠 Medium | Unsaved changes: the old code runs or is debugged, with no warning |
| [RUN-4](#run-4) | 🟡 Low | The list of main classes is in a random order |
| [RUN-5](#run-5) | 🟡 Low | Nothing is said for 9 to 17 s after the first `jr`; a second press gives a second list |
| [RUN-6](#run-6) | 🔵 Info | `jr` while the same main class is running or debugged replaces that session without a word |
| [RUN-7](#run-7) | 🔵 Info | A program with compile errors is launched without a question |

<a id="run-1"></a>
## RUN-1: a launch leaves insert mode on in the source file

- **Severity:** 🔴 High
- **Categories:** 2 End-to-end flow, 4 Transactions and data, 7 External integration, 11 Testing
- **Status:** NEW
- **Location:** [autocmd.lua:92-98](../../../lua/core/autocmd.lua), reached from [JavaRunner.lua:49](../../../lua/plugins/java/JavaRunner.lua) and [JavaRunner.lua:63](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** Real keys, nothing typed in between. Breakpoint on line 4, ` dc`, the session stops there, then ` dn`:

| Step | Mode | Session | Line 4 of the buffer |
|---|---|---|---|
| stopped | **insert** | line 4 | `        java.nio.file.Files.writeString(...)` |
| after ` dn` | **insert** | still line 4 | `         dnjava.nio.file.Files.writeString(...)`, buffer modified |

The editor was also in insert mode, in the Java buffer, after `jr`, `jt` and `jd`. In a copy with only `vim.cmd.startinsert()` of that autocmd removed, the mode stayed normal after `jr` and `dc`, and ` dn` without Esc stepped from line 3 to 4. `attach` starts no terminal and is not affected.

**Problem.** nvim-dap starts the program with `jobstart` inside `nvim_buf_call(terminal_buf, ...)`. In the `TermOpen` callback the terminal buffer is therefore the current one, the check `args.buf == current buf` passes, and `startinsert` takes effect in the window the user is in: the Java file. The autocmd is older than the sprint; the sprint is the first to start terminals this way.

**Impact.** The main debugging loop does not work: after `dc` the step keys do not step. They are written into the source file, as are `jt`, `dt` and any normal-mode command. `u` removes the text; a `:w` or a later run keeps it.

**Recommendation.** Decide after the callback has returned: in a `vim.schedule`, start insert mode only if the current buffer is still `args.buf`. Remove the `stopinsert` of the tests ([TST-8](tests-and-design-rules.md#tst-8)) so they guard it. Not tried.

<a id="run-2"></a>
## RUN-2: `jr` shows nothing

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow, 7 External integration
- **Status:** NEW
- **Location:** [init.lua:30-33](../../../lua/plugins/java/init.lua), [JavaRunner.lua:49](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** A `main` which prints `HELLO-OUTPUT`, run with ` jr`, once ending at once and once sleeping 20 s:

| Key | Windows afterwards | Terminal buffer | Messages |
|---|---|---|---|
| `jr` | the Java file only | holds `HELLO-OUTPUT`, shown nowhere | none |
| `dc` | the Java file and `dap-view-term` | shown | none |

The events of a `jr` session were `event_terminated` only; `dc` gave `event_initialized` and `configurationDone`. `du` afterwards does show the terminal.

**Problem.** nvim-dap-view's `auto_toggle = "open_term"` opens the window on `configurationDone` (`dap-view/listeners.lua`), which a launch with `noDebug` does not reach.

**Impact.** The run key has no visible effect. A Spring Boot application runs unseen until `du` or `dt`. A program which fails at once, also with a compile error, fails unseen. `jt` and `jT` are less affected: they print the pass and fail counts, but the test's own output is hidden the same way.

**Recommendation.** Open the terminal window for runs without a debugger too, for example from `JavaRunner` through an injected panel, or with a `dap.listeners.after.launch` in the `config` of the spec. Let a test look for the window. Not tried.

<a id="run-3"></a>
## RUN-3: unsaved changes are not run, and nothing says so

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow, 4 Transactions and data
- **Status:** NEW
- **Location:** [JavaRunner.lua:33-64](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** In each case the buffer was modified and not saved:

| Key | Buffer | What happened |
|---|---|---|
| `jr` | writes `main-v2` | `main-v1` was written |
| `jt` | the test writes `v2` | `v1` was written, then `✓ 1 succeeded` |
| `dc` | two lines added above, breakpoint on `String.join` (buffer line 5) | the debugger shows that line as the stop, verified. The program is really stopped at `Thread.sleep`, line 5 of the file: the marker file, written after `String.join`, already exists |

**Problem.** jdtls compiles the files on disk. The runner neither writes modified buffers nor mentions them, while the server's test positions and nvim-dap's breakpoints come from the buffer.

**Impact.** A test passes for code which was never run. In the debugger the highlighted line is not the line about to run.

**Recommendation.** Before a launch or a test, write the modified Java buffers of the project, or stop with a message naming them. Writing does not format, so the design's rule holds. Saving and running at once needed no wait in the probe; a large project was not tried.

<a id="run-4"></a>
## RUN-4: the list of main classes changes its order

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 7 External integration
- **Status:** NEW
- **Location:** [JavaRunner.lua:45](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** Three main classes, `jr` pressed 10 times: 5 different orders, among them `Other,Third,Main`, `Main,Third,Other` and `Third,Other,Main`. In another probe, choosing `1` ran `Main` the first two times and `Other` the third.

**Problem.** `fetch_main_configs` appends each class when its classpath answer arrives, and the runner shows that order. The list is `inputlist`, answered by number.

**Impact.** The habit `jr`, `1`, Enter runs a different class each time.

**Recommendation.** Sort `configs` by name before the list. Not tried.

<a id="run-5"></a>
## RUN-5: no sign that a run is starting

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 5 Concurrency and idempotency, 8 Performance
- **Status:** NEW
- **Location:** [JavaRunner.lua:33-53](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** First `jr` of a server: the list appeared after 9.1 s, and in one-class projects the program had run after 11.6 to 16.8 s. `:messages` stayed empty. `jr jr` gave two lists. The load was 13 to 30 on 32 CPUs. Later presses took 0.2 to 2.4 s.

**Impact.** The user presses again, or goes on typing and the list, which reads keys, appears under their hands.

**Recommendation.** Say `looking for main classes` at once and ignore a second `jr` until the answer is there, as `Editor:format` does. Not tried.

<a id="run-6"></a>
## RUN-6: the same name replaces the session

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic
- **Status:** NEW
- **Location:** [JavaRunner.lua:49](../../../lua/plugins/java/JavaRunner.lua)

`dap.run` restarts a session whose configuration has the same name. `jr` while `Main` was running ended that process and started another. `jr` while `Main` was stopped at a breakpoint ended the debugging and ran it without breakpoints. A restart is a fair meaning of the key; a message would make it visible. `jt` while a `main` was stopped opened a second session and returned to the first.

<a id="run-7"></a>
## RUN-7: compile errors do not stop a launch

- **Severity:** 🔵 Info
- **Categories:** 6 Error handling and resources
- **Status:** NEW
- **Location:** [JavaRunner.lua:38-52](../../../lua/plugins/java/JavaRunner.lua)

With an error in `main`, the program was launched and threw `java.lang.Error: Unresolved compilation problem`, in the terminal which `jr` does not show ([RUN-2](#run-2)). With an error in another file only, it ran normally. That is how the Eclipse compiler works; VS Code asks before it goes on, nvim-jdtls does not. The diagnostics stay visible in the buffer.
