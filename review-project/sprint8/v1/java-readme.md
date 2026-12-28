[Back to the review](README.md)

# Java setup documentation (README)

## Overview

**Scope.** What [README.md](../../../README.md) says about the Java setup: the [`## Java` section](../../../README.md#java), its row under Requirements and the Windows note. These lines were written by `c37de94`, `06af0f1` and `5738e96`. The code was reviewed in Sprints 1 to 7 and is read here only to judge the text.

**Assumptions.** The reader is the owner of the machine, or someone setting the config up on a new one, and acts on the text. "Files in your projects" means anything under a project folder, ignored by git or not: the design names `bin/` among the files which must not appear.

**Flow of a new user.** Requirements table, first start (lazy.nvim, Mason, `install_jdtls.sh`), restart, first Java file (import; Lombok download where `~/.m2` has none), keys. Following the text reaches a working setup as far as it can be checked without a network. What the text leaves out on the way is in [DOC-3](#doc-3) and [DOC-8](#doc-8).

## Findings Summary

| ID | Severity | Status | Finding |
|---|---|---|---|
| [DOC-1](#doc-1) | 🟠 Medium | NEW | "No files are added to your projects" is wrong: `target/`, `bin/`, `.gradle/` are written |
| [DOC-2](#doc-2) | 🟠 Medium | NEW | A Maven goal can report `BUILD SUCCESS` on code which does not compile, and the README does not say so |
| [DOC-3](#doc-3) | 🟡 Low | NEW | Not told: opening a Java file runs the project's build and downloads |
| [DOC-4](#doc-4) | 🟡 Low | NEW | "Nothing is run or debugged while a file of the project is unsaved" holds for Java buffers only |
| [DOC-5](#doc-5) | 🟡 Low | NEW | "A project's `.editorconfig` wins": not its `max_line_length` |
| [DOC-6](#doc-6) | 🟡 Low | NEW | A project with `pom.xml` and `build.gradle` is imported as Gradle while `jg` runs Maven |
| [DOC-7](#doc-7) | 🟡 Low | NEW | The Windows note does not say that the Java setup looks for JDKs in `/usr/lib/jvm` only |
| [DOC-8](#doc-8) | 🔵 Info | NEW | Small omissions and imprecisions |

<a id="doc-1"></a>
## DOC-1: "No files are added to your projects" is wrong

**Severity:** 🟠 Medium. **Categories:** 2 End-to-end flow, 12 Operations. **Status:** NEW.

**Location:** [README.md:98](../../../README.md).

**Evidence.** Real jdtls 1.64.0 on new projects in the sandbox. Each was opened on `Main.java`, nothing else was done, and the folder was listed afterwards.

| Project | Written by jdtls into the project |
|---|---|
| Maven (`pom.xml`) | `target/classes/Main.class` |
| Gradle (`settings.gradle`, `build.gradle`, wrapper 8.10) | `bin/main/Main.class`, 9 files under `.gradle/` |
| Both `pom.xml` and `build.gradle` | `bin/main/Main.class` (also `.gradle/`) |

What does hold: no `.project`, `.classpath` or `.settings` appeared, and [test_no_metadata_files_in_the_project](../../../tests/test_java_server.py) covers that for Maven.

**Problem.** The sentence is about "files", not "metadata files". A user who believes it does not look for `bin/` before a `git add`.

**Impact.** Compiled classes and Gradle's folder can end up in a commit of a project whose `.gitignore` does not name them. The user's `petclinic` does ignore `target/`, `bin/` and `.gradle` (read only). The design's anti-goal names `bin/` among the files which must not appear in the Java repositories; that is not met for a Gradle project, whatever the README says. Only a Maven project was ever checked for it.

**Recommendation.** Replace the sentence with:

> jdtls writes no `.project`, `.classpath` or `.settings` into your projects, but it does compile them: a Maven project gets `target/`, a Gradle project `bin/` and `.gradle/`. Keep these in the project's `.gitignore`.

Whether `bin/` is acceptable for Gradle projects is for the user to decide (a ruling against the design's anti-goal, or a task).

<a id="doc-2"></a>
## DOC-2: a Maven goal can succeed on code which does not compile

**Severity:** 🟠 Medium. **Categories:** 1 Business logic, 7 External integration, 12 Operations. **Status:** NEW.

**Location:** [README.md:139](../../../README.md) (Maven and Gradle), [README.md:147](../../../README.md) (Limits).

**Evidence.** A Maven project open in the editor with real jdtls, Maven 3.9.11 offline in the sandbox.

1. `mvn compile` on the good source: `BUILD SUCCESS`.
2. `int number = "no";` typed into `Main.java` and saved. The editor shows the type error.
3. `mvn compile`: `Nothing to compile - all classes are up to date.` `BUILD SUCCESS`.
4. `java -cp target/classes Main`: `java.lang.Error: Unresolved compilation problem`.

A second run on a project which Maven had not built yet: `compile` failed as it should, then `package -DskipTests` on the same broken source ended with exit 0 and a jar. In both runs `clean compile` failed with javac's error.

**Problem.** jdtls and Maven share `target/classes`. The Eclipse compiler writes a class also for a source with errors, newer than the source, and Maven takes it as up to date.

**Impact.** `<leader>jg` `package` or `verify` can report success and produce an artifact which throws where the error is. A test which does not reach the broken line passes. This is what jdtls does in any editor, but the README tells the user that goals behave as in a terminal and says nothing about it.

**Recommendation.** Add to "Maven and Gradle":

> In a Maven project jdtls compiles into the same `target/classes`, also a file with errors. Maven takes these classes as up to date, so a goal can succeed on code which does not compile. Run `clean` first when the result counts: `clean package`, `clean test`.

<a id="doc-3"></a>
## DOC-3: opening a file runs the project's build and downloads

**Severity:** 🟡 Low. **Categories:** 3 Security, 12 Operations. **Status:** NEW.

**Location:** [README.md:80](../../../README.md).

**Evidence.** A `build.gradle` with `file('BUILD_SCRIPT_RAN').text = '...'`. Opening `Main.java` created the file; no key was pressed. Downloads were not observed, the sandbox has no network: that Maven dependencies and a Gradle distribution are fetched on import is from jdtls's known behaviour, not tried here.

**Problem.** The README names the Lombok download and the Mason packages, not the import: the first Java file of a project runs its Gradle build scripts, fetches dependencies into `~/.m2` or `~/.gradle`, and needs time before `jr`, `jt` and `jd` work.

**Impact.** A user who opens a file of a cloned, untrusted project to read it runs that project's code, without being asked.

**Recommendation.** Add under "The project":

> Opening a Java file imports its project: dependencies are downloaded (Maven, Gradle), and a Gradle project's build scripts run, so open only projects you would build. The first import takes a while; until it is done `jr`, `jt` and `jd` say "jdtls is still starting".

<a id="doc-4"></a>
## DOC-4: unsaved files which are not Java do not stop a run

**Severity:** 🟡 Low. **Categories:** 2 End-to-end flow, 6 Error handling. **Status:** NEW.

**Location:** [README.md:102](../../../README.md); [JavaRunner.lua:41](../../../lua/plugins/java/JavaRunner.lua), [GoalRunner.lua:128](../../../lua/plugins/java/GoalRunner.lua).

**Evidence.** A program which prints `application.properties`. The file was changed in a split and not saved, then `<leader>jr` from `Main.java`: no message, the program printed `name=disk`, the old content. In the code, `is_saved` looks at the buffers attached to jdtls, which are the Java ones. `<leader>jg` warns `not saved: ...` and runs.

**Problem.** The sentence says "a file of the project".

**Impact.** A change to `application.yml` which was not saved (a port, a profile) is silently not in the run. `autowriteall` saves on most ways of leaving a buffer, a split is the exception.

**Recommendation.**

> `jr`, `jt`, `jd` and `dc` do not start while a Java file of the project is unsaved, since jdtls compiles the files on disk. Other files (`application.yml`, `pom.xml`) are not checked: save them first. `jg` only warns.

<a id="doc-5"></a>
## DOC-5: `.editorconfig` decides the indentation, not the line length

**Severity:** 🟡 Low. **Categories:** 2 End-to-end flow. **Status:** NEW.

**Location:** [README.md:103](../../../README.md).

**Evidence.** A folder with `.editorconfig`: `indent_style = space`, `indent_size = 2`, `max_line_length = 60`. Neovim set `shiftwidth` 2 and `textwidth` 60. `gbf` indented by 2 and left a line of about 100 characters as it was. Neovim's own `gq` over the file also formatted it through jdtls, with the same result.

**Problem.** "4 spaces and 120 columns, and a project's `.editorconfig` wins" reads as: it wins over both. Also, `gbf` is not the only command which formats; `gq` does too.

**Impact.** Code formatted for a project with a 100 column rule keeps lines of up to 120.

**Recommendation.**

> Nothing is formatted on save. `gbf` (and Neovim's `gq`) format with 4 spaces and 120 columns (`misc/java/eclipse-format.xml`). A project's `.editorconfig` decides tabs or spaces and the indent width; its `max_line_length` is not used.

<a id="doc-6"></a>
## DOC-6: with both build files, jdtls and `jg` use different tools

**Severity:** 🟡 Low. **Categories:** 7 External integration. **Status:** NEW.

**Location:** [README.md:141](../../../README.md).

**Evidence.** A project with `pom.xml`, `settings.gradle` and `build.gradle`: opening it wrote `bin/main/Main.class` and nothing into `target/`, as the Gradle project did. `<leader>jg` picks Maven first ([Container.lua](../../../lua/plugins/java/Container.lua), list `tools`).

**Problem.** "A project with both kinds of build file runs Maven" is true of `jg` only. The user's `petclinic` has both.

**Impact.** A user takes it that completion, errors, `jr` and `jt` follow `pom.xml`. A dependency added to `pom.xml` only is then "missing" in the editor. This consequence is inferred from the import, not tried.

**Recommendation.**

> A project with both kinds of build file: `jg` runs Maven, but jdtls imports it as a Gradle build.

<a id="doc-7"></a>
## DOC-7: the Windows note does not cover the Java setup

**Severity:** 🟡 Low. **Categories:** 12 Operations. **Status:** NEW. By reading only.

**Location:** [README.md:53](../../../README.md); [Container.lua:48](../../../lua/plugins/java/Container.lua), [Lombok.lua:124](../../../lua/plugins/java/Lombok.lua).

**Problem.** The note says Windows needs "the same Neovim version and tools, with these differences". The JDK folder is fixed to `/usr/lib/jvm`, and the Lombok download is checked with `sha256sum`. Neither is listed.

**Impact.** On Windows the first Java file of a session warns `no JDK found in /usr/lib/jvm`, jdtls gets no list of JDKs and the Spring server runs on `JAVA_HOME`, which may be too old for it. Where `~/.m2` has no Lombok, the download fails without a `sha256sum`.

**Recommendation.** Add to the note:

> the Java setup is made for Linux: it looks for JDKs in `/usr/lib/jvm` only, so on Windows jdtls gets no list of JDKs and the Spring Boot server runs on `JAVA_HOME`

<a id="doc-8"></a>
## DOC-8: small omissions and imprecisions

**Severity:** 🔵 Info. **Categories:** 8 Performance, 9 Design, 12 Operations. **Status:** NEW.

| Where | Note | Suggested wording |
|---|---|---|
| [README.md:32](../../../README.md) (Requirements) | The three Java packages are `.vsix` archives, which Mason opens with `unzip` (read in `mason-core`; not tried without it) | add `unzip` to the Java row |
| [README.md:100](../../../README.md) | "up to 4 GB per project" is the heap limit of jdtls; a Spring project has 1 GB more for its server, and Java uses memory beside the heap | "up to 4 GB of heap per project, 5 GB with Spring Boot" |
| [README.md:120](../../../README.md) | The keys are also set after `application.yml` (or any `yaml` file). With `pom.xml` as the first file, `jg` is not mapped (tried). The heading says so, the "also from a `pom.xml`" below it is easy to read otherwise | "also from a `pom.xml` or a build file, once a Java or `yaml` file was opened" |
| [README.md:143](../../../README.md) | `-pl` is Maven's; a module which needs its siblings also wants `-am` | "add `-pl <module> -am` (Maven) or name the task `:<module>:test` (Gradle)" |
| [README.md:156](../../../README.md) | A new jdtls add-on from Mason also needs an entry in `lua/plugins/mason_lspconfig/utils/servers.lua`, or it is not installed by itself | name the second file |
| [README.md:32](../../../README.md) | jdtls runs on the JDK which was the newest when `install_jdtls.sh` ran (written into `~/.local/bin/jdtls`); a newer one installed later is not picked up | "jdtls on the newest at its installation" |
