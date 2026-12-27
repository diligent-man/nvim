# Review v1: Neovim config Sprint 1 (Task 1, where a project is)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | `e81536d..2a41043` on `java-dev`: `BuildTool.lua`, `ProjectRoot.lua`, `Workspace.lua`, `tests/test_java_project.py`, and the ticks in the plan |
| Test baseline | Full suite: 426 passed, 1 failed, 494 s. Sprint file alone: 8 passed, 0 failed, 22 s |
| Verification | Temporary tests in the sandbox, probes of jdtls 1.64.0 on synthetic projects, read-only look at `/mnt/DATA/Fast_Local/Source/Java` |
| Findings | 🔴 0 · 🟠 3 · 🟡 1 · 🔵 3 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW` for all, this is the first version.

**The one failing test** is `test_telescope::test_searches_without_ripgrep_say_so`: it asserts a `PATH` without `rg`, and this machine has `/usr/bin/rg`. The sprint touches neither Telescope nor that test.

## Overall Verdict

The three classes are small, do what Task 1 says, and follow the user's OOP and SOLID rules. Hostile folder names are handled: nothing ran, and every path came back exactly. The eight planned tests exist and pass.

The risk is in the **root rule itself**, as the design words it. On three layouts which are in the user's Java folder it gives a root which jdtls cannot analyse:
- [ROOT-1](project-location.md#root-1): `so-main` gets no Java project at all.
- [ROOT-2](project-location.md#root-2): the two libraries inside `Core_Java` are not on the classpath.
- [ROOT-3](project-location.md#root-3): `Cybersoft/java_core`, without a build file, shows false errors.

All three contradict the design goal while following the design rule, so **the user has to decide** before they are fixed (plan, "Finishing a Task"). The sprint is not finished while they are open.

**Task 1 done check, as far as it can be repeated:** the task's files and the plan are the only files of the commit; the tree was clean; the three classes declare `---@class` and return `{ Name = Name }`; all tests named in the task pass. "Step 2 was seen to fail" cannot be checked after the fact.

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Report |
|---|---|---|---|---|---|
| Project location (`ProjectRoot`, `Workspace`) | 0 | 3 | 0 | 1 | [project-location.md](project-location.md) |
| Build tools (`BuildTool`) | 0 | 0 | 0 | 2 | [build-tool.md](build-tool.md) |
| Tests and design rules | 0 | 0 | 1 | 0 | [tests-and-design-rules.md](tests-and-design-rules.md) |
| **Total** | **0** | **3** | **1** | **3** | |

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Project location | Build tools | Tests and rules |
|---|---|---|---|
| 1 Business logic | ⚠️ | ⚠️ | n/a |
| 2 End-to-end flow | ⚠️ | ✅ (caller comes in Task 6) | n/a |
| 3 Security | ✅ | ✅ | n/a |
| 4 Transactions and data | n/a | n/a | n/a |
| 5 Concurrency and idempotency | ✅ (same root, same folder) | n/a | n/a |
| 6 Error handling and resources | ✅ | ✅ | n/a |
| 7 External integration | ⚠️ | ✅ | n/a |
| 8 Performance | ⚠️ (ROOT-3) | ✅ | n/a |
| 9 Design | ⚠️ | ⚠️ | ⚠️ |
| 10 Language idioms | ✅ | ✅ | ✅ |
| 11 Testing | ✅ | ✅ | ⚠️ |
| 12 Operations and build | n/a | n/a | ✅ (runs under `tests/run.py`) |

## Remediation Priorities

1. **Ask the user about the root rule** ([ROOT-1](project-location.md#root-1), [ROOT-2](project-location.md#root-2), [ROOT-3](project-location.md#root-3)). A proposal which covers all three: an outer POM takes over only when its `<module>` list reaches the inner one; without a build file, the folder with `.classpath` or `.project`; and, for one server over all of `so-main`, an override to `so-main/soworkspacesetup`. Change the design and the plan with the decision, then fix with a failing test first. Do it before Task 3 builds on the rule.
2. [TST-1](tests-and-design-rules.md#tst-1): small, fix before Task 2 adds classes.
3. [ROOT-4](project-location.md#root-4), [BLD-1](build-tool.md#bld-1), [BLD-2](build-tool.md#bld-2): no change needed now; BLD-2 belongs to Task 6.

## Comparison with the previous version

None: this is the first version of Sprint 1, and there is no earlier sprint. No finding is carried. The earlier whole-project reviews in `misc/review-project/` were not re-checked, as this sprint changes no file they cover.

## Experiments Run

All temporary, since deleted; `git status` shows only this report folder.

| Experiment | Result |
|---|---|
| `tests/test_tmp_sprint1.py`: 21 hostile and odd folder names through the three classes | No marker written, no wrong path |
| Same file: empty, relative and root paths; a folder named like the wrapper; a root with a trailing slash | Recorded in the two feature files |
| Same file: POM layouts of `Core_Java` and `so-main` through `ProjectRoot` | Roots `Core` and `so` |
| Copy of `sandbox.sh` which also mounts jdtls and `~/.m2/repository`, and a small LSP client: eleven runs over roots and layouts | Outputs quoted under ROOT-1 to ROOT-3 |
| The predicate of the design rule test on two wiring lines | Not detected |

## Review Limitations

- The jdtls probes used synthetic projects with the same POM structure, not the real ones; `so-main` itself was not imported. Its external repositories and build steps may add further problems.
- `nvim-jdtls` is not installed yet, so the init options which the editor will really send are not known. The probes of ROOT-1 and ROOT-2 sent none.
- Not built in this sprint, and not reviewed: the other classes, the server, the keys, debugging, goals and Spring (Tasks 2 to 8). The Review Focus items of the plan all need the server and could not be checked.
- Windows was not considered (`BuildTool` runs the `sh` wrapper).
- The plan was not changed, so it does not link to this report yet. The line for Task 1: `**Review:** [Sprint 1 v1](../../../review-project/sprint1/v1/README.md)`.
