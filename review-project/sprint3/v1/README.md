# Review v1: nvim Sprint 3 (Task 3)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls on jdtls 1.64.0 (Java 25); tests in Python 3.14.4 driving a real editor inside `bwrap` 0.12.0 |
| Scope | `a32ce12..e51fcbb`: `37287b1` (fixes of the Low findings of [Sprint 2 v1](../../sprint2/v1/README.md)) and `e51fcbb` (Task 3: jdtls started by nvim-jdtls) |
| Test baseline | Full suite: 466 passed, 2 failed, 524 s. `test_java_server`: 9 passed; `test_java_project`: 34 passed; `test_hostile_java`: passed in all three shards |
| Verification | Temporary tests in the sandbox with the real jdtls and with a stand-in; mutation runs in copies of the repository |
| Open findings | 🔴 1 · 🟠 3 · 🟡 3 · 🔵 12 (8 of them carried) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `unchanged Info`.

**The two failing tests:**
- `test_telescope::test_searches_without_ripgrep_say_so`, as in Sprints 1 and 2: this machine has `/usr/bin/rg`.
- `test_completion::test_cr_accepts_the_selected_item` failed once in the full run and passed when its file ran alone (14 passed). The range does not touch it. It may be load from the new tests which run real servers; that was not shown.

## Overall Verdict

**Not ready to finish: 1 High and 3 Medium findings are open.** The main path works well with the real server: one client per project, Lombok without false errors, definition into the JDK, no metadata files, odd folder names, the old keys. The gaps are around it:

