# Review v2: re-verification of v1

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | The findings of [Sprint 1 v1](../../sprint1/v1/README.md) and the fix diff `d2a1396..97b0801`: new `MavenModules.lua`, changed `ProjectRoot.lua`, `test_java_project.py`, design and plan |
| Test baseline | Full suite without the reviewer's temporary files: 434 passed, 1 failed, 513 s. `test_java_project`: 16 passed, 0 failed |
| Verification | Temporary tests in the sandbox, probes of jdtls 1.64.0 on synthetic projects, roots of all 3523 Java folders of `/mnt/DATA/Fast_Local/Source/Java` (read only) |
| Open findings | 🔴 0 · 🟠 0 · 🟡 6 · 🔵 5 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `unchanged Info`.

**The one failing test** is `test_telescope::test_searches_without_ripgrep_say_so`, as in v1: this machine has `/usr/bin/rg`. The sprint touches neither Telescope nor that test.

## Overall Verdict

The three Medium findings of v1 are fixed, and so is TST-1. No High or Medium finding is open.

On the real folders, no module gets a worse root than under the old rule, by the measure used here (does the root's module tree hold the file's module): 234 modules with 10666 Java files are now inside their root's tree and were not before, none was lost, and 3 modules with 6 files are outside it only if Maven's profiles are not counted ([ROOT-10](#root-10)). jdtls does read the modules of profiles.

What remains is small and new with the fix:
- [ROOT-5](#root-5): a Gradle project below a `pom.xml` gets the Maven folder, against the design. No real folder is laid out so.
- [ROOT-6](#root-6): a folder name with `$NAME` hides an aggregator kept in a subfolder.
- [ROOT-7](#root-7), [ROOT-8](#root-8): a crafted repository can freeze the editor through its `pom.xml`. Nothing calls `find` yet (Task 3).
- [TST-2](#tst-2), [TST-3](#tst-3): no hostile-name test for the root rule; the plan's test table is stale.

**Sprint state:** the rule of "Finishing a Task" (no open High or Medium) is met. The Low findings are small; fix them now, or leave them for Sprint 2's review to carry.

The implementer's figures, checked:

| Claim | Result |
|---|---|
| `so-main` resolves to `soworkspacesetup` except `medpoc` | **Partly refuted.** 10542 files resolve there. `medpoc` (90), `business/businesslicensing` (16), `businesslicensingclient` (7) and `businessgwttestutils` (1) are their own roots, as no POM lists them; 6 files resolve to `common/build` |
| Average 14 ms, slowest 57 ms per lookup | **Average holds, slowest does not.** One lookup per folder, idle machine: warm cache mean 9 ms, median 8, p99 27, max 148; new cache mean 21, median 20, p99 54, max 147. One run each; good for relative comparison only |

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Project location (`ProjectRoot`, `MavenModules`, `Workspace`) | 0 | 0 | 4 | 3 | [v1](../../sprint1/v1/project-location.md), new below |
| Build tools (`BuildTool`) | 0 | 0 | 0 | 2 | [v1](../../sprint1/v1/build-tool.md) |
| Tests and design rules | 0 | 0 | 2 | 0 | [v1](../../sprint1/v1/tests-and-design-rules.md), new below |
| **Total** | **0** | **0** | **6** | **5** | |

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Project location | Build tools | Tests and rules |
|---|---|---|---|
| 1 Business logic | ⚠️ | ⚠️ | n/a |
| 2 End-to-end flow | ⚠️ | ✅ | n/a |
| 3 Security | ⚠️ | ✅ | n/a |
| 6 Error handling and resources | ⚠️ | ✅ | n/a |
| 7 External integration | ⚠️ | ✅ | n/a |
| 8 Performance | ⚠️ | ✅ | n/a |
| 9 Design | ⚠️ | ⚠️ | ✅ |
| 11 Testing | ⚠️ | ✅ | ⚠️ |

## Remediation Priorities

None is required to finish the sprint. In this order, if fixed now:

1. [ROOT-6](#root-6): one option in one line, with [TST-2](#tst-2) as its failing test.
2. [ROOT-7](#root-7) and [ROOT-8](#root-8): a type and size check and a simpler pattern. Best done before Task 3 makes `find` run on every Java buffer.
3. [ROOT-5](#root-5): leave `pom.xml` out of the outward search of the Gradle branch.
4. [TST-3](#tst-3): bring the plan's test table up to date.
5. [ROOT-10](#root-10): tell the user; no code change proposed.

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [ROOT-1](../../sprint1/v1/project-location.md#root-1) 🟠 `so-main` gets no Java project | fixed | Real folders: 10542 files resolve to `so-main/soworkspacesetup`. jdtls probe on a synthetic copy of the structure: the module is imported and its type error reported. The tests of an aggregator in a subfolder fail with the old `ProjectRoot` and pass now. The real `so-main` was not imported |
| [ROOT-2](../../sprint1/v1/project-location.md#root-2) 🟠 independent projects under an outer POM | fixed | Real folders: `sample_lib` (2 files) and `modularized_sample_lib` (8) are their own roots. jdtls probe: `core/sample_lib` imported, type error reported. `test_a_project_no_pom_lists_is_its_own_root` fails with the old class |
| [ROOT-3](../../sprint1/v1/project-location.md#root-3) 🟠 source tree without a build file | fixed | Real folders: all 55 files of `Cybersoft/java_core` resolve to it. jdtls probe on a tree with `.classpath` and `.project` and two packages: one project, only the deliberate type error. `test_no_build_file_takes_the_eclipse_folder` fails with the old class |
| [ROOT-4](../../sprint1/v1/project-location.md#root-4) 🔵 duplicated marker loop | unchanged Info | Read. `has_build_file` is now `holds(folder, names)`, still the loop of `BuildTool:matches` |
| [TST-1](../../sprint1/v1/tests-and-design-rules.md#tst-1) 🟡 design rule test passed by breaking the rule | fixed | `test_every_way_to_require_is_found` passes; the folder is walked with `os.walk`. Left over, judged too contrived for a finding: `--` inside a string hides a `require` later on the same line |
| [BLD-1](../../sprint1/v1/build-tool.md#bld-1) 🔵 unused `name` | unchanged Info | `BuildTool.lua` is not in the diff |
| [BLD-2](../../sprint1/v1/build-tool.md#bld-2) 🔵 two tools for `petclinic` | unchanged Info | `BuildTool.lua` is not in the diff; for Task 6 |

## New findings

| ID | Severity | Status | Problem |
|---|---|---|---|
| [ROOT-5](#root-5) | 🟡 Low | NEW | A Gradle project below a `pom.xml` gets the Maven folder |
| [ROOT-6](#root-6) | 🟡 Low | NEW | `$NAME` in a folder name is expanded when aggregators are looked for |
| [ROOT-7](#root-7) | 🟡 Low | NEW | A `pom.xml` which is not a regular file hangs the editor or exhausts its memory |
| [ROOT-8](#root-8) | 🟡 Low | NEW | The `<module>` pattern backtracks: a 2 KB `pom.xml` takes 24 s |
| [ROOT-9](#root-9) | 🔵 Info | NEW | Of two lists on one level, the alphabetically first wins |
| [ROOT-10](#root-10) | 🔵 Info | NEW | Six files of `so-main` start a second, nearly complete server |
| [TST-2](#tst-2) | 🟡 Low | NEW | No hostile-name test for the root rule |
| [TST-3](#tst-3) | 🟡 Low | NEW | The plan's test table names a test which no longer exists |

<a id="root-5"></a>
### ROOT-5: Gradle below a POM

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic
- **Status:** NEW
- **Location:** [ProjectRoot.lua:84](../../../lua/plugins/java/ProjectRoot.lua)

**Evidence.** Temporary test: `o/.git`, `o/pom.xml` without modules, `o/g/settings.gradle`, `o/g/app/build.gradle`, a file in `o/g/app/src`. Root: `o`. Without `o/pom.xml`: `o/g`.

**Problem.** The design says "Gradle: the outermost folder holding `settings.gradle*` or `build.gradle*`". The outward search uses all of `build_files`, which also holds `pom.xml`.

**Impact.** jdtls would load the outer Maven project, not the Gradle one. The only Gradle files in the user's Java folder are `petclinic`'s, which has its own `pom.xml` and none above.

**Recommendation.** Search outward for the Gradle names only, with a test for this layout.

<a id="root-6"></a>
### ROOT-6: `$NAME` in a folder name

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 7 External integration, 10 Language idioms
- **Status:** NEW
- **Location:** [MavenModules.lua:68](../../../lua/plugins/java/MavenModules.lua)

**Evidence.** Temporary test with the project folder named `$HOME`, `a$USER` and `x$PATH.y`, its aggregator in the subfolder `setup` and a module `app`: the root was `app` each time, not `setup`. `vim.fs.dir` expands variables unless `plain` is set (`runtime/lua/vim/fs.lua`); on a folder named `$HOME` it lists nothing by default and `child` with `{ plain = true }`. The other 75 of 78 cases of the same test were either right or are XML entity cases (a name with `&` or `<` is written `&amp;`, `&lt;` in a POM and is not decoded) or a trailing space, which Maven trims too. No hostile name ran anything.

**Problem.** The folder which is listed is not the folder which was asked for, against the rule that names are taken as they are.

**Impact.** A wrong root for such a folder. Nothing is run or written.

**Recommendation.** `vim.fs.dir(folder, { plain = true })`.

<a id="root-7"></a>
### ROOT-7: a `pom.xml` which is not a file

- **Severity:** 🟡 Low
- **Categories:** 3 Security, 6 Error handling and resources
- **Status:** NEW
- **Location:** [MavenModules.lua:27-48](../../../lua/plugins/java/MavenModules.lua)

**Evidence.** Temporary tests, with a symlink in a neighbouring folder of the module. `other/pom.xml -> /dev/zero`, the process limited to 3 GB: `find` raised `not enough memory`. `other/pom.xml -> ../pipe` (a FIFO): `find` did not return within 10 s.

**Problem.** `fs_stat` follows the link and only its existence is checked; `io.open` and `read("*a")` take whatever is there, with no size limit.

**Impact.** A downloaded repository can hold the first link. Opening one of its Java files would freeze the editor and take memory until it fails. The file need not be in the project: every folder right below a POM folder is read.

**Recommendation.** Return an empty list unless `stat.type == "file"` and the size is below a limit (some MB; the largest POM of `so-main` is 48 KB). Add the `/dev/zero` link as a test.

<a id="root-8"></a>
### ROOT-8: backtracking pattern

- **Severity:** 🟡 Low
- **Categories:** 3 Security, 8 Performance
- **Status:** NEW
- **Location:** [MavenModules.lua:48-51](../../../lua/plugins/java/MavenModules.lua)

**Evidence.** Measured in the sandbox, `<module>` without its end followed by spaces: 508 bytes 0.3 s, 1008 bytes 4.2 s, 2008 bytes 24 s. Repeated `<!--` without an end, which the comment pattern takes: 20 KB 1.4 s, 40 KB 5.7 s. A valid list of 5000 modules (95 KB): 47 ms.

**Problem.** `<module>%s*(.-)%s*</module>` has three quantifiers over the same characters.

**Impact.** A crafted POM freezes the editor. A normal or half-typed POM does not.

**Recommendation.** `<module>([^<]*)</module>` and `vim.trim` on the capture. The size limit of [ROOT-7](#root-7) bounds the comment case.

<a id="root-9"></a>
### ROOT-9: two lists on one level

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic
- **Status:** NEW
- **Location:** [MavenModules.lua:89-99](../../../lua/plugins/java/MavenModules.lua)

**Evidence.** Synthetic: `ci` lists `../core`, `setup` lists `..`, `../core` and `../web`. `core` resolves to `ci`, `web` to `setup`. On the real folders, 2 of 442 POM folders are listed twice on one level (`installerscriptgen`, `kickstartgen`), and both chains end at `common/build` whichever wins.

**Problem.** The rule says the list nearest the top wins and is silent about two on one level; the name decides.

**Impact.** Such a layout would split into two servers. No real root changes.

**Recommendation.** Leave it, or prefer the longer list if it shows up.

<a id="root-10"></a>
### ROOT-10: a second server for six files

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow, 8 Performance
- **Status:** NEW
- **Location:** [MavenModules.lua:111-118](../../../lua/plugins/java/MavenModules.lua)

**Evidence.** The files of `common/config/configgen`, `common/image-builder/installerscriptgen` and `kickstartgen` resolve to `so-main/common/build`, whose lists are all inside profiles. A jdtls probe on a synthetic copy imported the modules of an active and of an inactive profile, and reported the type errors, so these files are analysed. Counted from the real POMs with all profiles: `common/build` reaches 355 POM folders, `soworkspacesetup` 322, 313 of them in both.

**Problem.** It follows from the approved rule: `common/build` is the build which takes these modules in.

**Impact.** Opening one of the six files would start a second server which imports most of `so-main` again, with up to 4 GB heap and a long first import. Not measured on the real folder.

**Recommendation.** Tell the user. If it hurts, an override for these folders in `Container` would do.

<a id="tst-2"></a>
### TST-2: no hostile-name test for the root rule

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_project.py:27-150](../../../tests/test_java_project.py)

**Evidence.** The file imports nothing from `hostile.py`, and only the `Workspace` test uses an odd name. The design's "Checks" asks for hostile folder names among the root rule tests, and `tests/README.md` says a new route walks every shape.

**Problem.** Reading folder names and POM contents is a new route without that walk.

**Impact.** [ROOT-6](#root-6) passed the suite.

**Recommendation.** A test which walks `SHAPES` (and `$HOME`) as project, module and aggregator folder.

<a id="tst-3"></a>
### TST-3: stale test table in the plan

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [2026-12-27-java-dev.md:127](../../../docs/superpowers/plans/2026-12-27-java-dev.md)

**Evidence.** The table of Task 1 names `test_nested_modules_give_the_top`, renamed to `test_listed_modules_give_the_top` by the fix, and lists none of the other tests the fix added. Step 5 names three classes; there are four.

**Problem.** The plan's done check ("lists every test named in the task as `PASS`") cannot be met as written.

**Impact.** Bookkeeping only; the behaviour section was updated.

**Recommendation.** Update the table and Step 5.

## Experiments Run

All temporary, since deleted, including the files which an earlier, interrupted attempt at this review had left in `tests/`.

| Experiment | Result |
|---|---|
| The 8 root tests of the fix, with the `ProjectRoot` of `d2a1396` loaded instead | 6 fail, as they should; `test_shared_outer_git_is_not_the_root` and `test_listed_modules_give_the_top` pass with both |
| jdtls 1.64.0 in a copy of the sandbox, roots taken from the classes: `so-main`, `Core_Java` and Eclipse shapes | Each file is in the imported project and its type error is reported; profile modules are imported |
| Old and new root of every Java folder, compared by the module tree of each root | No module lost; figures above |
| Lists which name each other, two lists on one level, real folders with either | No real cycle; 2 ties (ROOT-9). A synthetic cycle gives two roots, but Maven rejects such a layout |
| 78 hostile and odd names as project, module and aggregator folder | ROOT-6; no marker written |
| Linked, endless and crafted POMs, with timing | ROOT-7, ROOT-8 |
| Gradle below a POM | ROOT-5 |

## Review Limitations

- The real `so-main` was not imported by jdtls: no network, and only the roots and POMs were looked at. Its repositories and build steps may add problems. The memory and time of the second server of ROOT-10 are not measured.
- The jdtls probes used small synthetic projects and sent no init options; `nvim-jdtls` is not installed yet.
- "No worse root" compares module trees read by a second small implementation of the same list rule. It does not prove that jdtls imports every tree without errors.
- Roots were computed for folders which hold `.java` files, skipping `target/`.
- No editor ever called `find` on a buffer: that comes with Task 3.
- Windows was not considered.
- The plan was not changed, so it does not link to this report yet. The line for Task 1: `**Review:** [Sprint 1 v2](../../../review-project/sprint1/v2/README.md)`.
