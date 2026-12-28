# Review v3: re-verification of v2

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (pin `6e9d953f`) on jdtls 1.64.0; tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | [JDT-4](../v2/README.md#jdt-4), [SRV-4](../v2/README.md#srv-4), [PRE-1](../v2/README.md#pre-1), [TST-6](../v2/README.md#tst-6), [TST-5](../v2/README.md#tst-5) and the fix diff `4bdab45..396105d`: `LibraryClass.lua`, `WorkspaceLock.lua`, `Workspace.lua`, `Container.lua`, `Preflight.lua`, `drive.py`, two test files, README, plan |
| Code reviewed | A `git archive` of `396105d`. The working tree was already changing for Task 4; code links and line numbers are those of `396105d` |
| Test baseline | Full suite on that copy, run once: **480 passed, 1 failed**, 537 s. `test_java_server`: 19 passed; `test_java_project`: 37; `test_hostile_java`: passed in all three shards; `test_lsp`: 15; `test_completion`: 14 |
| Verification | Temporary tests in the sandbox (real jdtls, stand-ins) and mutation runs, all in temporary copies |
| Open findings | 🔴 0 · 🟠 0 · 🟡 1 · 🔵 13 (8 of them carried from Sprints 1 and 2) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `unchanged Info`.

**The one failing test** is `test_telescope::test_searches_without_ripgrep_say_so`, as before: this machine has `/usr/bin/rg`.

## Overall Verdict

**No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

All five findings in scope are fixed. One new Low finding comes with the fix:

- [JDT-6](#jdt-6) 🟡: nvim-jdtls' second loader had also been catching class answers slower than 5 s. Without it such an answer is lost, a jump into the class raises `Invalid cursor line`, and the message says that no server has the class.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Library classes (`LibraryClass`) | 0 | 0 | 1 | 2 | [JDT-3](../v2/README.md#jdt-3), [JDT-5](../v2/README.md#jdt-5), new below |
| Workspace and life cycle | 0 | 0 | 0 | 3 | [SRV-2](../v1/server-config.md#srv-2), [SRV-3](../v1/server-config.md#srv-3), [SRV-5](../v2/README.md#srv-5) |
| Missing-part reports | 0 | 0 | 0 | 0 | [v2](../v2/README.md#pre-1) |
| Tests and design rules | 0 | 0 | 0 | 0 | [v2](../v2/README.md#tst-6) |
| Carried: Lombok, JDK catalog | 0 | 0 | 0 | 3 | [LOM-3](../../sprint2/v1/lombok.md#lom-3), [LOM-4](../../sprint2/v1/lombok.md#lom-4), [JDK-1](../../sprint2/v1/jdk-catalog.md#jdk-1) |
| Carried: project location | 0 | 0 | 0 | 3 | [ROOT-4](../../sprint1/v1/project-location.md#root-4), [ROOT-9](../../sprint1/v2/README.md#root-9), [ROOT-10](../../sprint1/v2/README.md#root-10) |
| Carried: build tools | 0 | 0 | 0 | 2 | [BLD-1](../../sprint1/v1/build-tool.md#bld-1), [BLD-2](../../sprint1/v1/build-tool.md#bld-2) |
| **Total** | **0** | **0** | **1** | **13** | |

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Library classes | Workspace and life cycle | Missing parts | Tests and rules |
|---|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | ✅ | n/a |
| 2 End-to-end flow | ⚠️ | ⚠️ | ✅ | n/a |
| 5 Concurrency and idempotency | ✅ | ⚠️ | ✅ | n/a |
| 6 Error handling and resources | ⚠️ | ✅ | ✅ | n/a |
| 7 External integration | ⚠️ | ⚠️ | ✅ | n/a |
| 8 Performance | ✅ | ⚠️ | ✅ | n/a |
| 9 Design | ✅ | ✅ | ✅ | ✅ |
| 11 Testing | ⚠️ | ✅ | ✅ | ✅ |

## Remediation Priorities

None is required to finish the sprint. If fixed now: [JDT-6](#jdt-6).

## Comparison with v2

| Finding | Result | Checked by |
|---|---|---|
| [JDT-4](../v2/README.md#jdt-4) 🟠 two loaders for a library class | **fixed** | Real server, two projects: nvim-jdtls' loader is not called for a `jdt://` name; one client, the second project's, also after `:edit`, `:bwipeout` and a new jump. Restored session, class selected while the server starts: no freeze, no prompt, no traceback, only the warning; `:edit` later gives the 31 lines. A `.class` file on disk is still handed to nvim-jdtls and decompiled. Mutants: the old clearing, no `jdt://` check and no class handler each fail a test |
| [SRV-4](../v2/README.md#srv-4) 🟡 two editors take one workspace | **fixed** | `Workspace:dir` with the wiring of `Container`: no shared folder with 2 editors 0, 5 and 15 ms apart (110 rounds), 2 editors over lock files left behind (50), 8 editors at once (20). 22 at once end on 20 folders, as `MAX_NUMBER` says. The next editor gets the same folder after quit, `SIGTERM`, `SIGHUP` and `SIGKILL`. Only the editor holds the lock file open, not the server's stand-in. Mutants: a lock which always says yes, and a shared lock, fail tests |
| [PRE-1](../v2/README.md#pre-1) 🟡 prompt in narrow terminals | **fixed** for 79 columns and more | No prompt at 79, 80 and 90 columns; one at 78. The library warning no longer wraps at 80. The mutant with ` and restart` fails two tests. The line no longer says that a restart is needed; a server which is already running does not get newly installed add-ons |
| [TST-6](../v2/README.md#tst-6) 🟡 tests passed over two defects | **fixed** | The class test uses a `.class` name and checks the clients of the buffer; the first-file test runs at 80 columns; the limit is 68; the lock test holds a second lock and one of another program. See the mutants above |
| [TST-5](../v2/README.md#tst-5) 🔵 the guard had no test | **fixed** | Without the `buftype` guard, or without both guards, the test fails. Without the URI guard alone it passes: a `jdt://` name is not on disk, so the next check returns anyway |
| JDT-3, JDT-5, SRV-2, SRV-3, SRV-5 🔵 | unchanged Info | Not probed again; the fix does not change what they describe |
| LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2 🔵 | unchanged Info | Their files are not in the diff. Not in scope |

## New findings

<a id="jdt-6"></a>
### JDT-6: a class answer after 5 s is lost

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 2 End-to-end flow, 6 Error handling and resources, 7 External integration, 11 Testing
- **Status:** NEW
- **Location:** [LibraryClass.lua:11](../../../lua/plugins/java/LibraryClass.lua), [LibraryClass.lua:28](../../../lua/plugins/java/LibraryClass.lua), [LibraryClass.lua:44](../../../lua/plugins/java/LibraryClass.lua)

**Evidence.** Temporary test with a server inside the editor, named `jdtls`, which answers `java/classFileContents` after 7 s; the same test on both commits:

| | `4bdab45` | `396105d` |
|---|---|---|
| `:edit` of the class | the source arrives (asked twice), with a warning | **1 empty line**, warning |
| A jump to line 3 of it (`vim.lsp.util.show_document`) | works, with a warning | **`Invalid cursor line: out of range`**, 1 empty line, warning |

**Problem.** `request_sync` gives up after `TIMEOUT_MS` and drops the answer. Before, nvim-jdtls' loader ran first with an asynchronous request, whose late answer still filled the buffer. A timeout and "no server has this class" are reported alike.

**Impact.** A busy server or a slow decompile gives an empty class and an error, with a message which points the wrong way. `:edit` tries again. How often jdtls takes more than 5 s here is not known; with the real server every class of this review came in time.

**Recommendation.** Wait longer (the request can be interrupted), and word a timeout as such, `request_sync` returns it as its second value. Not tried.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Library classes with the real server: two projects, restored session, a `.class` file on disk | JDT-4 fixed |
| A class answer after 7 s, on `4bdab45` and `396105d` | JDT-6 |
| Concurrent and successive claims of real `nvim` processes; open files of the server's stand-in; wiped data with a second editor | SRV-4 fixed |
| First file at 78, 79, 80 and 90 columns; the library warning at 80 | PRE-1 fixed |
| 9 mutants | 8 caught; without a failure: the URI guard alone, which has no effect |

## Review Limitations

- As asked, only the findings in scope and the fix were probed.
- The Mason packages `java-debug-adapter` and `java-test` are not installed, so the real server ran with no bundles. Unmanaged folders only.
- The lock was tried on the local Linux file system of the sandbox. Not on macOS or Windows (Windows has no lock, as [README.md](../../../README.md) says), and not on a network file system. By reading: where `flock` fails for another reason than a holder, every editor goes on to the folder `-20` and shares it.
- A slow class answer was produced with a stand-in only.
- The plan still links to v1 and was not changed. The line for Task 3: `**Review:** [Sprint 3 v3](../../../review-project/sprint3/v3/README.md) (0 High, 0 Medium open)`.