1. [CFG-1](platform-config.md#cfg-1) 🔴: `:LspRestart` swaps in nvim-lspconfig's jdtls, which runs code from a status message and writes `.project`, `.classpath` and `.settings` into the project. **Do not use `:LspRestart` with a Java server running until this is fixed.**
2. [JDT-2](server-start.md#jdt-2) 🟠: opening a path which does not exist creates the file and its folders, also when a session restores a deleted file.
3. [JDT-1](server-start.md#jdt-1) 🟠: with two projects open, a dependency's class opens empty.
4. [SRV-1](server-config.md#srv-1) 🟠: a second editor runs a second server on the same workspace; the plan expected it to quit with a message. **This contradicts the plan, so ask the user.**

Also for the user now: the first Java file of a session stops at a hit-enter prompt until the two debug packages are installed ([PRE-1](preflight.md#pre-1)).

**Sprint state:** the rule of "Finishing a Task" (no open High or Medium) is **not** met.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Report |
|---|---|---|---|---|---|
| Platform, config and deployment | 1 | 0 | 0 | 1 | [platform-config.md](platform-config.md) |
| Starting and attaching | 0 | 2 | 0 | 1 | [server-start.md](server-start.md) |
| Server config and life cycle | 0 | 1 | 0 | 2 | [server-config.md](server-config.md) |
| Missing-part reports | 0 | 0 | 1 | 0 | [preflight.md](preflight.md) |
| Tests and design rules | 0 | 0 | 2 | 0 | [tests-and-design-rules.md](tests-and-design-rules.md) |
| Fixes of Sprint 2 | 0 | 0 | 0 | 0 | [sprint2-fixes.md](sprint2-fixes.md) |
| Carried: Lombok, JDK catalog | 0 | 0 | 0 | 3 | [LOM-3](../../sprint2/v1/lombok.md#lom-3), [LOM-4](../../sprint2/v1/lombok.md#lom-4), [JDK-1](../../sprint2/v1/jdk-catalog.md#jdk-1) |
| Carried: project location | 0 | 0 | 0 | 3 | [ROOT-4](../../sprint1/v1/project-location.md#root-4), [ROOT-9](../../sprint1/v2/README.md#root-9), [ROOT-10](../../sprint1/v2/README.md#root-10) |
| Carried: build tools | 0 | 0 | 0 | 2 | [BLD-1](../../sprint1/v1/build-tool.md#bld-1), [BLD-2](../../sprint1/v1/build-tool.md#bld-2) |
| **Total** | **1** | **3** | **3** | **12** | |

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable.

| Category | Platform and config | Start and attach | Config and life cycle | Missing parts | Tests and rules | Sprint 2 fixes |
|---|---|---|---|---|---|---|
| 1 Business logic | ✅ | ⚠️ | ✅ | ✅ | n/a | ✅ |
| 2 End-to-end flow | ❌ | ⚠️ | ⚠️ | ⚠️ | n/a | ✅ |
| 3 Security | ❌ | ✅ | ✅ | n/a | n/a | ✅ |
| 4 Transactions and data | n/a | ⚠️ | ✅ | n/a | n/a | ✅ |
| 5 Concurrency and idempotency | n/a | ✅ | ⚠️ | ✅ | n/a | ✅ |
| 6 Error handling and resources | ✅ | ⚠️ | ✅ | ✅ | n/a | ✅ |
| 7 External integration | ❌ | ⚠️ | ⚠️ | ✅ | n/a | ✅ |
| 8 Performance | n/a | ✅ | ⚠️ | ✅ | n/a | n/a |
| 9 Design | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| 10 Language idioms | ✅ | ✅ | ✅ | ✅ | n/a | ✅ |
| 11 Testing | ⚠️ | ⚠️ | ⚠️ | ✅ | ⚠️ | ✅ |
| 12 Operations and build | ❌ | ✅ | ✅ | ⚠️ | n/a | n/a |

## Remediation Priorities

1. [CFG-1](platform-config.md#cfg-1): hand `vim.lsp.enable("jdtls")` over to `JdtServer`, with a safe status handler; test `:LspRestart`.
2. [JDT-2](server-start.md#jdt-2): start only after the first write of a new file.
3. [JDT-1](server-start.md#jdt-1): choose the client of a `jdt://` buffer ourselves.
4. [SRV-1](server-config.md#srv-1): ask the user which of the three ways.
5. With these: [TST-5](tests-and-design-rules.md#tst-5), then [DES-1](tests-and-design-rules.md#des-1) and [PRE-1](preflight.md#pre-1).

## Comparison with Sprint 2 v1

| Finding | Result | Checked by |
|---|---|---|
| MAS-1 🟡 | fixed | [sprint2-fixes.md](sprint2-fixes.md): the old class fails its test |
| LOM-1 🟡 | fixed | The same, two tests |
| LOM-2 🔵 | fixed | The same, one test |
| TST-4 🟡 | fixed | Three mutants, each caught |
| LOM-3 🔵 | unchanged Info | Read: the `.part` name is as before |
| LOM-4 🔵 | unchanged Info | Read. It is now live: the jar is the server's `-javaagent` |
| JDK-1 🔵 | unchanged Info | `JdkCatalog.lua` is not in the diff |
| ROOT-4, ROOT-9 🔵 | unchanged Info | `ProjectRoot.lua` and `MavenModules.lua` are not in the diff |
| ROOT-10 🔵 | unchanged Info | The same. It now costs a real second server |
| BLD-1, BLD-2 🔵 | unchanged Info | `BuildTool.lua` is not in the diff |

New: CFG-1 (High); JDT-1, JDT-2, SRV-1 (Medium); PRE-1, DES-1, TST-5 (Low); CFG-2, JDT-3, SRV-2, SRV-3 (Info). Nothing upgraded or refuted.

## Experiments Run

All temporary, since deleted.

| Experiment | Result |
|---|---|
| `:LspRestart` with the real server | CFG-1 |
| The same with `root_dir` handing over to `JdtServer` | Our server restarts, no metadata files |
| A second editor; quit and reopen at once; edits in both | SRV-1; no damage seen |
| `:LspStop` during the import and after it, forced stop | No false message |
| New file: missing folders, session restore, read-only place, `-R` | JDT-2 |
| New file in every hostile folder | Nothing ran |
| Dependency class with one and two projects, four buffer orders, a trace | JDT-1 |
| `jdt://` buffer restored from a session | JDT-3 |
| Startup screen with the add-ons missing | PRE-1 |
| Rename, organize imports, format, `:JdtRestart` | Work; SRV-2 |
| Odd folder name with the real server | Works |
| 4 mutants of the Sprint 2 fixes, 5 of Task 3 | All 4 caught; all 5 survive (TST-5) |

## Review Limitations

- The Mason packages `java-debug-adapter` and `java-test` are not installed, so the real server was started with **no bundles**.
- No network: no dependency was downloaded by a Maven import, and no Gradle project was imported. Whether an import of the user's real projects writes anything else into them was not seen.
- No real project was opened or copied, so the implementer's smoke test (0 errors once the source folder is corrected) was not rechecked. Six POMs, not four, declare `<sourceDirectory>src/main</sourceDirectory>` (`Core_Java`, `Lib_learning`, `DE_Learning`, `Cybersoft/CRM_project`, `Cybersoft/servlet`, `Web_dev/Core_servlet_JSP`). `Lib_learning` is one of the hand checks of Task 8.
- Damage from two servers on one workspace was tried in one short round only.
- `:LspStart jdtls` was read, not run. The fixes recommended for JDT-1, JDT-2 and PRE-1 were not tried.
- Later tasks (Java keys, run, test, debug, goals, Spring Boot, main README) are not built and were not reviewed. Windows was not considered.
- The plan was not changed, so it does not link to this report yet. The line for Task 3: `**Review:** [Sprint 3 v1](../../../review-project/sprint3/v1/README.md)`.
