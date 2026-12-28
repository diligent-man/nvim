# Java development in Neovim: design (awaiting approval)

## Intent
Work on the Java projects in `/mnt/DATA/Fast_Local/Source/Java` in Neovim with IDE features. They are mostly Maven,
many use Lombok, some Spring Boot, one is Gradle (petclinic), and one is a large multi-module code base
(`TMA/accedian_ems/so-main`, about 400 `pom.xml`). Targets run from Java 1.5 to 25, mostly 25, 21, 11 and 8.

## Goals
- No false errors from Lombok, from the wrong project root or from the wrong JDK.
- Debug the main class and attach to a running JVM; run or debug one test method or class.
- Organize imports, extract variable / constant / method, format on request.
- Spring Boot: completion in `application.properties` / `.yml`, bean and endpoint symbols.
- Run a Maven or Gradle goal from a key.

## Non-goals
- Changing `JAVA_HOME`, `~/.m2/settings.xml` or the Maven install.
- Reproducing IntelliJ's formatter or inspections.
- Loading `.env` files into launched programs.
- Making `so-main` build if it needs repositories or tools this machine does not have.

## Anti-goals
- Files (`.project`, `.classpath`, `.settings`, `bin/`) appearing in the Java repositories.
- A file reformatted on save.
- Any change in how other languages behave.

## Constraints
- Keep jdtls 1.64.0 from `scripts/install_jdtls.sh`, run on Java 25.
- Plugins are pinned by commit, as elsewhere in this config.
- The new Java code is object-oriented and follows SOLID: one job per class, collaborators passed to `new`, wired in
  one place. Existing modules are not restructured.
- File and folder names are never put into an Ex or shell command string (see `tests/hostile.py`).
- Tests run in the `tests/` sandbox, which has no network.

## Approaches
1. **`nvim-jdtls` on the current jdtls (chosen).** Free, keeps the pinned install. The most wiring.
2. `nvim-java`: all-in-one and quicker, but brings its own installer and default versions.
3. JetBrains `intellij-lsp.nvim`: closest to IntelliJ, but pre-alpha and needs IDEA Ultimate after 30 days.

## Design

### Starting the server
`nvim-jdtls` starts jdtls for Java buffers. It replaces the current `vim.lsp.enable("jdtls")`, so there is exactly one
client. The existing LSP keys keep working.

- **Project root.** Today `.git` wins, and `Source/Java/.git` makes the whole folder one project for every project
  without its own `.git`. New rule, searching upward and stopping at the first `.git`:
  - Maven: from the nearest `pom.xml`, follow the `<module>` lists up to the build which takes it in, also a list kept
    in a subfolder (`so-main/soworkspacesetup`). A parent POM which lists nothing is not that build.
  - Gradle: the outermost folder holding `settings.gradle*` or `build.gradle*`.
  - Without a build file: the folder holding `.classpath` or `.project`, else the file's own folder.
  (Changed after the Sprint 1 review: the earlier rule, the outermost folder with a build file, failed on `so-main`,
  `Core_Java/sample_lib` and `Cybersoft/java_core`.)
- **Workspace.** One per project root, under `~/.cache/jdtls/`, with a name unique to the full path. A second Neovim on
  the same project gets a folder of its own (`-2`), since jdtls does not lock it: it imports the project again and may
  take another 4 GB. (Decided after the Sprint 3 review.)
- **New files.** Nothing is created for you: the server starts for a new file when you first save it, so completion and
  errors begin after `:w`. (Decided after the Sprint 3 review.)
- **Library classes.** Each open server is asked for the class, so go-to-definition also works with two projects open.
- **Lombok.** `-javaagent` with the newest jar in `~/.m2` (1.18.46 today). With none, download a pinned version and
  check its checksum.
- **JDKs.** Every JDK found under `/usr/lib/jvm` is listed as a runtime (8, 17, 21, 25 today), 25 as default.
- **Memory.** Maximum heap 4 GB. (The launcher sets only the starting size, 1 GB; without a maximum, Java on this
  machine could take about 15 GB.)
- **No metadata files** in projects (`java.import.generatesMetadataFilesAtProjectRoot=false`).

### Added parts
| Part | Source |
|---|---|
| `nvim-jdtls`, `nvim-dap`, `nvim-dap-view` (debugger panel), `spring-boot.nvim` | lazy.nvim, pinned commit |
| `java-debug-adapter`, `java-test`, `vscode-spring-boot-tools` | Mason, pinned version |

The `java-test` runner jar and `jacocoagent.jar` are left out of the jdtls bundles.

### Keys
`<leader>j` (Java) and `<leader>d` (debug), both named in which-key.

| Key | Action |
|---|---|
| `<leader>jo` | Organize imports |
| `<leader>jv` / `jc` / `jm` | Extract variable / constant / method (normal and visual) |
| `gbf` | Format file or selection |
| `<leader>jt` / `jT` | Run test method / class |
| `<leader>jd` / `jD` | Debug test method / class |
| `<leader>jr` | Run main class |
| `<leader>jg` | Ask for Maven or Gradle goals and run them in a terminal split |
| `<leader>ju` | Reload the project after a build file change |
| `<leader>db` / `dB` | Breakpoint / conditional breakpoint |
| `<leader>dc` / `dn` / `di` / `do` | Start or continue / step over / into / out |
| `<leader>dt` / `du` / `da` | Stop / show the panel / attach to port 5005 |

### Formatting
The IntelliJ code style files in the projects only select its default style, which jdtls cannot read. Formatting uses
jdtls's formatter with 4 spaces and 120 columns, only on `gbf`.

### Maven and Gradle
`<leader>jg` uses the project's `mvnw` / `gradlew`, else `mvn` / `gradle` on `PATH`, with the environment unchanged.
So Maven runs on Java 17 as it does in a terminal, and a goal which compiles a Java 21 or 25 project is expected to
fail there. Running and testing with `jr`, `jt` and `jd` does not go through Maven.

### Errors
A missing part (jdtls, a Mason package, a Lombok jar, a JDK) gives one notification naming it and the fix. The other
features keep working.

## Checks
- Sandbox tests: the root rule (nested modules, a shared outer `.git`, no build file, hostile folder names), one
  client per buffer, the keys, no metadata files.
- By hand on real projects: a Lombok project shows no false errors; a Spring Boot app starts under the debugger and
  stops at a breakpoint; a JUnit 5 method runs; `so-main` imports.
- README: the new requirements and keys.

## Left to the builder
Module layout, exact pinned versions, and whether jdtls is started from an ftplugin or a `FileType` autocommand.
