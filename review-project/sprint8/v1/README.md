# Review v1: Neovim config Sprint 8 (Task 8, the README)

## At a Glance

| | |
|---|---|
| Stack | Neovim 0.13.0 config (Lua), jdtls 1.64.0 on Java 25, Maven 3.9.11, Gradle 8.10 wrapper, bubblewrap 0.12.0 |
| Scope | The Java documentation in [README.md](../../../README.md): the `## Java` section, its row under Requirements, the Windows note. Written by `c37de94`, `06af0f1` (goals) and `5738e96` (Spring Boot); reviewed at `e0377d6`. Code is not reviewed again |
| Test baseline | **518 passed, 1 failed** (`test_telescope::test_searches_without_ripgrep_say_so`, as in earlier sprints: this machine has `/usr/bin/rg`). Run in three parts, see Limitations |
| Verification | Temporary probes with the **real** jdtls in the sandbox, offline, in a throwaway copy of the repository with temporary overlays over `~/.m2/repository` and `~/.gradle`; the rest by reading the code and the pinned plugins |
| Findings | 🔴 0 · 🟠 2 · 🟡 5 · 🔵 1 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`.

## Overall Verdict

**2 Medium findings are open, so the rule of "Finishing a Task" is not met yet.** Both are about what jdtls writes into a project, and both are fixed by a few sentences.

The rest of the section is good. The key tables agree with [JavaKeymaps.lua](../../../lua/plugins/java/JavaKeymaps.lua), the versions in the `:MasonInstall` line are the installed ones, and following the text leads from a fresh machine to a working setup as far as that can be checked without a network.

Top risks:

- [DOC-1](java-readme.md#doc-1): the README says no files are added to projects. jdtls writes `target/`, and for Gradle projects `bin/` and `.gradle/`. For Gradle this also misses an anti-goal of the design.
- [DOC-2](java-readme.md#doc-2): after jdtls compiled a broken file, `mvn compile` and `package` can say `BUILD SUCCESS`. Only `clean` shows the error, and the README does not say so.

The hand checks of Task 8 Step 2 are with the user; their unticked items are not a finding.

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | File |
|---|---|---|---|---|---|
| Java setup documentation | 0 | 2 | 5 | 1 | [java-readme.md](java-readme.md) |
| **Total** | **0** | **2** | **5** | **1** | |

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Java setup documentation |
|---|---|
| 1 Business logic | ⚠️ |
| 2 End-to-end flow | ⚠️ |
| 3 Security | ⚠️ |
| 4 Transactions and data | n/a |
| 5 Concurrency and idempotency | ✅ |
| 6 Error handling and resources | ⚠️ |
| 7 External integration | ⚠️ |
| 8 Performance | ⚠️ |
| 9 Design | ⚠️ |
| 10 Language idioms | n/a |
| 11 Testing | n/a |
| 12 Operations and build | ⚠️ |

## Remediation Priorities

1. [DOC-1](java-readme.md#doc-1) and [DOC-2](java-readme.md#doc-2): the two sentences on what jdtls writes and on `clean`. Also a decision of the user on `bin/` in Gradle projects.
2. [DOC-3](java-readme.md#doc-3): say that opening a file runs the build.
3. [DOC-4](java-readme.md#doc-4) to [DOC-7](java-readme.md#doc-7): correct or complete one sentence each.
4. [DOC-8](java-readme.md#doc-8): optional.

## Comparison with Sprint 7 v3

Sprint 7 ended with no High or Medium finding ([Sprint 7 v3](../../sprint7/v3/README.md)). All findings here are new; nothing was upgraded or refuted.

| Carried | Here |
|---|---|
| [SPR-4](../../sprint7/v1/spring-boot.md#spr-4) 🔵 memory of a Spring project | The README now says it ("about 2 GB"). Not measured again |
| [SPR-5](../../sprint7/v1/spring-boot.md#spr-5), [SPR-6](../../sprint7/v1/spring-boot.md#spr-6) 🔵 | Not in scope (code) |
| Older open findings listed as carried in [Sprint 7 v1](../../sprint7/v1/README.md) | Not in scope (code), not probed. SRV-3 (memory of a server) is now told in the README, see [DOC-8](java-readme.md#doc-8) |

## Experiments Run

All temporary, in a `mktemp` folder, since deleted. Its copy of `tests/sandbox.sh` also mounted Maven and laid temporary overlays over `~/.m2/repository` and `~/.gradle`; nothing was written to the real ones.

| Experiment | Result |
|---|---|
| Maven project opened, folder listed | `target/classes/Main.class` |
| Gradle project whose build script writes a file, opened | The file, `bin/main/Main.class`, `.gradle/` |
| Project with `pom.xml` and `build.gradle`, opened | `bin/`, nothing in `target/`: imported as Gradle |
| Broken source saved, then `mvn compile` / `package` / `clean compile` | Success ("Nothing to compile") after an earlier good build; on a never built project failure, then `package` success; `clean compile` fails |
| `target/classes` run after the successful build | `Unresolved compilation problem` |
| `<leader>jg` with `-o -B compile` | Maven ran in a split, `BUILD SUCCESS` |
| `.editorconfig` with indent 2 and line length 60, `gbf` and `gq` | Indent 2, a line of about 100 kept; `gq` formats too |
| `application.properties` changed in a split, not saved, `<leader>jr` | Ran without a message, read the old content |
| `pom.xml` as the first file; a `yml` as the first file | `jg` not mapped; mapped |

## Review Limitations

- **No network.** Not tried: a fresh machine, the start-up installs (jdtls script, Mason, Lombok download), the dependency and Gradle downloads of an import, Mason without `unzip`.
- **Real projects** were not built or opened. Two settings files of `petclinic` were read.
- **Windows** ([DOC-7](java-readme.md#doc-7)): by reading only.
- **Not tried again here**, taken from the reviews of Sprints 1 to 7 and the tests: the root rule, the second editor's workspace, organize imports and extraction limits, `jr` replacing a session, JDK sources, library classes after a session, the Spring server's completion, symbols and closed port, the memory numbers.
- **Saving during a debug session:** one probe saw no change of the running program although `JdtServer` asks for `hotcodereplace = "auto"`. Not looked into; the README claims nothing about it.
- **The baseline is not one run.** `tests/run.py -j 4` was stopped by the reviewer's 30 minute limit on a background command (279 passed, 0 failed by then). The files it had not reached were run afterwards (218 passed, 1 failed), and `test_hostile_tree.py` last (21 passed). The first part ran while the probes ran, on the same machine.
- The plan was not changed to link this version, as the task asked.
