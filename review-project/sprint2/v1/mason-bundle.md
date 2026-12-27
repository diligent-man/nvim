# Mason bundles

[Back to the README](README.md)

## Overview

- **Scope:** [MasonBundle.lua](../../../lua/plugins/java/MasonBundle.lua), new in `4e61eb6`.
- **Assumptions:** Task 3 builds one instance for `java-debug-adapter` (only `com.microsoft.java.debug.plugin.jar`) and one for `java-test` (`*.jar` without the runner jar and `jacocoagent.jar`).
- **Flow:** `ServerConfig` puts `jars()` of every provider into `init_options.bundles`; `Preflight` reports `missing()`.

**Checked and holding:**
- The exclude list is complete. The published `java-test@0.47.0` archive has 32 jars in `extension/server/`; its `javaExtensions` are exactly those without the two excluded ones. The `java-debug-adapter@0.59.0` archive has one jar.
- The implementer's ruling (a jar linked twice is listed once) is right. Mason's registry links `java-test` and `java-debug-adapter` as a whole folder, and adds the plugin again under a name without its version. The versioned name sorts first and is kept. `test_mason_bundle` fails without the step.
- No folder: `jars()` is empty and `missing()` names `package@version`.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [MAS-1](#mas-1) | 🟡 Low | NEW | A package folder without a jar is not reported as missing |

<a id="mas-1"></a>
### MAS-1: an empty package folder is not "missing"

- **Severity:** 🟡 Low
- **Categories:** 6 Error handling and resources, 7 External integration
- **Status:** NEW
- **Location:** [MasonBundle.lua:65-72](../../../lua/plugins/java/MasonBundle.lua)

**Evidence.** Temporary test with Mason's own `linker.unlink`, the step `:MasonUninstall` takes: it removes the links and leaves `share/java-test/` as an empty folder. Then `jars()` = 0 entries and `missing()` = 0 entries. With a link whose target is gone: the same.

**Problem.** `missing()` only asks whether the folder exists. The class says `missing()` is "empty when all is there".

**Impact.** After an uninstall, or an install which failed half way, `Preflight` says nothing and debugging or tests do not work. The design says "A missing part gives one notification naming it and the fix".

**Recommendation.** Report the package when `jars()` is empty, with a test for an empty folder. The plan's Task 2 text says "when the folder is absent", so change that line too.
