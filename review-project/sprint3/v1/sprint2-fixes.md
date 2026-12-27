# Fixes of Sprint 2 review v1

[Back to the README](README.md)

## Overview

- **Scope:** commit `37287b1`: [Lombok.lua](../../../lua/plugins/java/Lombok.lua), [MasonBundle.lua](../../../lua/plugins/java/MasonBundle.lua) and their tests in [test_java_project.py](../../../tests/test_java_project.py). Not reviewed before.
- **Flow:** unchanged from [Sprint 2 v1](../../sprint2/v1/README.md).

**Checked,** each by breaking the code in a copy of the repository and running `test_java_project.py`:

| Finding | Change in the copy | Tests which then fail |
|---|---|---|
| [MAS-1](../../sprint2/v1/mason-bundle.md#mas-1), [LOM-1](../../sprint2/v1/lombok.md#lom-1), [LOM-2](../../sprint2/v1/lombok.md#lom-2) | both classes of `a32ce12` | `..._without_its_jar_is_missing`, `..._cannot_be_made`, `..._without_sha256sum_names_it`, `..._second_download_waits_...` |
| [TST-4](../../sprint2/v1/tests-and-design-rules.md#tst-4) | no `1.x` branch in `major_of` | `test_java_8_as_its_release_file_says_it` |
| | downloaded jar before Maven's | `test_maven_jar_wins_over_the_downloaded_one` |
| | `spawn` without `pcall` | `test_download_without_curl_reports_it` and the `sha256sum` one |

All four are **fixed**. The `downloading` flag is cleared before `done` is called, so a callback which raises does not block a later download.

## Findings Summary

No new finding.
