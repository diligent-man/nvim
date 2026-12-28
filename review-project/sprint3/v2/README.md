# Review v2: re-verification of v1

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (pin `6e9d953f`) on jdtls 1.64.0; tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | The findings of [Sprint 3 v1](../v1/README.md) and the fix diff `200d79e..1ad708a` (`70832ba`, `1ad708a`): new `LibraryClass.lua`, `WorkspaceLock.lua`, `ServerMessages.lua`; changed `JdtServer.lua`, `Workspace.lua`, `Preflight.lua`, `ServerConfig.lua`, `Container.lua`, `init.lua`; tests, design and plan |
| Test baseline | Full suite, run once: **478 passed, 1 failed**, 501 s. `test_java_server`: 18 passed; `test_java_project`: 36; `test_hostile_java`: passed in all three shards; `test_lsp`: 15; `test_completion`: 14 |
| Verification | Temporary tests in the sandbox with the real jdtls and with a stand-in, and mutation runs, all in copies of the repository |
| Open findings | 🔴 0 · 🟠 1 · 🟡 3 · 🔵 14 (8 of them carried from Sprints 1 and 2) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `CONFIRMED` (still open), `DOWNGRADED`, `fixed`, `unchanged Info`.

**The one failing test** is `test_telescope::test_searches_without_ripgrep_say_so`, as before: this machine has `/usr/bin/rg`. `test_completion::test_cr_accepts_the_selected_item`, which failed once during v1, passed in this run.

## Overall Verdict

**Not ready to finish: 1 Medium finding is open, and it is new.**

The High finding and two of the three Mediums of v1 are fixed, and each was seen working with the real server: `:LspRestart`, `:LspStart` and `:lsp restart` bring up our server; a new file is written only when the user saves it; a second editor gets its own workspace. The third Medium, the empty library class, is fixed for its content, but the way it was fixed leaves nvim-jdtls' loader running beside the new one.

