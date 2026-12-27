# Project location: fixes of Sprint 1 review v2

[Back to the README](README.md)

## Overview

- **Scope:** commit `6e86c7e`: [MavenModules.lua](../../../lua/plugins/java/MavenModules.lua), [ProjectRoot.lua](../../../lua/plugins/java/ProjectRoot.lua) and their tests. These fixes had no review before.
- **Flow:** unchanged from [Sprint 1 v1](../../sprint1/v1/project-location.md).

**Checked:**

| Finding | What shows it |
|---|---|
| [ROOT-5](../../sprint1/v2/README.md#root-5) | With the old line put back, `test_gradle_project_below_a_maven_one` fails |
| [ROOT-6](../../sprint1/v2/README.md#root-6) | Without `plain = true`, `test_root_of_hostile_folders` fails on the folder `$HOME` |
| [ROOT-7](../../sprint1/v2/README.md#root-7) | Without the type and size check, both `pom.xml` tests fail (a FIFO hangs, a 2 MB file is read) |
| [ROOT-8](../../sprint1/v2/README.md#root-8) | With the old pattern, `test_a_huge_or_crafted_pom_is_quick` times out. Six further 1 MB POMs made to be slow: at most 448 ms (58000 modules), measured once, for comparison only |

- The new comment removal differs from the old pattern in one case: after a `<!--` without an end, nothing is read. Such a file is not valid XML.
- The limit of 1 MB is far above the real POMs (48 KB at most, as measured in Sprint 1).

## Findings Summary

No new finding. The carried Info items are in the [README](README.md#findings-by-feature).
