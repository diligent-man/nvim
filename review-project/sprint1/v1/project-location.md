[Back to the review](README.md)

# Project location: `ProjectRoot` and `Workspace`

## Overview

**Scope.** [ProjectRoot.lua](../../../lua/plugins/java/ProjectRoot.lua), [Workspace.lua](../../../lua/plugins/java/Workspace.lua), and their tests in [test_java_project.py](../../../tests/test_java_project.py).

**Flow.** `ProjectRoot:find(file)` gives the folder which Task 3 hands to jdtls as the project, and `Workspace:dir(root)` names that project's jdtls data folder. A wrong root is therefore a wrong classpath for every file under it.

**Assumptions.** jdtls is given only the root folder, as the plan's `ServerConfig.build` says (`bundles` and `settings` as init options, nothing which names further folders).

**The code does what the design and the plan say.** ROOT-1 to ROOT-3 are cases where that rule gives a wrong result on folders in `/mnt/DATA/Fast_Local/Source/Java`, against the design goal "No false errors from ... the wrong project root". By the plan's "Finishing a Task", a finding which contradicts the design goes to the user before it is fixed.

**How ROOT-1 to ROOT-3 were checked.** A temporary LSP client started the installed jdtls 1.64.0 in a copy of the test sandbox (no network, empty `HOME`, jdtls and `~/.m2/repository` mounted read-only) on small synthetic projects with the same POM structure as the real folders. It asked for `java.project.getAll` and collected the diagnostics of one file. No editor was started, and the real projects were only read.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [ROOT-1](#root-1) | 🟠 Medium | NEW | `so-main`: the outermost POM lists no modules, so jdtls imports no project at all |
| [ROOT-2](#root-2) | 🟠 Medium | NEW | Independent projects under an outer POM get that POM's folder and are not on its classpath |
| [ROOT-3](#root-3) | 🟠 Medium | NEW | A source tree without a build file gets one root per package folder, with false errors |
| [ROOT-4](#root-4) | 🔵 Info | NEW | The "folder holds one of these files" loop exists twice; `has_build_file` is not in the plan's class table |

`Workspace` has no finding. What was checked is at the end.

<a id="root-1"></a>
## ROOT-1: `so-main` gets no Java project

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow, 7 External integration
- **Status:** NEW
- **Location:** [ProjectRoot.lua:43-53](../../../lua/plugins/java/ProjectRoot.lua)

**Evidence.** In the real folder, `TMA/accedian_ems/so-main/pom.xml` has `<packaging>pom</packaging>` and zero `<module>` elements. The modules are listed by the POMs below it (`business/pom.xml`, `common/pom.xml`, ...) and for the whole workspace by `soworkspacesetup/pom.xml`, which starts with `<module>..</module>`, `<module>../common</module>`. The rule returns `so-main`. Probe on the same structure:

```
so_outermost: root=so                     projects=[]                    diagnostics=[]
so_aggregator_control: root=so/business   projects=['so/business/app']   diagnostics=[Type mismatch: cannot convert from String to int]
so_workspace_aggregator: root=so/setup    projects=['so/business/app']   diagnostics=[Type mismatch: cannot convert from String to int]
```

The probed file holds a deliberate type error. With the root the rule gives, it is not reported.

**Problem.** "Outermost folder with a `pom.xml`" assumes that the outer POM aggregates what is below it. A parent POM does not have to: jdtls reads the root's POM and follows its `<module>` elements, and does not search the folders below.

**Impact.** The largest code base of the design has no classpath, no type errors, no navigation across files. The design check "`so-main` imports" cannot pass. `<leader>jg` (Task 6) would also run in a folder which builds nothing but the parent POM.

**Recommendation.** Ask the user which of these to take:
1. A per-project override given to `ProjectRoot` by `Container` (data, no class change later): `so-main` → `so-main/soworkspacesetup`. One server for the whole code base. Verified above on the synthetic structure.
2. Move to an outer POM only when its `<module>` list reaches the inner one. This gives `so-main/business`, `so-main/common` and so on: one server per group, each with up to 4 GB heap.

<a id="root-2"></a>
## ROOT-2: independent projects under an outer POM

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow
- **Status:** NEW
- **Location:** [ProjectRoot.lua:43-53](../../../lua/plugins/java/ProjectRoot.lua)

**Evidence.** `Core_Java/pom.xml` is a `jar` project; its `<modules>` block is commented out, and it uses `sample_lib` and `modularized_sample_lib` as dependencies. Both have their own `pom.xml` in subfolders, and neither is a module. The rule returns `Core_Java` for their files. Probe on the same structure:

```
core_outermost: root=core                   projects=['core']             diagnostics=[B.java is not on the classpath of project t-core, only syntax errors are reported]
core_nearest_control: root=core/sample_lib  projects=['core/sample_lib']  diagnostics=[Type mismatch: cannot convert from String to int]
```

**Problem.** Same assumption as ROOT-1, with the other result: a project is imported, but not the one which holds the file.

**Impact.** Both sub-projects get syntax errors only. A wider scan of the real folder found no other case apart from copies of `pom.xml` in `bin/` folders, which are harmless.

**Recommendation.** Option 2 of [ROOT-1](#root-1) fixes this: `sample_lib` is not a module of `Core_Java`, so it stays its own root. Option 1 alone does not; it would need two more override entries.

<a id="root-3"></a>
## ROOT-3: a source tree without a build file

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow, 8 Performance
- **Status:** NEW
- **Location:** [ProjectRoot.lua:34](../../../lua/plugins/java/ProjectRoot.lua), [ProjectRoot.lua:41](../../../lua/plugins/java/ProjectRoot.lua)

**Evidence.** `Cybersoft/java_core` has no `pom.xml` or Gradle file, but `src/main/java` with 55 `.java` files (54 with a `package` line) in 23 folders, and an Eclipse `.classpath` (`src/main/java` as source) and `.project`. These are all the Java files in the user's folder which lie under no build file. Each of the 23 folders becomes a root of its own. Probe:

```
loose_own_folder: root=cy/core/src/main/java/com/x/capstone
  The declared package "com.x.capstone" does not match the expected package ""; The import com.x cannot be resolved
loose_eclipse_metadata_folder: root=cy/core (with .classpath and .project)
  projects=['cy/core']  diagnostics=[]
```

When the probe also sent `triggerFiles` (which the plan's init options do not hold), the own-folder root gave "non-project file, only syntax errors are reported" instead of the two errors: no false errors then, but no analysis either.

**Problem.** A file's own folder is its source root only for the default package. The design names this rule, so it is a design question.

**Impact.** False errors on the files of this project, the thing the design's first goal excludes. Opening files of several packages also starts one jdtls per folder, each with its own workspace and up to 4 GB heap.

**Recommendation.** Ask the user. The smallest change: when no build file is found, take the folder which holds `.classpath` or `.project`, with a test for it. It was verified above and covers the only such project there. Folders without any of these keep the own-folder fallback.

<a id="root-4"></a>
## ROOT-4: duplicated marker loop

- **Severity:** 🔵 Info
- **Categories:** 9 Design
- **Status:** NEW
- **Location:** [ProjectRoot.lua:21-29](../../../lua/plugins/java/ProjectRoot.lua), [BuildTool.lua:28-36](../../../lua/plugins/java/BuildTool.lua)

`has_build_file` and `BuildTool:matches` are the same loop, and the plan's class table lists only `find` as a public method of `ProjectRoot`. The plan also specifies `ProjectRoot.new{ build_files }` and forbids requiring a sibling class, so the copy follows from it. Passing the `BuildTool` objects to `ProjectRoot` and calling `matches` would remove it. Not needed now.

## Checked without a finding

- **Hostile and odd names** (temporary test): 21 project folders named with every shape of `tests/hostile.py`, the line break name, `$HOME`, `${HOME}`, `~`, `~root`, `%`, `#`, a backslash, `dự án 1`, a trailing space, a line break and `]==]`. For each, `find` returned the folder exactly, `dir` gave a plain name, `BuildTool:command` gave the exact wrapper path, and no marker was written.
- **Search rule:** by reading, each obvious wrong rule (`.git` wins, nearest build file, no stop at `.git`) fails at least one of the five root tests.
- **`Workspace`:** 40-byte name limit, 16 hex digits of the digest, plain characters. A root with a trailing slash would give another folder (`/a/b/` differs from `/a/b`), but `find` never returns one.
- **Contract:** `find` expects a full path, as annotated. `""` or a bare name gives `.`; Task 3 has to pass buffer names of real files only.
- **Cost:** a handful of `fs_stat` calls per parent folder, once per buffer. Not measured.
