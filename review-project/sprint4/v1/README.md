# Review v1: Neovim config Sprint 4 (Task 4, editing keys)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (pin `6e9d953f`) on jdtls 1.64.0; tests in Python 3.14 driving a real editor inside `bwrap` |
| Scope | Task 4 of the [plan](../../../docs/superpowers/plans/2026-12-27-java-dev.md), commit range `7502a4c..dd9d81a`: `Editor.lua`, `JavaKeymaps.lua`, `Container.lua`, `LibraryClass.lua` (JDT-6), `which_key.lua`, `PluginManager.lua`, `test_java_server.py` |
| Code reviewed | A `git archive` of `dd9d81a`. The working tree was already changing for Task 5; line numbers are those of `dd9d81a` |
| Test baseline | Full suite on that copy, run once: **484 passed, 2 failed**, 591 s. `test_java_server`: 23 passed, 1 failed; `test_java_project`: 37 passed; `test_hostile_java`: passed in all three shards |
| Verification | Temporary tests in the sandbox (real jdtls, stand-ins), timings and two mutants, all in temporary copies |
| Open findings | 🔴 0 · 🟠 1 · 🟡 5 · 🔵 16 (13 of them carried from earlier sprints) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `CONFIRMED`.

**The two failing tests:**

- `test_java_server::test_format_only_on_request`, a test of this sprint: the format passed its 10 s limit ([EDT-1](editing-keys.md#edt-1)). Alone it passes.
- `test_telescope::test_searches_without_ripgrep_say_so`, as before: this machine has `/usr/bin/rg`.

## Overall Verdict

**One Medium finding is open, so the rule of "Finishing a Task" is not met yet.**

The keys do what the table of the plan says, in the cases of [the probe list](editing-keys.md#overview), and clash with no other key. The two new classes follow the design rules.

- [EDT-1](editing-keys.md#edt-1) 🟠: the first `gbf` of a server takes 7 to 10 s and on a busy machine times out. The sprint's own test failed this way.
- [EDT-2](editing-keys.md#edt-2) 🟡: `gbf` on a blockwise selection formats the whole file.
- [JDT-6](library-classes.md#jdt-6) 🟡 is **fixed only in part**: a late class now arrives and the message is right, but a jump into it still raises `Invalid cursor line`.

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | File |
|---|---|---|---|---|---|
| Editing keys | 0 | 1 | 2 | 2 | [editing-keys.md](editing-keys.md) |
| Library classes (fix of JDT-6) | 0 | 0 | 2 | 1 | [library-classes.md](library-classes.md) |
| Tests and design rules | 0 | 0 | 1 | 0 | [tests-and-design-rules.md](tests-and-design-rules.md) |
| Carried, not probed again | 0 | 0 | 0 | 13 | [Sprint 3 v3](../../sprint3/v3/README.md) |
| **Total** | **0** | **1** | **5** | **16** | |

**Carried Info, unchanged, not in scope:** JDT-3, JDT-5, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2 (links in [Sprint 3 v3](../../sprint3/v3/README.md#findings-by-feature)).

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Editing keys | Library classes | Tests and rules |
|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | n/a |
| 2 End-to-end flow | ⚠️ | ⚠️ | n/a |
| 3 Security | ✅ | ✅ | n/a |
| 4 Transactions and data | ⚠️ | ✅ | n/a |
| 5 Concurrency and idempotency | ⚠️ | ⚠️ | n/a |
| 6 Error handling and resources | ⚠️ | ⚠️ | n/a |
| 7 External integration | ⚠️ | ⚠️ | n/a |
| 8 Performance | ⚠️ | ✅ | n/a |
| 9 Design | ✅ | ✅ | ✅ |
| 10 Language idioms | ✅ | ✅ | ✅ |
| 11 Testing | ⚠️ | ✅ | ⚠️ |
| 12 Operations and build | ✅ | n/a | ✅ |

## Remediation Priorities

1. [EDT-1](editing-keys.md#edt-1) 🟠, needed to finish the sprint.
2. [EDT-2](editing-keys.md#edt-2) and [JDT-7](library-classes.md#jdt-7) 🟡: a line or two each.
3. [EDT-3](editing-keys.md#edt-3), [TST-7](tests-and-design-rules.md#tst-7), [JDT-6](library-classes.md#jdt-6) 🟡.

## Comparison with Sprint 3 v3

| Finding | Result |
|---|---|
| [JDT-6](../../sprint3/v3/README.md#jdt-6) 🟡 | partly fixed, stays open for the jump |
| EDT-1 to EDT-5, JDT-7, JDT-8, TST-7 | new |
| The 13 Info findings above | unchanged, not probed |

Nothing was upgraded or refuted.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Each key with the real server: selection kinds, direction, at the cursor, unsaved, importing, read-only, second buffer, stopped server, maps | EDT-2, EDT-5 |
| Time of the first and the next format: 32 CPUs, 4 CPUs, 30 s after ready | EDT-1 |
| Ambiguous imports, by keyboard and with a stubbed list; the same with `filteredTypes` | EDT-3 |
| Typing while an extraction is on its way | EDT-4 |
| A class answer after 7 to 60 s: jump, `:bdelete`, `:bwipeout`, stopped server | JDT-6, JDT-7, JDT-8 |
| Two mutants against the editing-key tests | TST-7 |

## Review Limitations

- The timings are from one machine which was also running the user's virtual machines. They compare cases; they are no promise for another machine. No Maven or Gradle project and no large one was used: the sandbox has no network.
- Reload was checked up to the notification which reaches the server, not with a changed build file. Projects with several modules were not tried.
- The which-key icon was not looked at on screen. The group name is checked by a test.
- JDT-6, JDT-7 and JDT-8 were produced with a stand-in server only.
- The Mason packages `java-debug-adapter` and `java-test` are not installed, so the real server ran with no bundles.
- The plan was not changed, as asked. The line for Task 4: `**Review:** [Sprint 4 v1](../../../review-project/sprint4/v1/README.md)`.
