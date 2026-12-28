# Review v1: Neovim config Sprint 6 (Task 6, Maven and Gradle goals)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python 3.14.4 driving a real editor inside `bwrap` |
| Scope | Task 6 of the [plan](../../../docs/superpowers/plans/2026-12-27-java-dev.md), commit `6190067`, range `ec437ce..6190067`, read as it is at `0e4e0f6` (which wraps the prompt in `pcall`) |
| Code reviewed | `git archive` copies of `0e4e0f6`; line numbers are those |
| Test baseline | The three Java files only, run once on the copy: **75 passed, 0 failed**, 631 s. `test_java_project` 39, `test_hostile_java` 9 (3 tests in each of three shards), `test_java_server` 27. The rest of the suite was not run |
| Verification | Temporary probes in the sandbox (a stand-in server, the real one for the library class), and a mutated copy for the tests |
| New findings | 🔴 0 · 🟠 1 · 🟡 5 · 🔵 3 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `unchanged Info`.

## Overall Verdict

**One Medium finding is open, so the rule of "Finishing a Task" is not met.**

The feature is small and does its main job: the key finds the reactor's root, uses the project's wrapper (also one without its executable bit, also in a folder with spaces and accents), leaves the environment alone, and passes the goals without a shell. Cancelling the prompt is clean. `GoalRunner` takes its collaborators through `new` and follows the design rules.

- [GOL-1](goals.md#gol-1) 🟠: `-Dexec.args="a b"` reaches the tool as `-Dexec.args="a` and `b"`; no argument can hold a space, and quotes are kept.
- The Low ones concern what happens around a run: a [missing tool](goals.md#gol-2) is a traceback, [one key](goals.md#gol-3) after the build removes its output, the key [needs jdtls](goals.md#gol-4), [unsaved code](goals.md#gol-5) is skipped silently.
- [TST-11](goals.md#tst-11): the tests stay green without `cwd` and with Gradle before Maven.

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | File |
|---|---|---|---|---|---|
| Maven and Gradle goals | 0 | 1 | 5 | 3 | [goals.md](goals.md) |
| **Total new** | **0** | **1** | **5** | **3** | |

**Carried, not probed:** JDT-6 🟡; Info: EDT-4, EDT-5, JDT-3, JDT-5, JDT-8, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2 (for `petclinic` Maven now runs, as the user decided), RUN-6, RUN-7, DBG-3. The other findings of [Sprint 5 v1](../../sprint5/v1/README.md) were addressed in `0e4e0f6` and await their own re-verification.

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Maven and Gradle goals |
|---|---|
| 1 Business logic | ⚠️ |
| 2 End-to-end flow | ⚠️ |
| 3 Security | ✅ |
| 4 Transactions and data | ⚠️ |
| 5 Concurrency and idempotency | ⚠️ |
| 6 Error handling and resources | ⚠️ |
| 7 External integration | ⚠️ |
| 8 Performance | ✅ |
| 9 Design | ✅ |
| 10 Language idioms | ⚠️ |
| 11 Testing | ⚠️ |
| 12 Operations and build | ✅ |

## Remediation Priorities

1. [GOL-1](goals.md#gol-1) 🟠, with its test.
2. [GOL-2](goals.md#gol-2) and [GOL-4](goals.md#gol-4): both are the design's "missing part" rule.
3. [GOL-3](goals.md#gol-3), [GOL-5](goals.md#gol-5).
4. [TST-11](goals.md#tst-11); [GOL-8](goals.md#gol-8) is a line to remove or make true.

## Comparison with Sprint 5 v1

| Finding | Result |
|---|---|
| GOL-1 to GOL-8, TST-11 | new |
| Carried findings above | unchanged, not probed |

Nothing was upgraded or refuted.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| A fake wrapper printing each argument: quotes, spaces, `;`, `touch`, `$HOME`, `\|` | GOL-1; nothing ran |
| `pom.xml` and `build.gradle` without wrapper, no tool on `PATH`; a `mvnw` with CRLF | GOL-2 |
| Mode after ` jg`; one key after the job ended | GOL-3 |
| Esc, `<C-c>`, empty line at the prompt | nothing runs, no message |
| Long and short output, with and without `normal! G` | GOL-8 |
| A second run while one runs; a split closed while running | GOL-7 |
| Unsaved line, then ` jg` | GOL-5 |
| `gradlew` 0644 in `dự án có dấu`; a module's file with the editor elsewhere | both run in the right folder; GOL-6 |
| The mapping without jdtls, in `pom.xml`, in the terminal, in a library class (real server) | GOL-4; none in a library class, as intended |
| Three mutations of `Container.lua` against `test_java_project` and `test_hostile_java` | TST-11 |

## Review Limitations

- No real Maven or Gradle build ran: the sandbox has no network and mounts neither tool. Every wrapper was a shell script. How Maven, Surefire or Gradle answer the arguments of GOL-1 is not shown, and the `JAVA_HOME` expectation of the design (Java 21 and 25 projects fail) was not tried.
- A project of the size of `so-main` was not built or opened. The design's check by hand on real projects (Task 8) remains.
- The split was not looked at on screen; its state was queried from the editor. `:qa` with a running build, and `<leader>jg` from a floating or very small window, were not probed.
- The machine was loaded (load 24 to 29, the user working in the same tree).
- No recommendation was tried.
- The plan was not changed, as asked. The line for Task 6: `**Review:** [Sprint 6 v1](../../../review-project/sprint6/v1/README.md)`.
