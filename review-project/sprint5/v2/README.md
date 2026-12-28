# Review v2: re-verification of v1

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (`6e9d953f`), nvim-dap (`844fb68f`), nvim-dap-view (`9006e21a`); jdtls 1.64.0; tests in Python 3.14.4 driving a real editor inside `bwrap` |
| Scope | [RUN-1](../v1/run-and-test.md#run-1) to [RUN-5](../v1/run-and-test.md#run-5), [DBG-1](../v1/debug-session.md#dbg-1), [DBG-2](../v1/debug-session.md#dbg-2), [TST-8](../v1/tests-and-design-rules.md#tst-8), [TST-9](../v1/tests-and-design-rules.md#tst-9), [TST-10](../v1/tests-and-design-rules.md#tst-10), [DES-2](../v1/tests-and-design-rules.md#des-2), and the fix diff `0e4e0f6^..0e4e0f6` |
| Code reviewed | `git archive` copies of `0e4e0f6`; line numbers are those of that commit. It includes the work of Tasks 6 and 7, which this version does not review |
| Test baseline | `test_java_debug`, `test_java_server`, `test_java_project`, `test_java_spring`, `test_hostile_java` and `test_core` on the copy, run once: **127 passed, 0 failed**, 636 s. The rest of the suite was not run here (the developer reports only the known `rg` failure) |
| Verification | Temporary probes in the sandbox with the real jdtls, four mutants, and one trial of a fix, all in temporary copies |
| Open findings | 🔴 0 · 🟠 0 · 🟡 3 · 🔵 21 (1 🟡 and 16 🔵 carried from earlier sprints) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `CONFIRMED`, `unchanged Info`.

## Overall Verdict

**No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

All eleven findings in scope are fixed. The fix brings two small defects and two points to note:

- [TRM-1](#trm-1) 🟡: keys which follow `:terminal` at once (mapping, macro, paste) no longer reach the shell whole. It concerns every terminal of the config. A two-line change cured it in a trial.
- [RUN-8](#run-8) 🟡: the 60 s limit of one lookup can end the wait of a later one.
- [DBG-4](#dbg-4) and [RUN-9](#run-9) 🔵.

Left open on purpose: [RUN-6](../v1/run-and-test.md#run-6), [RUN-7](../v1/run-and-test.md#run-7), [DBG-3](../v1/debug-session.md#dbg-3) 🔵.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Running and testing | 0 | 0 | 1 | 3 | [v1](../v1/run-and-test.md), new below |
| Debug session | 0 | 0 | 0 | 2 | [v1](../v1/debug-session.md), new below |
| Terminals of the editor core | 0 | 0 | 1 | 0 | new below |
| Tests and design rules | 0 | 0 | 0 | 0 | [v1](../v1/tests-and-design-rules.md) |
| Carried from earlier sprints, not probed | 0 | 0 | 1 | 16 | [v1](../v1/README.md#findings-by-feature) |
| **Total** | **0** | **0** | **3** | **21** | |

**Carried, not in scope:** JDT-6 🟡; Info: EDT-4, EDT-5, JDT-3, JDT-5, JDT-8, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2.

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Running and testing | Debug session | Terminals | Tests and rules |
|---|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | ✅ | n/a |
| 2 End-to-end flow | ⚠️ | ⚠️ | ⚠️ | n/a |
| 4 Transactions and data | ✅ | ✅ | ✅ | n/a |
| 5 Concurrency and idempotency | ⚠️ | ✅ | ⚠️ | n/a |
| 6 Error handling and resources | ⚠️ | ✅ | ✅ | n/a |
| 7 External integration | ✅ | ⚠️ | ✅ | n/a |
| 9 Design | ✅ | ✅ | ✅ | ✅ |
| 11 Testing | ✅ | ✅ | ⚠️ | ✅ |

## Remediation Priorities

None is required to finish the sprint. If fixed now: [TRM-1](#trm-1), then [RUN-8](#run-8).

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [RUN-1](../v1/run-and-test.md#run-1) 🔴 insert mode after a launch | **fixed** | Real server, real keys: normal mode at the breakpoint, ` dn` steps from 3 to 4, buffer unmodified; normal mode after repeated `jr` and `jt`. With the old autocmd, `test_run_main`, `test_breakpoint_stops_and_steps` and the new `test_core` test all fail |
| [RUN-2](../v1/run-and-test.md#run-2) 🟠 no output of a run | **fixed** | `jr` and `jt` show the program's terminal, also on repeated runs and from a second tab; no error message. With the new listener switched off, `test_run_main` fails. One case: [RUN-9](#run-9) |
| [RUN-3](../v1/run-and-test.md#run-3) 🟠 unsaved changes | **fixed**, by refusing as chosen | A hidden, changed `Helper.java`: `jr` and `dc` say `not saved: Helper.java. Save first` and no list comes; two files give `+1`; after `:wa` it runs. `jt` is covered by `test_unsaved_changes_are_not_run` |
| [RUN-4](../v1/run-and-test.md#run-4) 🟡 random order | **fixed** | Three classes, 5 lists, all `Main,Other,Third` |
| [RUN-5](../v1/run-and-test.md#run-5) 🟡 no sign of a start | **fixed** | `jr jr`: one list, `still looking for main classes`, then `looking for main classes`. Limit: [RUN-8](#run-8) |
| [DBG-1](../v1/debug-session.md#dbg-1) 🟡 `dc` outside Java | **fixed** | `start debugging from a Java file`, from the panel (test) and a text file (probe). See [DBG-4](#dbg-4) |
| [DBG-2](../v1/debug-session.md#dbg-2) 🟡 `<C-c>` traceback | **fixed** | `test_step_into_and_out_of_a_conditional_breakpoint` sends `<C-c>`. The same fix at the goals prompt: `test_goal_runner`, with a stand-in |
| [TST-8](../v1/tests-and-design-rules.md#tst-8) 🟡 tests hid the faults | **fixed** | `press_at` asserts normal mode instead of leaving insert mode; the two mutants above fail |
| [TST-9](../v1/tests-and-design-rules.md#tst-9) 🟡 untested keys | **fixed** | `di` and `do` swapped: fails. `dB` without its condition: fails. `jD` is now pressed by `test_run_a_test_class` |
| [TST-10](../v1/tests-and-design-rules.md#tst-10) 🟡 fixed wait | **fixed**, in `f9b26cc` | [test_java_debug.py:273](../../../tests/test_java_debug.py) waits up to 60 s for the message; passed on a loaded machine |
| [DES-2](../v1/tests-and-design-rules.md#des-2) 🟡 unused `notify` | **fixed** | By reading: `DebugSession:continue` calls it; the test asserts the message |
| [RUN-6](../v1/run-and-test.md#run-6), [RUN-7](../v1/run-and-test.md#run-7), [DBG-3](../v1/debug-session.md#dbg-3) 🔵 | unchanged Info | Left open on purpose, not probed again |
| The 17 carried findings | unchanged | Not in scope |

**Terminals elsewhere.** With the fixed autocmd, insert mode still starts for `:terminal`, `:split | terminal`, `:tabnew | terminal`, `:vsplit term://bash`, `:e term://bash` and a copy of the goals terminal of `Container.lua`. A terminal which is left in the same command no longer leaves insert mode in the file window, as it did before. The exception is [TRM-1](#trm-1).

## New findings

<a id="trm-1"></a>
### TRM-1: typed-ahead keys miss a new terminal

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 5 Concurrency and idempotency, 11 Testing
- **Status:** NEW (comes with the fix of RUN-1)
- **Location:** [autocmd.lua:94-106](../../../lua/core/autocmd.lua)

**Evidence.** `:terminal`, Enter and `echo ab$((1+1))`, Enter, arriving together:

| Source of the keys | `0e4e0f6^` | `0e4e0f6` |
|---|---|---|
| one write (as a paste) | prints `ab2` | the shell gets `b$((1+1))`, a **fragment** of the line, and runs it |
| a mapping `:terminal<CR>...<CR>` | prints `ab2` | nothing reaches the shell |
| a macro replayed with `@q` | prints `ab2` | nothing reaches the shell |

**Problem.** `startinsert` now waits for a `vim.schedule`, which runs after the keys already waiting. They are read as normal-mode commands; the first `a` or `i` among them enters terminal mode and the rest goes to the shell.

**Impact.** A mapping or macro which opens a terminal and types into it stops working, and a pasted line can be run in part. The config has no such mapping, and typing by hand is slow enough.

**Recommendation.** Start insert mode at once, as before, and take it back afterwards where the buffer was current only for the event:

```lua
if vim.g.SessionLoad == 1 or args.buf ~= vim.api.nvim_get_current_buf() then
    return
end
vim.cmd.startinsert()
vim.schedule(function()
    if args.buf ~= vim.api.nvim_get_current_buf() then
        vim.cmd.stopinsert()
    end
end)
```

Tried in a copy: the three cases print `ab2` again, and `test_run_main`, `test_breakpoint_stops_and_steps` and the terminal test of `test_core` pass. Add one of the cases to that test.

<a id="run-8"></a>
### RUN-8: the give-up timer is not tied to its lookup

- **Severity:** 🟡 Low
- **Categories:** 5 Concurrency and idempotency, 6 Error handling and resources
- **Status:** NEW (comes with the fix of RUN-5)
- **Location:** [JavaRunner.lua:87-97](../../../lua/plugins/java/JavaRunner.lua)

**Evidence.** A class test with fakes, `SLOW_MS` 600 and `GIVE_UP_MS` 1500. First `jr` answered at once; a second at 1.0 s left unanswered; a third at 1.8 s: **3 lookups** were started, and the second never said `looking for main classes`.

**Problem.** Both timers compare the server's id only. The give-up timer of an answered lookup clears the guard of the next one.

**Impact.** With the real 60 s: a slow lookup started within 60 s of an earlier one can lose its message and be started twice, which gives two lists. By reading: after a lookup which never answers, for example with java-debug-adapter missing, `jr` says `still looking for main classes` for up to a minute instead of the error.

**Recommendation.** Number the lookups and let each timer act on its own number only. Not tried.

<a id="dbg-4"></a>
### DBG-4: `launch.json` is no longer offered

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow, 7 External integration
- **Status:** NEW (comes with the fix of DBG-1)
- **Location:** [DebugSession.lua:33-45](../../../lua/plugins/java/DebugSession.lua)

With a `.vscode/launch.json` in the folder, `dap.continue()` from a text file offers its entries (run in the probe). `dc` there now says `start debugging from a Java file`, because only `dap.configurations` of the filetype is asked. In a Java file `dc` never read `launch.json`. The design does not mention it, and no `launch.json` was found in the Java projects. If it is wanted, ask `dap.providers` or leave it.

<a id="run-9"></a>
### RUN-9: a run beside a stopped session drops out of view

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow
- **Status:** NEW (a limit of the fix of RUN-2)
- **Location:** [init.lua:51](../../../lua/plugins/java/init.lua)

While `Main` was stopped at a breakpoint, `jr` chose `Other`, which prints one line and ends. 10 s later the window showed the terminal of the stopped `Main` again, not the output of `Other`. nvim-dap-view follows the current session, and the current one is the stopped one once the run has ended.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Real server: `dc`, `dn`; repeated `jr`; `jt` alone and from a second tab | RUN-1, RUN-2 fixed |
| A run beside a stopped session | RUN-9 |
| Unsaved hidden file, two files, `:wa`; 5 lists; `jr jr` | RUN-3, RUN-4, RUN-5 fixed |
| Class test of the timers | RUN-8 |
| `launch.json` with `dap.continue()` and with `dc` | DBG-4 |
| Ways of opening a terminal, before and after the fix; the proposed change | TRM-1 |
| 4 mutants: old autocmd, no listener, `di`/`do` swapped, `dB` without condition | all 4 fail a test |

## Review Limitations

- As asked, only the findings in scope and what their fix touches were probed, and only the Java test files and `test_core` were run.
- The machine was loaded (load 12 to 36).
- The new listener calls nvim-dap-view's console functions, which assert that a session exists. By reading, a program which ends before the answer to `launch` is handled could raise an error; 13 short runs did not.
- Only unsaved files which jdtls has open are checked. A changed `application.properties` or other resource is not, and was not probed.
- `<leader>jg` itself was not pressed; its terminal was checked with a copy of its three lines.
- The terminals of plugins (the floating one of lazy.nvim, previews of Telescope) were not tried.
- Unmanaged folders only, no Maven, Gradle or Spring Boot project.
- The plan was not changed. The line for Task 5: `**Review:** [Sprint 5 v2](../../../review-project/sprint5/v2/README.md) (0 High, 0 Medium open)`.
