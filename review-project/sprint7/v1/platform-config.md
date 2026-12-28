# Platform, config and deployment (Sprint 7 review v1)

[Back to the README](README.md)

## Overview

**Scope.** The `vscode-spring-boot-tools` entry in [`servers.lua`](../../../lua/plugins/mason_lspconfig/utils/servers.lua), the `spring-boot.nvim` pin in [`lazy-lock.json`](../../../lazy-lock.json) and [`init.lua`](../../../lua/plugins/java/init.lua), and the new line rule in [`Preflight.lua`](../../../lua/plugins/java/Preflight.lua).

**Checked.** The installed plugin is at `9880be4`, the pin of both files. The package is found and its jars are in the jdtls bundles. The line for three missing packages fits 80 columns ([`test_java_server.py`](../../../tests/test_java_server.py), passing). The README names the package.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [PRE-2](#pre-2) | 🟡 Low | NEW | Without the Spring package the first Java file waits for a key, and a `.yml` gets no install hint |

---

<a id="pre-2"></a>
## PRE-2: two messages without the package

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 6 Error handling
- **Status:** NEW (the same symptom as [Sprint 3 PRE-1](../../sprint3/v1/preflight.md#pre-1), from a new source)
- **Location:** `spring-boot.nvim` `lua/spring_boot.lua`, `M.setup` ("Spring Boot LS is not installed"), called by [`init.lua:13-15`](../../../lua/plugins/java/init.lua); [`Preflight.lua:75-84`](../../../lua/plugins/java/Preflight.lua)

**Evidence.** Package folders hidden in the sandbox, 80 columns.

| First file | Messages | Waits for a key |
|---|---|---|
| `application.yml` | `Spring Boot LS is not installed. Run :checkhealth spring_boot` | no |
| `Application.java` | that, and `[java] run :MasonInstall vscode-spring-boot-tools@2.2.0` | yes |

**Problem.** The plugin warns by itself beside `Preflight`, whose rule is one line because "a second message waits for a key".

**Impact.** Only on a machine before Mason has installed the package.

**Recommendation** (not tried). Call `require("spring_boot").setup()` only when `SpringBundle:missing()` is empty, and let `Preflight` do the telling, also for a configuration file.
