# Review v2: re-verification of v1

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python 3.14.4 driving a real editor inside `bwrap` |
| Scope | [GOL-1](../v1/goals.md#gol-1) to [GOL-5](../v1/goals.md#gol-5) and [TST-11](../v1/goals.md#tst-11), fixed in `06af0f1`; and [TRM-1](../../sprint5/v2/README.md#trm-1) and [RUN-8](../../sprint5/v2/README.md#run-8) of Sprint 5 v2, fixed in `76003e0` |
| Code reviewed | `git archive` copies of `76003e0` (`HEAD`); line numbers are those |
| Test baseline | `test_java_project`, `test_hostile_java` and `test_core` on the copy, run once: **85 passed, 0 failed**, 268 s (39, 9 in three shards, 37). The rest of the suite was not run |
| Verification | Temporary probes with real keys in the sandbox (a stand-in for jdtls), 7 mutants, and two runs against earlier code |
| Open findings of this sprint | 🔴 0 · 🟠 0 · 🟡 2 · 🔵 3 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `CONFIRMED`, `unchanged Info`.

## Overall Verdict

**No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

The Medium finding and both fixes of Sprint 5 hold. Two Low points remain:

- [GOL-5](#gol-5) 🟡, partly fixed: unsaved files are named, but not in a build which is kept beside its modules, as `so-main`'s is.
- [TRM-2](#trm-2) 🟡, new: keys typed ahead after the goals prompt are now put into the Java file as text. The two commits are each right alone and clash together.

## Findings by Feature

Open findings of this sprint only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Maven and Gradle goals | 0 | 0 | 1 | 3 | [v1](../v1/goals.md), new below |
| Terminals of the editor core | 0 | 0 | 1 | 0 | new below |
| **Total** | **0** | **0** | **2** | **3** | |

**Carried, not probed:** JDT-6 🟡; Info: EDT-4, EDT-5, JDT-3, JDT-5, JDT-8, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2, RUN-6, RUN-7, RUN-9, DBG-3, DBG-4.

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Maven and Gradle goals | Terminals |
|---|---|---|
| 1 Business logic | ⚠️ | ✅ |
| 2 End-to-end flow | ✅ | ⚠️ |
| 4 Transactions and data | ⚠️ | ⚠️ |
| 5 Concurrency and idempotency | ⚠️ | ⚠️ |
| 6 Error handling and resources | ✅ | ✅ |
| 7 External integration | ✅ | ✅ |
| 11 Testing | ⚠️ | ⚠️ |

## Remediation Priorities

None is required to finish the sprint. If fixed now: [TRM-2](#trm-2), then [GOL-5](#gol-5).

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [GOL-1](../v1/goals.md#gol-1) 🟠 quotes and spaces | **fixed** | Real keys: `-Dtest="FooTest" -Dexec.args="a b" -Dx='c "d"' "dự án" ; $HOME` arrived as `-Dtest=FooTest`, `-Dexec.args=a b`, `-Dx=c "d"`, `dự án`, `;`, `$HOME`. `it's` gives `a quote ' is not closed in the goals` and runs nothing. Only quotes are syntax, as chosen |
| [GOL-2](../v1/goals.md#gol-2) 🟡 traceback without the tool | **fixed** | `pom.xml` and `build.gradle` without wrapper: one message naming `mvn` or `gradle`, no prompt, one window. The CRLF `mvnw` noted there was not probed again |
| [GOL-3](../v1/goals.md#gol-3) 🟡 a key closes the output | **fixed** | The file stays current in normal mode; after `j` the split is still there. See [TRM-2](#trm-2) |
| [GOL-4](../v1/goals.md#gol-4) 🟡 key needs jdtls | **fixed** | jdtls off the `PATH`: the key is there after a Java file and runs; so it does from an empty buffer and a terminal, in the editor's folder. A session which has only opened `pom.xml` has no key, as chosen and as the README says |
| [GOL-5](../v1/goals.md#gol-5) 🟡 unsaved changes | **partly fixed**, open | [Below](#gol-5) |
| [TST-11](../v1/goals.md#tst-11) 🟡 rules without a test | **fixed** | Mutants `cwd` removed, Gradle first, no focus back, no `normal! G` and no unsaved report each fail `test_goals_run_the_wrapper`. Missing tool and quotes are in `test_goal_runner`. Two smaller gaps: [TST-12](#tst-12) |
| [GOL-6](../v1/goals.md#gol-6) 🔵 whole reactor | unchanged Info | Left open. The README now says to add `-pl` |
| [GOL-7](../v1/goals.md#gol-7) 🔵 splits add up | unchanged Info | Left open, not probed again |
| [GOL-8](../v1/goals.md#gol-8) 🔵 `normal! G` does nothing | **fixed**, by the fix of GOL-3 | The split is no longer in insert mode, so the line is now what makes it follow: 2 lines, then 202, cursor on 202. Without the line a test fails |

## Sprint 5 v2 findings

| Finding | Result | Checked by |
|---|---|---|
| [TRM-1](../../sprint5/v2/README.md#trm-1) 🟡 typed-ahead keys miss a new terminal | **fixed**, with [TRM-2](#trm-2) as a side effect | `:terminal`, then `echo ab$((1+1))`, as one write, from a mapping and from a macro: `ab2` each time, in terminal mode. The new assertion of `test_core` fails with the previous autocommand. A terminal started through `nvim_buf_call` with nothing typed ahead leaves the file in normal mode |
| [RUN-8](../../sprint5/v2/README.md#run-8) 🟡 timer of an earlier lookup | **fixed** | `test_each_lookup_of_main_classes_has_its_own_timer` passes, and fails with the previous `JavaRunner` (3 lookups, not 2). By reading, a smaller relative remains: the answer itself clears `pending` without looking at its number ([JavaRunner.lua](../../../lua/plugins/java/JavaRunner.lua), the callback of `fetch_main_configs`), so an answer which comes after its 60 s can free a newer lookup to be started twice |

## Open findings

<a id="gol-5"></a>
### GOL-5: unsaved files of a module beside the build are not named

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 4 Transactions and data
- **Status:** CONFIRMED, narrowed to one layout
- **Location:** [GoalRunner.lua:78](../../../lua/plugins/java/GoalRunner.lua)

**Evidence.** `build/pom.xml` lists `../app`. `app/A.java` was changed and not saved; ` jg`, `test`. The goals ran in `build`, the buffer stayed modified, and nothing was said. In the usual layout the file is named: `not saved: A.java`.

**Problem.** `report_unsaved` takes the files whose path starts with the root. With the module list in a subfolder, a layout the design supports, the modules are beside the root.

**Impact.** For `so-main`, whose `soworkspacesetup/pom.xml` lists `../common` and others while the top `pom.xml` lists none, no source file lies under the root (by reading; not run there). The build succeeds with the old code, without the warning.

**Recommendation.** Name the modified files whose own `ProjectRoot:find` is this root. Not tried.

<a id="trm-2"></a>
### TRM-2: keys typed ahead are written into the file

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 4 Transactions and data, 5 Concurrency and idempotency, 11 Testing
- **Status:** NEW (`76003e0` together with `06af0f1`)
- **Location:** [autocmd.lua:94-110](../../../lua/core/autocmd.lua), [Container.lua:147-153](../../../lua/plugins/java/Container.lua)

**Evidence.** ` jg`, `test`, Enter, `oHELLO`, arriving together. `A.java` held `class A {}`.

| Source of the keys | with the autocommand of `06af0f1` | at `76003e0` |
|---|---|---|
| one write (as a paste) | `o` opens a line below, `HELLO` on it | line 1 is `oHELLOclass A {}` |
| a mapping | the same | `oHELLOclass A {}` |
| a macro replayed with `@q` | the same | `oHELLOclass A {}` |

A terminal started through `nvim_buf_call`, as nvim-dap starts a program's, does the same with keys typed ahead.

**Problem.** `startinsert` now takes effect at once, in whichever window is current when the keys are read. The goals terminal has given the focus back by then, so insert mode is on in the Java file until the scheduled `stopinsert`, and the waiting keys are read in it.

**Impact.** Commands such as `dd` or `jj` end up as text in the source, unsaved and undone with `u`. It needs keys already waiting: a macro, a mapping or a paste which goes on after the goals. Typing by hand is very unlikely to be fast enough. With nothing waiting, the file stays in normal mode. This is the kind of fault of RUN-1, far narrower.

**Recommendation.** Let the opener of a terminal which is not to take the keys say so before `jobstart`, for example with a buffer variable which the autocommand respects, and set it in the goals terminal. For the debugger's terminal, which nvim-dap opens, the same needs its buffer to be recognized; its window for typing ahead is small. Add the mapping case to `test_goals_run_the_wrapper`. Not tried.

<a id="tst-12"></a>
### TST-12: two new paths have no test

- **Severity:** 🔵 Info
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [Container.lua:142](../../../lua/plugins/java/Container.lua), [JavaKeymaps.lua:88-90](../../../lua/plugins/java/JavaKeymaps.lua)

The tests stay green when the real `has_command` always says yes, and when `jg` does nothing from a window without a file. Both work today (probed above).

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Arguments with quotes, spaces and accents; an unclosed quote | GOL-1 fixed |
| No wrapper and no tool | GOL-2 fixed |
| Mode, focus and a key after the run; output which grows later | GOL-3, GOL-8 fixed |
| Without jdtls; empty buffer, terminal, `pom.xml` only | GOL-4 fixed |
| Module beside the build, unsaved | GOL-5 |
| Keys typed ahead: after `:terminal`; after the goals and through `nvim_buf_call`, at `76003e0` and with the autocommand of `06af0f1` | TRM-1 fixed; TRM-2 |
| The lookup timer test against both versions of `JavaRunner` | RUN-8 fixed |
| 7 mutants against the two goal tests | 5 fail a test, 2 survive: TST-12 |

## Review Limitations

- As asked, narrow: only these findings and what their fixes touch. `test_java_debug`, `test_java_server` and the rest of the suite were not run, apart from the one lookup test.
- jdtls was a stand-in or absent. No real Maven or Gradle build ran; every wrapper was a shell script.
- TRM-2 was shown for the debugger's way of opening a terminal with `cat`, not with a real debug session.
- `so-main` was not built or opened; only two of its `pom.xml` files were read.
- The warning about unsaved files was found in the drawn output, but its place on screen beside the new split was not looked at.
- The plan was not changed. The line for Task 6: `**Review:** [Sprint 6 v2](../../../review-project/sprint6/v2/README.md) (0 High, 0 Medium open)`.
