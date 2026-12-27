# Review v1: nvim Sprint 2 (Task 2)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | `f17282e..4e61eb6`: `6e86c7e` (fixes of the Low findings of [Sprint 1 v2](../../sprint1/v2/README.md)) and `4e61eb6` (Task 2: `JdkCatalog`, `Lombok`, `MasonBundle`) |
| Test baseline | Full suite: 448 passed, 1 failed, 486 s. `test_java_project`: 27 passed; `test_hostile_java`: passed in all three shards |
| Verification | Temporary probes and mutation runs in the sandbox; read-only probes of the real JDK folder and Maven repository; a real Lombok download; the listing of the two published Java extension archives |
| Open findings | 🔴 0 · 🟠 0 · 🟡 3 · 🔵 9 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `unchanged Info`.

**The one failing test** is `test_telescope::test_searches_without_ripgrep_say_so`, as in Sprint 1: this machine has `/usr/bin/rg`. The range touches neither Telescope nor that test.

## Overall Verdict

No High or Medium finding. The three classes do what the plan says on the real machine: four JDKs with 25 as default, Lombok 1.18.46, and jar rules which match the published packages. All six Low findings of Sprint 1 v2 are fixed, each shown by a test which fails without the fix.

What remains is small:
- [MAS-1](mason-bundle.md#mas-1): an uninstalled Mason package is not reported as missing.
- [LOM-1](lombok.md#lom-1): two failures of the download are not reported as such.
- [TST-4](tests-and-design-rules.md#tst-4): three behaviours of Task 2 have no test.

**For Task 3:** call `Lombok:download` once per editor ([LOM-2](lombok.md#lom-2)).

**Sprint state:** the rule of "Finishing a Task" (no open High or Medium) is met.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Report |
|---|---|---|---|---|---|
| Mason bundles | 0 | 0 | 1 | 0 | [mason-bundle.md](mason-bundle.md) |
| Lombok | 0 | 0 | 1 | 3 | [lombok.md](lombok.md) |
| JDK catalog | 0 | 0 | 0 | 1 | [jdk-catalog.md](jdk-catalog.md) |
| Project location | 0 | 0 | 0 | 3 | [project-location.md](project-location.md); carried [ROOT-4](../../sprint1/v1/project-location.md#root-4), [ROOT-9](../../sprint1/v2/README.md#root-9), [ROOT-10](../../sprint1/v2/README.md#root-10) |
| Build tools | 0 | 0 | 0 | 2 | carried [BLD-1](../../sprint1/v1/build-tool.md#bld-1), [BLD-2](../../sprint1/v1/build-tool.md#bld-2) |
| Tests and design rules | 0 | 0 | 1 | 0 | [tests-and-design-rules.md](tests-and-design-rules.md) |
| **Total** | **0** | **0** | **3** | **9** | |

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable. Project location covers only the fixes and the carried items.

| Category | Mason bundles | Lombok | JDK catalog | Project location | Build tools | Tests and rules |
|---|---|---|---|---|---|---|
| 1 Business logic | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ | n/a |
| 2 End-to-end flow | ✅ | ✅ | ✅ | ⚠️ | n/a | n/a |
| 3 Security | ✅ | ⚠️ | ✅ | ✅ | n/a | n/a |
| 4 Transactions and data | n/a | ✅ | n/a | n/a | n/a | n/a |
| 5 Concurrency and idempotency | n/a | ⚠️ | n/a | n/a | n/a | n/a |
| 6 Error handling and resources | ⚠️ | ⚠️ | ✅ | ✅ | n/a | n/a |
| 7 External integration | ⚠️ | ⚠️ | ✅ | ✅ | n/a | n/a |
| 8 Performance | ✅ | ✅ | ✅ | ⚠️ | n/a | n/a |
| 9 Design | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ✅ |
| 10 Language idioms | ✅ | ✅ | ✅ | ✅ | n/a | n/a |
| 11 Testing | ✅ | ⚠️ | ⚠️ | ✅ | n/a | ⚠️ |
| 12 Operations and build | ✅ | ✅ | ✅ | n/a | n/a | n/a |

## Remediation Priorities

None is required to finish the sprint. In this order, if fixed now:

1. [MAS-1](mason-bundle.md#mas-1): one condition and a test; change the plan's line with it.
2. [LOM-1](lombok.md#lom-1): guard `mkdir`, separate the two messages.
3. [TST-4](tests-and-design-rules.md#tst-4): three small test cases.
4. [LOM-4](lombok.md#lom-4): tell the user; no code change proposed.

## Comparison with Sprint 1 v2

| Finding | Result | Checked by |
|---|---|---|
| ROOT-5 🟡 | fixed | Mutation: `test_gradle_project_below_a_maven_one` fails |
| ROOT-6 🟡 | fixed | Mutation: `test_root_of_hostile_folders` fails |
| ROOT-7 🟡 | fixed | Mutation: both `pom.xml` tests fail |
| ROOT-8 🟡 | fixed | Mutation: `test_a_huge_or_crafted_pom_is_quick` times out; further 1 MB POMs measured |
| TST-2 🟡 | fixed | The walk catches ROOT-6 |
| TST-3 🟡 | fixed | Test names compared with the files |
| ROOT-4, ROOT-9, ROOT-10 🔵 | unchanged Info | Read; `holds` and `owner` are not changed in the range |
| BLD-1, BLD-2 🔵 | unchanged Info | `BuildTool.lua` is not in the diff |

New: MAS-1, LOM-1, TST-4 (Low); LOM-2, LOM-3, LOM-4, JDK-1 (Info). Nothing upgraded or refuted.

## Experiments Run

All temporary, since deleted.

| Experiment | Result |
|---|---|
| `JdkCatalog` and `Lombok.jar` on the real folders (`nvim --clean`, read only, outside the sandbox) | As expected |
| `Lombok.download` against Maven Central into a temporary folder (`nvim --clean`) | Jar kept, checksum right |
| Listing of `java-test@0.47.0` and `java-debug-adapter@0.59.0` from open-vsx.org | Exclude list complete |
| Mason's `linker.unlink` followed by `MasonBundle` | MAS-1 |
| Download: no `mkdir`, no `sha256sum`, twice at once, quit in between | LOM-1, LOM-2, LOM-3 |
| 1 MB POMs made to be slow | At most 448 ms |
| 11 mutants of the classes against the new tests | Root fixes all caught; TST-4 |

## Review Limitations

- No jdtls was started: whether it accepts the runtimes, the agent and the bundles is for Task 3.
- The Mason packages `java-debug-adapter` and `java-test` are not installed here. Their layout comes from the registry and the published archives, not from an install.
- JDK 6 and 7 names (JDK-1) and a foreign jar in `~/.m2` (LOM-4) were not tried.
- Windows was not considered (Mason copies there instead of linking, so the double listing would not be found).
- The test run of Step 2 of Task 2 ("the new tests fail") could not be observed afterwards.
- The plan was not changed, so it does not link to this report yet. The line for Task 2: `**Review:** [Sprint 2 v1](../../../review-project/sprint2/v1/README.md)`.
