# Sprint 6 review v1: Maven and Gradle goals

[Back to the README](README.md)

## Overview

**Scope.** `lua/plugins/java/GoalRunner.lua`, its wiring in `Container.lua`, `<leader>jg` in `JavaKeymaps.lua`, and the tests, as they are at `0e4e0f6`. The callees `BuildTool`, `ProjectRoot`, `MavenModules` and the `TermOpen` autocommands were read for their contract.

**Flow.** `<leader>jg` in a Java buffer → `ProjectRoot:find` → `GoalRunner:run` → the first `BuildTool` which matches the root (Maven, then Gradle) → prompt `Goals: ` → split on whitespace → `botright new` and `jobstart(argv, {term = true, cwd = root})`.

**Assumptions.** "Runs Maven or Gradle goals the way a terminal would" (`GoalRunner.lua`, module comment) and the design's "A missing part ... gives one notification naming it and the fix. The other features keep working" are the rules measured against. Maven before Gradle, and the shell's `JAVA_HOME` and settings, are decisions of the user.

**Holds up.** No shell reads the arguments or the folder: `;`, `$HOME`, `|` and `touch` reached the fake wrapper as literal words and ran nothing. The wrapper is used; `gradlew` with mode 0644 in the folder `dự án có dấu` ran through `sh`, in that folder. A file in a module, with the editor started elsewhere, ran at the reactor's root. Esc, `<C-c>` and an empty line at the prompt ran nothing and said nothing. Long output is followed. A library class buffer has no `<leader>jg`.

## Findings Summary

