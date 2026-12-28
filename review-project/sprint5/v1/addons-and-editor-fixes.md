[Back to the README](README.md)

# Add-ons of jdtls, and the fixes in Editor.lua

No new finding. EDT-6 and EDT-7 are fixed.

## Overview

**Scope.** The command lists in [Container.lua](../../../lua/plugins/java/Container.lua), `commands()` in [MasonBundle.lua](../../../lua/plugins/java/MasonBundle.lua), `announce_commands` in [ServerConfig.lua](../../../lua/plugins/java/ServerConfig.lua), `check` in [Readiness.lua](../../../lua/plugins/java/Readiness.lua), the two Mason entries in [servers.lua](../../../lua/plugins/mason_lspconfig/utils/servers.lua), the plugin specs and `lazy-lock.json`, the which-key group, and [Editor.lua](../../../lua/plugins/java/Editor.lua). Line numbers are those of `ec437ce`.

## What was checked

| Check | Result |
|---|---|
| The 29 listed command ids against `plugin.xml` of the installed jars | same: 18 of java-debug-adapter, 11 of java-test |
| `announce_commands` | before attach, keeps the server's own commands, adds none twice, works with no `executeCommandProvider`; covered by `test_config_takes_any_bundle_provider` |
| Package missing | `commands()` is empty, so nothing is announced |
| Installed plugins | nvim-dap `844fb68f`, nvim-dap-view `9006e21a`, as pinned and as in `lazy-lock.json` |
| Run, test and debug keys while importing | `jdtls is still starting` (`test_keys_while_starting`). `da` has no such check; the plan asks none |

The fault of a first answer without the add-ons' commands (1 of 3 starts, says the plan) was not reproduced; the workaround was checked by its test only. The list is written for the pinned versions: an upgrade of a package needs it checked again.

## EDT-6: fixed

[Sprint 4 v2](../../sprint4/v2/README.md#edt-6). Real server, lines `  int a;`, an empty line, `  int b;`:

| Selection | `int a;` | `int b;` |
|---|---|---|
| `V` from `int a;` down onto the empty line | formatted | untouched |
| a block over the same lines | formatted | untouched |
| `V}` | formatted | untouched |

## EDT-7: fixed

[Sprint 4 v2](../../sprint4/v2/README.md#edt-7). Real server, right after ready:

| Keys | Result |
|---|---|
| `gbf`, `gbf` | `[java] still formatting`, then formatted after 11.6 s; no "changed meanwhile" |
| add a line, `gbf`, `:w` | formatted after 7.7 s, no message |
