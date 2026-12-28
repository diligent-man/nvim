# Review v1: Neovim config Sprint 5 (Task 5, run, test and debug)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (`6e9d953f`), nvim-dap (`844fb68f`), nvim-dap-view (`9006e21a`); jdtls 1.64.0, java-debug-adapter 0.59.0, java-test 0.47.0; tests in Python 3.14.4 driving a real editor inside `bwrap` |
| Scope | Task 5 of the [plan](../../../docs/superpowers/plans/2026-12-27-java-dev.md), commit `ec437ce`, range `2977992..ec437ce`; and the fixes of EDT-6 and EDT-7 |
| Code reviewed | `git archive` copies of `ec437ce`. The working tree moved on during the review (Tasks 6 and 7); line numbers are those of `ec437ce` |
| Test baseline | Full suite on the copy, run once: **494 passed, 2 failed**, 691 s. `test_java_debug`: 6 passed, 1 failed ([TST-10](tests-and-design-rules.md#tst-10); run again alone: 7 passed); `test_java_server`: 27; `test_java_project`: 37; `test_hostile_java`: passed in all three shards. The other failure is the known `test_telescope::test_searches_without_ripgrep_say_so` |
| Verification | Temporary probes in the sandbox with the real jdtls, one change of the config in a copy to prove a cause |
| New findings | 🔴 1 · 🟠 2 · 🟡 8 · 🔵 3 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `CONFIRMED`, `unchanged Info`.

## Overall Verdict

**One High and two Medium findings are open, so the rule of "Finishing a Task" is not met.**

The plumbing works: the debugger and the tests start with the real server, breakpoints stop and step, the program dies with the editor, and the two new classes follow the design rules. What the user meets first does not:

- [RUN-1](run-and-test.md#run-1) 🔴: after `jr`, `jt`, `jd` or `dc` the editor is in insert mode in the Java file. ` dn` at a breakpoint types `dn` into the source instead of stepping.
- [RUN-2](run-and-test.md#run-2) 🟠: `jr` shows no output and no message.
- [RUN-3](run-and-test.md#run-3) 🟠: unsaved changes are not run; a test reports success and the debugger marks the wrong line.

The tests do not see the first two ([TST-8](tests-and-design-rules.md#tst-8)).

[EDT-6 and EDT-7](addons-and-editor-fixes.md) of Sprint 4 v2 are **both fixed**, checked with the real server.

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | File |
|---|---|---|---|---|---|
| Running and testing | 1 | 2 | 2 | 2 | [run-and-test.md](run-and-test.md) |
| Debug session | 0 | 0 | 2 | 1 | [debug-session.md](debug-session.md) |
| Add-ons and editor fixes | 0 | 0 | 0 | 0 | [addons-and-editor-fixes.md](addons-and-editor-fixes.md) |
| Tests and design rules | 0 | 0 | 4 | 0 | [tests-and-design-rules.md](tests-and-design-rules.md) |
| Carried, not probed again | 0 | 0 | 1 | 16 | [Sprint 4 v2](../../sprint4/v2/README.md) |
| **Total open** | **1** | **2** | **9** | **19** | |

**Carried, not in scope:** JDT-6 🟡 (left open on purpose); Info: EDT-4, EDT-5, JDT-3, JDT-5, JDT-8, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2.

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Running and testing | Debug session | Add-ons and editor | Tests and rules |
|---|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | ✅ | n/a |
| 2 End-to-end flow | ❌ | ⚠️ | ✅ | n/a |
| 3 Security | ✅ | ✅ | ✅ | n/a |
| 4 Transactions and data | ❌ | ✅ | ✅ | n/a |
| 5 Concurrency and idempotency | ⚠️ | ✅ | ✅ | n/a |
| 6 Error handling and resources | ⚠️ | ⚠️ | ✅ | n/a |
| 7 External integration | ❌ | ⚠️ | ✅ | n/a |
| 8 Performance | ⚠️ | ✅ | ✅ | n/a |
| 9 Design | ✅ | ✅ | ✅ | ⚠️ |
| 10 Language idioms | ✅ | ✅ | ✅ | ✅ |
| 11 Testing | ❌ | ⚠️ | ✅ | ⚠️ |
| 12 Operations and build | n/a | n/a | ✅ | ✅ |

## Remediation Priorities

1. [RUN-1](run-and-test.md#run-1) 🔴, with its test ([TST-8](tests-and-design-rules.md#tst-8)).
2. [RUN-2](run-and-test.md#run-2) 🟠.
3. [RUN-3](run-and-test.md#run-3) 🟠.
4. Small ones: [RUN-4](run-and-test.md#run-4) (sort the list), [TST-10](tests-and-design-rules.md#tst-10), [DBG-2](debug-session.md#dbg-2), [DBG-1](debug-session.md#dbg-1) with [DES-2](tests-and-design-rules.md#des-2).
5. [RUN-5](run-and-test.md#run-5), [TST-9](tests-and-design-rules.md#tst-9).

## Comparison with Sprint 4 v2

| Finding | Result |
|---|---|
| [EDT-6](../../sprint4/v2/README.md#edt-6) 🟡 | **fixed**, real server |
| [EDT-7](../../sprint4/v2/README.md#edt-7) 🟡 | **fixed**, real server |
| JDT-6 🟡 and the 16 Info findings above | unchanged, not probed |
| RUN-1 to RUN-7, DBG-1 to DBG-3, TST-8 to TST-10, DES-2 | new |

Nothing was upgraded or refuted.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Real keys without leaving insert mode; the same with the `startinsert` of `TermOpen` removed | RUN-1 |
| Windows, buffers and session events after `jr` and `dc` | RUN-2 |
| Unsaved changes before `jr`, `jt`, `dc`; `:w` and `jr` at once | RUN-3 |
| Three main classes: cancel, choose, 10 lists, double press, timing | RUN-4, RUN-5 |
| Compile errors; a run and a test while a session is active | RUN-6, RUN-7 |
| Keys without a session and from other windows; `da` cases; `dB` cancelled; steps into own and JDK code; maps before and after | DBG-1 to DBG-3 |
| `:qa` while stopped, running and attached; a plain `:qa` | programs end or live on as they should. jdtls itself took up to 38 s to exit on the loaded machine, also with no debugging |
| `gbf` on the cases of EDT-6 and EDT-7 | fixed |
| Command ids against the jars | same |

## Review Limitations

- Unmanaged folders only. No Maven, Gradle or Spring Boot project and no large one: the sandbox has no network. The design's check by hand on real projects (Task 8) remains.
- The machine was loaded (load 11 to 42, the user working in the same tree), so the times compare cases and promise nothing.
- The list of main classes was driven through Neovim's own `vim.ui.select`. The panel and the which-key icon were not looked at on screen.
- The answer without the add-ons' commands, which `announce_commands` works around, was not reproduced.
- Hot code replace, exception breakpoints, TestNG, and `jT` or `jD` on a file with several classes were not probed.
- None of the recommendations was tried, except that removing the `startinsert` cures RUN-1, which is not the proposed fix.
- The plan was not changed, as asked. The line for Task 5: `**Review:** [Sprint 5 v1](../../../review-project/sprint5/v1/README.md)`.