- [JDT-4](#jdt-4) 🟠: a `jdt://` name ends in `.class`, so nvim-jdtls still loads every library class first. With two projects the buffer gets two servers, one of them the wrong one. With no server ready, the editor freezes for 5 s and shows a Lua traceback. A fix of a few lines was tried.
- [PRE-1](#pre-1) 🟡: the first Java file still stops at a hit-enter prompt in a terminal of **90 columns or fewer**, so also at 80.
- [SRV-4](#srv-4) 🟡: two editors which start within about 10 ms can still take the same workspace.

**The two decisions made after v1** are honoured, with one gap: "a second Neovim gets its own data folder" does not hold for simultaneous starts ([SRV-4](#srv-4)). "A new file is written only when the user saves it" held on every route tried.

**Sprint state:** the rule of "Finishing a Task" (no open High or Medium) is **not** met.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Library classes (`LibraryClass`) | 0 | 1 | 0 | 2 | [v1](../v1/server-start.md), new below |
| Workspace and life cycle (`Workspace`, `WorkspaceLock`, `ServerConfig`) | 0 | 0 | 1 | 3 | [v1](../v1/server-config.md), new below |
| Missing-part reports (`Preflight`) | 0 | 0 | 1 | 0 | [v1](../v1/preflight.md), below |
| Tests and design rules | 0 | 0 | 1 | 1 | [v1](../v1/tests-and-design-rules.md), new below |
| Platform and config; starting and attaching | 0 | 0 | 0 | 0 | [v1](../v1/platform-config.md), [v1](../v1/server-start.md) |
| Carried: Lombok, JDK catalog | 0 | 0 | 0 | 3 | [LOM-3](../../sprint2/v1/lombok.md#lom-3), [LOM-4](../../sprint2/v1/lombok.md#lom-4), [JDK-1](../../sprint2/v1/jdk-catalog.md#jdk-1) |
| Carried: project location | 0 | 0 | 0 | 3 | [ROOT-4](../../sprint1/v1/project-location.md#root-4), [ROOT-9](../../sprint1/v2/README.md#root-9), [ROOT-10](../../sprint1/v2/README.md#root-10) |
| Carried: build tools | 0 | 0 | 0 | 2 | [BLD-1](../../sprint1/v1/build-tool.md#bld-1), [BLD-2](../../sprint1/v1/build-tool.md#bld-2) |
| **Total** | **0** | **1** | **3** | **14** | |

Open findings of this sprint:

| ID | Severity | Status | Problem |
|---|---|---|---|
| [JDT-4](#jdt-4) | 🟠 Medium | NEW | nvim-jdtls' own loader still runs for every library class |
| [PRE-1](#pre-1) | 🟡 Low | CONFIRMED (partly fixed) | The first Java file asks for a key in terminals of 90 columns or fewer |
| [SRV-4](#srv-4) | 🟡 Low | NEW | Two editors at once can both take a workspace |
| [TST-6](#tst-6) | 🟡 Low | NEW | The new tests pass over JDT-4 and the narrow-terminal prompt |
| [JDT-3](#jdt-3) | 🔵 Info | unchanged Info | A library class buffer restored from a session is blank until `:edit` |
| [JDT-5](#jdt-5) | 🔵 Info | NEW | A library buffer's server is not that of the file you came from |
| SRV-2 | 🔵 Info | unchanged Info | `:JdtRestart` uses a deprecated function ([v1](../v1/server-config.md#srv-2)) |
| SRV-3 | 🔵 Info | unchanged Info | Each server may take 4 GB ([v1](../v1/server-config.md#srv-3)) |
| [SRV-5](#srv-5) | 🔵 Info | NEW | A restart can leave two servers on one workspace for some seconds |
| [TST-5](#tst-5) | 🔵 Info | DOWNGRADED from Low | One break of Task 3 still leaves the tests green |

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Library classes | Workspace and life cycle | Missing parts | Tests and rules |
|---|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | ✅ | n/a |
| 2 End-to-end flow | ⚠️ | ⚠️ | ⚠️ | n/a |
| 4 Transactions and data | ✅ | ⚠️ | n/a | n/a |
| 5 Concurrency and idempotency | ✅ | ⚠️ | ✅ | n/a |
| 6 Error handling and resources | ⚠️ | ✅ | ✅ | n/a |
| 7 External integration | ⚠️ | ⚠️ | ✅ | n/a |
| 8 Performance | ⚠️ | ⚠️ | ✅ | n/a |
| 9 Design | ⚠️ | ✅ | ✅ | ✅ |
| 11 Testing | ⚠️ | ⚠️ | ⚠️ | ⚠️ |
| 12 Operations and build | ✅ | ✅ | ⚠️ | n/a |

## Remediation Priorities

1. [JDT-4](#jdt-4): take over the `*.class` entry too, with the test of [TST-6](#tst-6) using a name which ends in `.class`.
2. [PRE-1](#pre-1): drop the end of the line.
3. [SRV-4](#srv-4): make the takeover of a stale lock exclusive.
4. [TST-6](#tst-6) with these.

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [CFG-1](../v1/platform-config.md#cfg-1) 🔴 `:LspRestart` brings up nvim-lspconfig's jdtls | **fixed** | Real server: `:LspRestart` during the import, twice in a row and when ready, `:lsp restart`, `:LspStop` then `:LspStart`, with and without the name: each time our command (`-Xmx4G`), root `app/`, no `.project`, `.classpath` or `.settings` in `app/` or above. `test_lsp_restart_keeps_our_server` checks the status handler with a hostile message and fails when the `root_dir` hand-over is removed |
| [JDT-1](../v1/server-start.md#jdt-1) 🟠 library classes empty with two projects | **fixed** for the content; see [JDT-4](#jdt-4) | Real server: the second project's `API.class` has 31 lines, also after `:edit`, after `:bwipeout` and a new jump, and when asked during the import. `test_library_class_of_the_second_project` fails without `classes:setup()` |
| [JDT-2](../v1/server-start.md#jdt-2) 🟠 opening a new path writes it | **fixed** | Stand-in server. No file or folder is written by: opening a new path, `-R` (no question at startup), a read-only place (no traceback), a session restore of a deleted file, `:bwipeout` or `:bdelete` and reopen. The server attaches after `:w`, `:wa` from another buffer, `:saveas`, `:w Name.java` from an unnamed buffer, or `:e!` once another program made the file. `:w Other.java` from a new buffer attaches nothing and does not loop. `:wq` on a new file with the real server: 0.1 s, no process left. The test fails without the wait |
| [JDT-3](#jdt-3) 🔵 restored `jdt://` buffer is blank | unchanged Info | Real server, see below |
| [SRV-1](../v1/server-config.md#srv-1) 🟠 two servers on one workspace | **fixed**; residue in [SRV-4](#srv-4), [SRV-5](#srv-5) | Real server: the second editor's `-data` ends in `-2`. `test_a_second_editor_has_its_own_workspace`: the folder is free again once its editor is gone. `test_workspace_lock`: a dead holder, a reused process id and a damaged file are taken over. A lock which always says yes fails both |
| SRV-2 🔵 deprecated `:JdtRestart` | unchanged Info | Read: the pin has not moved |
| SRV-3 🔵 memory | unchanged Info | The design now says a second editor may take another 4 GB. The user's README is Task 8 |
| [PRE-1](#pre-1) 🟡 hit-enter prompt on the first file | **partly fixed** | Sandbox at several widths |
| [DES-1](../v1/tests-and-design-rules.md#des-1) 🟡 three jobs in `ServerConfig` | **fixed** | Read: `ServerMessages` takes `notify`, is wired in `Container` and passed to `ServerConfig`; the exit report now has the `[java]` prefix. `test_server_messages` |
| [TST-5](#tst-5) 🟡 five breaks leave the tests green | mostly fixed | The five changes applied again in copies |
| [CFG-2](../v1/platform-config.md#cfg-2) 🔵 test requirements | **fixed** | Read [tests/README.md](../../../tests/README.md): jdtls, a JDK and the jars are named |
| LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2 🔵 | unchanged Info | `Lombok.lua`, `JdkCatalog.lua`, `ProjectRoot.lua`, `MavenModules.lua` and `BuildTool.lua` are not in the diff. Not in scope |

## New and remaining findings

<a id="jdt-4"></a>
### JDT-4: nvim-jdtls' own loader still runs for every library class

- **Severity:** 🟠 Medium
- **Categories:** 2 End-to-end flow, 6 Error handling and resources, 7 External integration, 8 Performance, 9 Design, 11 Testing
- **Status:** NEW
- **Location:** [LibraryClass.lua:55-68](../../../lua/plugins/java/LibraryClass.lua); upstream `plugin/jdtls.lua:8-16` and `lua/jdtls.lua:1242-1255` of nvim-jdtls

**Evidence.** nvim-jdtls registers `BufReadCmd` for two patterns, `jdt://*` and `*.class`. `LibraryClass:setup` removes the first only. A real library name ends in `.class` (`jdt://contents/apiguardian-api-1.1.2.jar/...%28API.class`), so the second still matches it. Temporary tests with the real server:

| Case | Result |
|---|---|
| Counter around `jdtls.open_classfile`, two projects, a class of the second | it is called; it leaves **1 line** and attaches the **first** project's server |
| The buffer afterwards | **two** jdtls clients, both projects; each request from the buffer goes to both |
| Session restored, the class buffer selected while the server starts | **5.5 s freeze, then a hit-enter prompt with a Lua traceback** (`Must have a jdtls client to load class file or jdt uri`); the buffer stays 1 empty line |
| `:edit` of a `...A.class` name with no server ready (stand-in) | the same traceback, then our warning |
| The two-project and session cases again, with `*.class` also taken over in a copy | nvim-jdtls' loader not called; **one** client, the right one; no freeze, no traceback, only our warning |

**Problem.** The class is meant to be "in place of the one of nvim-jdtls" and is in addition to it. What the user sees as content is right only because ours runs second and overwrites.

**Impact.** A traceback and a frozen editor where a plain message was intended, and a library buffer attached to a server which does not know it. No duplicate result was seen for go-to-definition (the wrong server answered with none). Nothing is written or lost.

**Recommendation.** In `setup`, clear every `BufReadCmd` of the `jdtls` group and register `*.class` again, handing on to `require("jdtls").open_classfile` only for names which do not start with `jdt://` (this was the version tried). Test with a name which ends in `.class`, and assert one client on the buffer.

<a id="jdt-5"></a>
### JDT-5: which server a library buffer gets

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic, 2 End-to-end flow
- **Status:** NEW
- **Location:** [LibraryClass.lua:25-33](../../../lua/plugins/java/LibraryClass.lua), [LibraryClass.lua:52](../../../lua/plugins/java/LibraryClass.lua)

**Evidence.** Real server, two projects:
- go-to-definition on `StringJoiner` from the second project: the class is attached to the first project's server only;
- after `:LspRestart`, a library buffer which was open has no client; `:edit` gives it one.

**Problem.** The first server which has the class wins. That every server has the JDK makes it the first one for JDK classes. `:LspRestart` enables only buffers of files.

**Impact.** Navigation inside such a class resolves against another project's classpath; with the same JDK the result is the same. No wrong result was shown. Before the fix the choice was the first file opened too.

**Recommendation.** With [JDT-4](#jdt-4), ask the servers of the buffer the jump came from first. Not tried.

<a id="jdt-3"></a>
### JDT-3: restored `jdt://` buffers

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow
- **Status:** unchanged Info ([v1](../v1/server-start.md#jdt-3))
- **Location:** [init.lua:10](../../../lua/plugins/java/init.lua) (`ft = "java"`)

**Evidence.** Real server. The class buffer alone in the session: 1 empty line, no client, no message, as in v1. The class in a split beside a Java file: the session file restores it with `:file jdt://...`, which runs no `BufReadCmd`, so it is 1 empty line although nvim-jdtls is loaded; `:edit` then gives the 31 lines.

**Impact.** A blank window after a restore; `:edit` helps once the server is up (before that, see [JDT-4](#jdt-4)). The v1 suggestion of loading on `BufReadPre jdt://*` would not cover the split.

**Recommendation.** Leave it.

<a id="srv-4"></a>
### SRV-4: two editors at once can both take a workspace

- **Severity:** 🟡 Low
- **Categories:** 4 Transactions and data, 5 Concurrency and idempotency, 11 Testing
- **Status:** NEW
- **Location:** [WorkspaceLock.lua:47-64](../../../lua/plugins/java/WorkspaceLock.lua)

**Evidence.** Temporary test: two headless `nvim`, each calling `claim` on the same folder at a set time, 30 rounds each; counted are the rounds in which **both** got it. One `claim` over a stale lock took 10 to 25 ms.

| Lock before | Apart | Both got the folder |
|---|---|---|
| none (first use ever) | 0 ms | 3 of 30 |
| stale | 0 ms | **30 of 30** |
| stale | 5 ms | **30 of 30** |
| stale | 15 ms | 1 of 30 |
| stale | 40 ms or 100 ms | 0 of 30 |

**Problem.** The lock file is never removed, so `wx` succeeds only the first time. Every later claim reads the file, asks for the holder's process (`nvim_get_proc` runs `ps`) and then writes with `w`: two editors both find it stale and both write. On the first use there is also a gap between creating the file and writing the number, in which the other reads an empty file and takes it over.

**Impact.** Two servers on one workspace, what the lock is there to prevent. It takes two editors opening the same project's first Java file within about 10 ms, for example two panes restored by a script.

**Recommendation.** Guard the takeover with a second exclusive step, such as `vim.uv.fs_mkdir` of `<dir>.takeover`, reading the lock again inside it; and treat an empty lock as held for a moment. Not tried.

<a id="srv-5"></a>
### SRV-5: a restart can overlap two servers

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow, 5 Concurrency and idempotency
- **Status:** NEW
- **Location:** upstream `plugin/lspconfig.lua` of nvim-lspconfig (`:LspRestart` starts again after 500 ms); [Workspace.lua:28-41](../../../lua/plugins/java/Workspace.lua)

**Evidence.** Real server, a project of 301 classes, watching the Java processes:

| Action | Two processes on one `-data` |
|---|---|
| `:LspRestart` during the import | from 0.5 s to 9.3 s |
| `:LspRestart` when ready | from 0.5 s to 1.0 s |
| `:lsp restart` when ready | never seen |
| Quit, open again at once | the old server ran on beside the new one for up to 15 s (as in v1) |
| Editor killed with `SIGKILL` | its server was still running about 30 s later |

**Problem.** The lock stands for the editor, not for the server. The same editor, or a new one after the old is gone, gets the folder while the old server still runs.

**Impact.** None seen: every new server became ready. Longer on large projects.

**Recommendation.** None required. `:lsp restart` waits for the old server.

<a id="pre-1"></a>
### PRE-1: the prompt remains in narrow terminals

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 11 Testing, 12 Operations and build
- **Status:** CONFIRMED (partly fixed) ([v1](../v1/preflight.md#pre-1))
- **Location:** [Preflight.lua:63-76](../../../lua/plugins/java/Preflight.lua)

**Evidence.** `nvim A.java` with the two packages missing, as on this machine today:

| Columns | Hit-enter prompt |
|---|---|
| 78, 79, 80, 85, 88, 89, 90 | yes |
| 91, 92, 96, 160 | no |

**Problem.** The line, `[java] run :MasonInstall java-debug-adapter@0.59.0 java-test@0.47.0 and restart`, is 79 cells. The room on the command line is `v:echospace`, the columns less 12 with this config's `showcmd`: 68 at 80 columns.

**Impact.** In a terminal of 90 columns or fewer every first Java file of a session still asks for a key, until Task 5 installs the packages. The warning of `LibraryClass` (88 cells) and the exit report (with the log's path) also wrap at 80 columns; both follow a failure.

**Recommendation.** Without ` and restart` the line is 67 cells: tried, no prompt at 80 and 79 columns (still one at 78). Or install the two packages now.

<a id="tst-6"></a>
### TST-6: the new tests pass over two defects

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_server.py:141-143](../../../tests/test_java_server.py), [test_java_server.py:160-165](../../../tests/test_java_server.py), [test_java_server.py:315](../../../tests/test_java_server.py), [test_java_server.py:416](../../../tests/test_java_server.py)

**Evidence.** Read, against the experiments of [JDT-4](#jdt-4), [PRE-1](#pre-1) and [SRV-4](#srv-4).

| Test | Gap |
|---|---|
| `test_class_file_buffer_without_server_returns` | opens `jdt://contents/x`, which does not end in `.class`, so nvim-jdtls' second loader never runs; its comment on a 5 s wait no longer describes this name |
| `test_library_class_of_the_second_project` | checks the line count, not the clients of the buffer |
| `test_first_java_file_asks_for_no_key` | 160 columns only |
| `test_preflight_names_each_missing_part` | requires fewer than 80 cells; the room at 80 columns is 68 |
| `test_workspace_lock` | no two claims at once: a lock without exclusive creation passes all of `test_java_project` |

**Impact.** JDT-4 and the prompt passed a green suite.

**Recommendation.** A name ending in `.class` and a client count; the first-file test at 80 columns (the driver needs a size argument).

<a id="tst-5"></a>
### TST-5: the changes of v1, applied again

- **Severity:** 🔵 Info
- **Categories:** 11 Testing
- **Status:** DOWNGRADED from Low ([v1](../v1/tests-and-design-rules.md#tst-5))
- **Location:** [test_java_server.py:340-371](../../../tests/test_java_server.py)

**Evidence.** Mutation runs of `test_java_server.py` in copies.

| Change | Result |
|---|---|
| no `nvim_buf_call` in `JdtServer:start` | caught |
| `Readiness` no longer hands the status on | caught |
| exit status 143 reported too | caught |
| no `buftype` or URI guard | **18 passed** |
| Neovim enables jdtls too | 18 passed, and rightly: enabling now hands over to our server, so there is no second client |

The tests asked for in v1 (nested root, two projects, a new file, `:LspRestart`, a second editor, class tests) are there.

**Problem.** The buffers of the guard test which are not files do not exist on disk, so the new "not on disk" return hides the guard.

**Recommendation.** Make the `nofile` buffer of the test an existing file.

## Experiments Run

All temporary, in copies of the repository under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Restart, stop and start commands with the real server | CFG-1 fixed |
| Save, save-as, wipe, reload, session and read-only routes of a new file | JDT-2 fixed |
| Library classes: two projects, during the import, `:bwipeout`, `:edit`, `:LspRestart`; a counter on nvim-jdtls' loader | JDT-1 fixed, JDT-4, JDT-5 |
| Session restore: class alone, in a split, selected while the server starts | JDT-3, JDT-4 |
| `*.class` taken over in a copy | JDT-4 gone |
| First file at ten widths; a shorter line | PRE-1 |
| Claims of two editors at set offsets | SRV-4 |
| Java processes watched over restarts and reopening | SRV-5 |
| 11 mutants, `test_java_server.py` and for the lock `test_java_project.py` | 8 caught. No failing test for 3: the guard ([TST-5](#tst-5)), the exclusive create ([TST-6](#tst-6)), and Neovim enabling jdtls too (equivalent now) |

## Review Limitations

- The Mason packages `java-debug-adapter` and `java-test` are not installed, so the real server ran with no bundles.
- No network and no real project: unmanaged folders only. Maven and Gradle imports, and library names of their classpaths, were not seen; the names end in `.class` for the JDK and for jars in `lib/`.
- `LibraryClass` gives each server 5 s and then drops the class. A slow answer (a large class, a busy server) was not produced.
- The impact of two clients on one library buffer was checked for go-to-definition only, not for hover, references or symbols.
- The prompt was measured in a pseudo terminal with `TERM=xterm-256color`, not in the user's terminal.
- Later tasks are not built and were not reviewed. Windows was not considered.
- The plan still links to v1; it was not changed. The line for Task 3: `**Review:** [Sprint 3 v2](../../../review-project/sprint3/v2/README.md) (0 High, 1 Medium open)`.
