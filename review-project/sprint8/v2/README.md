# Review v2: re-verification of v1 (Neovim config Sprint 8, the README)

## At a Glance

| | |
|---|---|
| Scope | The fixes of [v1](../v1/README.md): commit `b470d7f`, its changes to [README.md](../../../README.md). The commit also adds the v1 reports and changes no code |
| Test baseline | Not run: only Markdown changed. The last one is in [v1](../v1/README.md) |
| Verification | Each changed sentence read against the code; temporary probes with the **real** jdtls in the sandbox, offline, on a `git archive` copy with temporary overlays over `~/.m2/repository` and `~/.gradle` |
| Open findings | 🔴 0 · 🟠 0 · 🟡 1 · 🔵 2 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `fixed`, `NEW`.

## Overall Verdict

**All eight findings of v1 are fixed as far as the README goes. No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

Three smaller points are new: one sentence added by the fix is incomplete ([DOC-9](#doc-9)), and two things showed up while trying the new text ([DOC-10](#doc-10), [DOC-11](#doc-11)).

**Open for the user, not a README defect:** a Gradle project gets `bin/`, which the design's anti-goal names among the files that must not appear in the Java repositories ([DOC-1](../v1/java-readme.md#doc-1)). The README now tells the truth about it. Whether to accept it (a ruling in the design or plan) or to open a task is undecided. `b470d7f` changes neither document, so the v1 report is where this is written down.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Java setup documentation | 0 | 0 | 1 | 2 | [v1 java-readme.md](../v1/java-readme.md), this file |
| **Total open** | **0** | **0** | **1** | **2** | |

<a id="doc-9"></a>
### DOC-9: a configuration file of a Spring Boot project runs the build too

- **Severity:** 🟡 Low
- **Categories:** 3 Security, 12 Operations
- **Status:** NEW
- **Location:** [README.md:100](../../../README.md); [SpringBoot.lua:82](../../../lua/plugins/java/SpringBoot.lua)

**Evidence.** A Gradle project whose `build.gradle` names Spring Boot and writes a file. Only `src/main/resources/application.yml` was opened: the file was written.

**Problem.** "Opening a Java file imports its project" names Java files only. v1's suggested wording had the same gap.

**Impact.** A user who opens only `application.yml` of an untrusted project, to read its settings, runs its build scripts.

**Recommendation.**

> Opening a Java file, or an `application*.yml` / `.properties` of a Spring Boot project, imports the project: ...

<a id="doc-10"></a>
### DOC-10: after `clean` alone, `jr` finds no class

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow, 7 External integration
- **Status:** NEW
- **Location:** [README.md:161](../../../README.md)

**Evidence.** A Maven project open in the editor; `jr` printed the program's output. After `mvn clean`, `jr` and a second `jr` ended in the terminal with `Error: Could not find or load main class Main` (`ClassNotFoundException`). jdtls did not build the classes again. After `mvn compile`, `jr` worked.

**Problem.** The new advice is about `clean`. `clean package` and `clean test`, as written, compile again and are fine when they succeed. A `clean` on its own, or a clean build which fails, leaves no classes.

**Impact.** A confusing error with an easy way out.

**Recommendation.** Add to the same paragraph:

> After `clean` alone, or a clean build which failed, `jr` reports `ClassNotFoundException` until the project is compiled again (`<leader>jg` `compile`).

<a id="doc-11"></a>
### DOC-11: two limits of the formatting sentences

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow
- **Status:** NEW
- **Location:** [README.md:114](../../../README.md)

**Evidence.**

- With `max_line_length = 40` in `.editorconfig`, a long `//` comment typed into a Java file was broken into two lines at that width (`textwidth` 40, `formatoptions` `jcroql`). This is Neovim's own wrapping.
- A `gq` 4 s after the import had finished left the file as it was, without a message; in a second run, 8 s after, it formatted at once. Neovim waits 500 ms for `gq`, and the first format of a server takes longer (an explanation by reading, from one occurrence). `gbf` runs in the background and does not have this limit.

**Problem.** "`max_line_length` is not used" is true of `gbf` and `gq`, which the sentence is about, not of typing a comment.

**Impact.** Small.

**Recommendation.**

> `gbf` and `gq` do not use its `max_line_length`; Neovim itself wraps a comment there as you type it. Just after the start `gq` can do nothing: `gbf` waits for the server.

## Feature × Category Matrix

Only the categories which the changed sentences touch. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Java setup documentation |
|---|---|
| 1 Business logic | ✅ |
| 2 End-to-end flow | ⚠️ |
| 3 Security | ⚠️ |
| 6 Error handling and resources | ✅ |
| 7 External integration | ⚠️ |
| 8 Performance | ✅ |
| 9 Design | ✅ |
| 12 Operations and build | ⚠️ |

## Remediation Priorities

1. [DOC-9](#doc-9): a few words.
2. [DOC-10](#doc-10), [DOC-11](#doc-11): optional.

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [DOC-1](../v1/java-readme.md#doc-1) 🟠 files written into projects | fixed (README). `bin/` against the anti-goal: **open for the user** | The sentence agrees with the three listings of v1 (Maven, Gradle, both) |
| [DOC-2](../v1/java-readme.md#doc-2) 🟠 goals succeed on broken code | fixed | The paragraph agrees with the v1 runs, `clean compile` failing on the broken source included. See [DOC-10](#doc-10) for `clean` alone |
| [DOC-3](../v1/java-readme.md#doc-3) 🟡 import runs the build | fixed for Java files; the rest is [DOC-9](#doc-9) | v1 build script probe; the message "jdtls is still starting" read in `Readiness.lua` |
| [DOC-4](../v1/java-readme.md#doc-4) 🟡 unsaved files | fixed | `jr`, `jt`, `jd`, `dc` and also `jT`, `jD` go through `is_saved` (read); `dc` only when it starts a session, as "do not start" says. Other files not checked: v1 probe. `jg` "after a warning about its unsaved files": read, and `test_java_project` asserts the warning |
| [DOC-5](../v1/java-readme.md#doc-5) 🟡 `.editorconfig` | fixed | Probe: `gq` turned a 2 space indent into 4 without an `.editorconfig`; v1: indent from `.editorconfig`, line length kept. See [DOC-11](#doc-11) |
| [DOC-6](../v1/java-readme.md#doc-6) 🟡 both build files | fixed | v1 probe |
| [DOC-7](../v1/java-readme.md#doc-7) 🟡 Windows | fixed | By reading only: `jvm_dir` is `/usr/lib/jvm`, and without a JDK the Spring plugin takes `JAVA_HOME` (else `java` on `PATH`) |
| [DOC-8](../v1/java-readme.md#doc-8) 🔵 small omissions | fixed, all six | By reading: `unzip` in the row; heap 4 GB plus 1 GB; keys after a `yaml` file (v1 probe); `-pl <module> -am` and `:<module>:test` (the tools' usual options, not run); `servers.lua`; "the newest JDK there was when it was installed" matches `find_java_home` in `install_jdtls.sh` |

## Experiments Run

All temporary, in a `mktemp` folder, since deleted.

| Experiment | Result |
|---|---|
| Only `application.yml` of a Gradle Spring Boot project opened | The build script ran |
| `jr`, `mvn clean`, `jr`, `jr`, `mvn compile`, `jr` | Output, class not found twice, output |
| `gq` on a 2 space indented file, two runs | Nothing 4 s after the import; 4 spaces 8 s after |
| Long comment typed with `max_line_length = 40` | Wrapped |

## Review Limitations

- **No network:** nothing about downloads or a fresh machine was tried, as in v1.
- **Windows:** by reading only.
- `-pl <module> -am` and `:<module>:test` were not run. `jt` after a `clean` was not tried.
- The first `gq` doing nothing was seen once.
- The test suite was not run.