| ID | Severity | Finding |
|---|---|---|
| [GOL-1](#gol-1) | 🟠 Medium | Quotes reach Maven and Gradle as part of the argument, and an argument with a space is cut in two |
| [GOL-2](#gol-2) | 🟡 Low | No `mvn` / `gradle` on `PATH`: a traceback and an empty split instead of one message |
| [GOL-3](#gol-3) | 🟡 Low | After the build, the next key closes the split and the output is gone |
| [GOL-4](#gol-4) | 🟡 Low | No `<leader>jg` when jdtls cannot start, though the goals do not need it |
| [GOL-5](#gol-5) | 🟡 Low | Unsaved changes are not built, and nothing says so |
| [TST-11](#tst-11) | 🟡 Low | The project's folder, the Maven-first order and a missing tool have no test which can fail |
| [GOL-6](#gol-6) | 🔵 Info | In a multi-module build the goals run on the whole reactor, never on the file's module |
| [GOL-7](#gol-7) | 🔵 Info | Each run is a new split and a second build may run beside the first; a closed split keeps its build running unseen |
| [GOL-8](#gol-8) | 🔵 Info | `normal! G` has no effect; output which was short when terminal mode was left is not followed |

<a id="gol-1"></a>
## GOL-1: quoted arguments are passed with their quotes and cut at spaces

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 7 External integration
- **Status:** NEW
- **Location:** [GoalRunner.lua:37-40](../../../lua/plugins/java/GoalRunner.lua)

**Evidence.** A fake `mvnw` printed each argument. Typed at the prompt: `test -Dtest="FooTest" -Dexec.args="a b" ; touch pwned $HOME x|y`. Received:

```
[test] [-Dtest="FooTest"] [-Dexec.args="a] [b"] [;] [touch] [pwned] [$HOME] [x|y]
```

**Problem.** `split` breaks on every run of whitespace and keeps the quote characters. A shell, which the module comment names as the model, would give `-Dtest=FooTest` and one argument `-Dexec.args=a b`. There is no way to type an argument which holds a space. The plan asks for a whitespace split, so the code does what the plan says; the plan does not give what the design asks.

**Impact.** Commands as documentation writes them fail: `-Dexec.args="a b"`, `-Dspring-boot.run.arguments="--a --b"`, Gradle's `--args="a b"` and `--tests "com.x.FooTest"`. The tool gets literal quotes and a stray word, and its error does not point at the editor. What Maven or Gradle then print was not run here. The workaround is a terminal.

**Recommendation.** Split as a shell quotes, without its expansions: whitespace separates, `'...'` and `"..."` group and are removed, everything else stays literal. The argument list still goes to `jobstart`, so no shell is involved. An unclosed quote is one message. Add the line above as a test.

<a id="gol-2"></a>
## GOL-2: a tool which is not installed ends in a traceback

- **Severity:** 🟡 Low
- **Categories:** 6 Error handling and resources, 7 External integration
- **Status:** NEW
- **Location:** [Container.lua:142-146](../../../lua/plugins/java/Container.lua), [BuildTool.lua](../../../lua/plugins/java/BuildTool.lua) `command`

**Evidence.** A project with `pom.xml` and no `mvnw`, and one with `build.gradle` and no `gradlew`, with neither tool on `PATH`. After ` jg`, `test`, Enter:

```
E5108: Lua: Vim:E475: Invalid value for argument cmd: 'mvn' is not executable
stack traceback: [C]: in function 'jobstart' ... Container.lua:144 ... GoalRunner.lua:60 ... JavaKeymaps.lua:68
```

The screen waits at `Press ENTER`, and afterwards there are two windows: the file and an empty new buffer. Gradle gives the same with `'gradle'`.

**Problem.** `BuildTool:command` returns the bare executable without asking whether it exists, and the terminal function splits before `jobstart` can fail.

**Impact.** A traceback and a window to close. The text does name the tool, and nothing is lost. On this machine `mvn` is on the user's `PATH` and `gradle` is not; the one Gradle project has a `gradlew`, so today it needs a new project or an editor started without the shell's `PATH`.

**Recommendation.** In `GoalRunner:run`, before the prompt, check `vim.fn.executable(command[1])` through an injected function and notify "`gradle` is not on PATH, and the project has no `gradlew`". Related: a `mvnw` with CRLF line endings gave an empty terminal and no message.

<a id="gol-3"></a>
## GOL-3: one key after the build closes its output

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow
- **Status:** NEW
- **Location:** [Container.lua:142-146](../../../lua/plugins/java/Container.lua), [autocmd.lua:94-106](../../../lua/core/autocmd.lua)

**Evidence.** A wrapper printed `BUILD SUCCESS` and ended. The mode was `t` (terminal mode). After the single key `j`: one window, no terminal buffer left.

**Problem.** The `TermOpen` autocommand starts insert mode in the goals terminal. Neovim closes a terminal whose job has ended on the next key typed in that mode.

**Impact.** The output is what the goals were run for. Reaching for `k` to read further up, or typing on while the build ends, removes it; the build has to be run again. `<Esc>` first keeps it.

**Recommendation.** Leave the goals split in normal mode with the cursor on the last line, as Sprint 5's fix does for launches; or keep insert mode for tools which read input and say so in the README of Task 8.

<a id="gol-4"></a>
## GOL-4: the key depends on jdtls

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow
- **Status:** NEW
- **Location:** [JavaKeymaps.lua:67-69](../../../lua/plugins/java/JavaKeymaps.lua), set in `attach`; [JdtServer.lua:61](../../../lua/plugins/java/JdtServer.lua)

**Evidence.** With `jdtls` off the `PATH`, a Java file of a Maven project had no `<leader>jg` mapping. With a stand-in server it had one. It is also absent in `pom.xml` and in the terminal split.

**Problem.** The key is set in the LSP attach callback. A missing jdtls or JDK, or a file not yet saved, means no attach, although `GoalRunner` needs neither.

**Impact.** Against the design's "the other features keep working", `install` cannot be run from the editor exactly when the Java setup is broken. From `pom.xml`, the usual place after a dependency change, one has to go back to a Java file.

**Recommendation.** Map `<leader>jg` from a `FileType` autocommand for Java (and, if wanted, `pom.xml` and Gradle files), independent of the server.

<a id="gol-5"></a>
## GOL-5: unsaved changes are not built

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 4 Transactions and data
- **Status:** NEW
- **Location:** [GoalRunner.lua:45-62](../../../lua/plugins/java/GoalRunner.lua)

**Evidence.** A line was added to `A.java` and not saved; ` jg`, `test`. The wrapper read the old `class A {}`; the buffer was still modified; no message.

**Problem.** Since `0e4e0f6`, `jr`, `jt` and `jd` refuse with `not saved: ... Save first`. `jg` does not look.

**Impact.** `BUILD SUCCESS` for code which was never built. A terminal behaves the same, which is why this is Low and RUN-3 was not.

**Recommendation.** Give `GoalRunner` the same check as an injected collaborator, or warn and run.

<a id="tst-11"></a>
## TST-11: three rules of the feature can be broken with every test green

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_project.py:334](../../../tests/test_java_project.py) `test_goals_run_the_wrapper`, [test_hostile_java.py:57](../../../tests/test_hostile_java.py) `test_goals_in_hostile_folder`

**Evidence.** In a copy, three changes at once to `Container.lua`: `cwd = cwd` removed, the tools given to `GoalRunner` as Gradle then Maven, `normal! G` removed. `test_java_project` (39) and `test_hostile_java` (all three shards) passed.

**Problem.** Both real-key tests start the editor in the project's folder, so the `$PWD` which one of them asserts is right with or without `cwd`. No test builds a project with both kinds of file through the wiring. No test covers a missing tool, a quoted argument, or `<leader>jg` in a library class (`KEYS` in `test_java_server.py` does not list it).

**Impact.** Goals could run in the wrong folder, or Gradle could win, without a failing test.

**Recommendation.** Start one test from a module's file with the editor elsewhere and assert `$PWD` is the reactor; give that project a `build.gradle` and a `gradlew` too; add tests with the fixes of GOL-1 and GOL-2.

<a id="gol-6"></a>
## GOL-6: always the whole reactor

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic
- **Status:** NEW

A file in `app/src` ran the goals in the reactor's folder. This follows the plan (`project_root`). Goals meant for one module (`spring-boot:run`, `exec:java`) need `-pl app` typed, and in a build as large as `so-main` a plain `test` runs all of it.

<a id="gol-7"></a>
## GOL-7: splits and builds add up

- **Severity:** 🔵 Info
- **Categories:** 5 Concurrency and idempotency
- **Status:** NEW

A second ` jg` from the file while the first build ran opened a second split; two jobs ran in the same folder, without a word. Two terminals would do the same; two builds writing one `target/` can break each other. Closing a split with `:q` left its build running in a hidden buffer.

<a id="gol-8"></a>
## GOL-8: `normal! G` does nothing

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow, 10 Language idioms
- **Status:** NEW
- **Location:** [Container.lua:145](../../../lua/plugins/java/Container.lua)

Without the line, 100 lines of output were still followed (cursor on line 102 of 102): insert mode, which starts afterwards, does that. With the line, leaving terminal mode while the output was 2 lines long left the cursor on line 2, and after 200 more lines the window still showed lines 1 to 20. The comment promises more than the line does. Removing it, or moving the cursor to the end when terminal mode is left, settles it.
