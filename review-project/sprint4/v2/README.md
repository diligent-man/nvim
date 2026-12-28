# Review v2: re-verification of v1

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; nvim-jdtls (pin `6e9d953f`) on jdtls 1.64.0; tests in Python 3.14 driving a real editor inside `bwrap` |
| Scope | [EDT-1](../v1/editing-keys.md#edt-1), [EDT-2](../v1/editing-keys.md#edt-2), [EDT-3](../v1/editing-keys.md#edt-3), [JDT-7](../v1/library-classes.md#jdt-7), [TST-7](../v1/tests-and-design-rules.md#tst-7) and the fix diff `45550d1^..45550d1` |
| Code reviewed | A `git archive` of `45550d1`. The working tree holds unfinished Task 5 work; line numbers are those of `45550d1` |
| Test baseline | The three Java test files on that copy, run once: **69 passed, 1 failed**, 587 s. `test_java_server`: 26 passed, 1 failed; `test_java_project`: 37; `test_hostile_java`: passed in all three shards. The rest of the suite was not run |
| Verification | Temporary tests in the sandbox (real jdtls, stand-ins) and five mutants, all in temporary copies |
| Open findings | 🔴 0 · 🟠 0 · 🟡 3 · 🔵 16 (13 of them carried from earlier sprints) |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `CONFIRMED`, `unchanged Info`.

**The failing test** is `test_java_server::test_first_java_file_asks_for_no_key`. It assumes that the Mason packages `java-debug-adapter` and `java-test` are missing, and they were installed after v1. Known, and fixed in the Task 5 work, so it is no finding. The real server of this review loaded their bundles.

## Overall Verdict

**No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

The five findings in scope are fixed. The new formatting code brings two Low findings:

- [EDT-6](#edt-6) 🟡: a `V` selection which ends on an empty line also formats the line after it.
- [EDT-7](#edt-7) 🟡: a second `gbf`, or `:w`, during a slow first format ends in `the file changed meanwhile`, although the user changed no text.

Left open on purpose: [JDT-6](../v1/library-classes.md#jdt-6) 🟡 (the jump error), [EDT-4](../v1/editing-keys.md#edt-4), [EDT-5](../v1/editing-keys.md#edt-5) and [JDT-8](../v1/library-classes.md#jdt-8) 🔵.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Editing keys | 0 | 0 | 2 | 2 | [v1](../v1/editing-keys.md), new below |
| Library classes | 0 | 0 | 1 | 1 | [v1](../v1/library-classes.md) |
| Tests and design rules | 0 | 0 | 0 | 0 | [v1](../v1/tests-and-design-rules.md) |
| Carried from earlier sprints, not probed | 0 | 0 | 0 | 13 | [Sprint 3 v3](../../sprint3/v3/README.md#findings-by-feature) |
| **Total** | **0** | **0** | **3** | **16** | |

**Carried Info:** JDT-3, JDT-5, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2.

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Editing keys | Library classes | Tests and rules |
|---|---|---|---|
| 1 Business logic | ⚠️ | ✅ | n/a |
| 2 End-to-end flow | ⚠️ | ⚠️ | n/a |
| 4 Transactions and data | ⚠️ | ✅ | n/a |
| 5 Concurrency and idempotency | ⚠️ | ✅ | n/a |
| 6 Error handling and resources | ⚠️ | ⚠️ | n/a |
| 7 External integration | ⚠️ | ⚠️ | n/a |
| 8 Performance | ✅ | ✅ | n/a |
| 9 Design | ✅ | ✅ | ✅ |
| 11 Testing | ⚠️ | ✅ | ✅ |

## Remediation Priorities

None is required to finish the sprint. If fixed now: [EDT-6](#edt-6) (one line), then [EDT-7](#edt-7).

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [EDT-1](../v1/editing-keys.md#edt-1) 🟠 the first format times out | **fixed** | Real server, a loaded machine: `gbf` right after ready, the cursor moves at once, the file is formatted 11.7 s later, past the old limit. Text typed meanwhile stays whole and the format is dropped with a message. `test_format_only_on_request` passed in the run above |
| [EDT-2](../v1/editing-keys.md#edt-2) 🟡 a block formats the file | **fixed** | Real server: a block on lines 2 to 4, also narrow, backwards and with `$`, changes `one()` only, and the selection is left. Mutant without the block case fails a test |
| [EDT-3](../v1/editing-keys.md#edt-3) 🟡 internal types in imports | **fixed** | Real server: `java.util.List` is imported without a question, `Date` offers `java.sql.Date` and `java.util.Date` only. A file which imports `java.awt.List` and `sun.misc.Unsafe` itself keeps both. Mutant without the list fails `test_organize_imports` |
| [JDT-7](../v1/library-classes.md#jdt-7) 🟡 a deleted buffer comes back | **fixed** | The test now deletes a buffer before the answer; the mutant with `nvim_buf_is_valid` fails it. Stand-in only |
| [TST-7](../v1/tests-and-design-rules.md#tst-7) 🟡 keys without a test | **fixed** | The mutant of v1 (reload does nothing, two extractions swapped) now fails `test_editor_calls_the_right_action`. A mutant without the check of the changed text fails too |
| [JDT-6](../v1/library-classes.md#jdt-6) 🟡 jump into a late class | CONFIRMED, left open on purpose | Not probed again; the fix does not change the wait |
| EDT-4, EDT-5, JDT-8 🔵 | unchanged Info | Not probed again |
| The 13 carried Info findings | unchanged Info | Not in scope |

The two Java classes still follow the design rules: `Editor` gets `clients` and `notify` passed to `new`, and `Container` wires them.

## New findings

<a id="edt-6"></a>
### EDT-6: a selection ending on an empty line reaches the next line

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 2 End-to-end flow, 11 Testing
- **Status:** NEW (comes with the fix of EDT-2; `V` was right before)
- **Location:** [Editor.lua:48-53](../../../lua/plugins/java/Editor.lua), [test_java_server.py:384](../../../tests/test_java_server.py)

**Evidence.** Lines `  int a;`, an empty line, `  int b;`. `V` on the first, `j`, `gbf`, with the real server:

| | range sent | `int b;` |
|---|---|---|
| `dd9d81a` | ends at `(2,0)`, on the empty line (by Neovim's source) | unchanged |
| `45550d1` | `(1,0)-(3,0)`, the start of the line after the empty one | **indented, although not selected** |

The range was read from the request with a stand-in. A block which ends on an empty line sends the same.

**Problem.** For an empty last line the end column is `math.max(#last - 1, 0) = 0`. `make_given_range_params` takes the column as part of an inclusive selection and moves the end past it, which on an empty line is the next line. With `selection=exclusive` the end column has the opposite fault: it leaves out the last character.

**Impact.** One line which the user did not select changes. `V}` and `Vap` end on an empty line. `u` restores it.

**Recommendation.** For `V` and blocks, build the LSP range directly, from `(first line, 0)` to `(last line, length of that line in the server's encoding)`, without going through the marks' rules. Add the empty line to `test_editor_formats_what_was_selected`. Not tried.

<a id="edt-7"></a>
### EDT-7: "the file changed meanwhile" when the user changed nothing

- **Severity:** 🟡 Low
- **Categories:** 4 Transactions and data, 5 Concurrency and idempotency, 6 Error handling and resources, 7 External integration
- **Status:** NEW (comes with the fix of EDT-1)
- **Location:** [Editor.lua:71-84](../../../lua/plugins/java/Editor.lua)

**Evidence.** Real server, right after ready:

| Keys | Result |
|---|---|
| `gbf`, 2 s later `gbf` again | the file is formatted, and `[java] not formatted: the file changed meanwhile` |
| type a line, `gbf`, `:w` | **not formatted**, the same message |

In a plain buffer, `:write` of a modified buffer raises `changedtick` by one with the same lines (4, then 5).

**Problem.** Nothing shows that a format is under way, so a second press is likely; its answer then finds the text which the first one changed. And `changedtick` also counts a save, which leaves the text as it was.

**Impact.** A warning which contradicts what the user sees. After `:w` the file stays unformatted and the reason given is wrong. Pressing `gbf` again works. Only while the server is slow, which is in its first seconds.

**Recommendation.** Keep one request per buffer: a newer `gbf` cancels or silences the older one. Compare the lines, or a counter fed by `on_lines`, instead of `changedtick`. A short `formatting` message when the answer does not come at once would stop the second press. Not tried.

## Experiments Run

All temporary, in copies under `/tmp`, since deleted.

| Experiment | Result |
|---|---|
| Real server: first format; pressed twice, typed, saved meanwhile | EDT-1 fixed, EDT-7 |
| `gbf` on blocks, `V` and `v` selections: backwards, `$`, empty lines, last line, multibyte text, `selection=exclusive`; no error in any | EDT-2 fixed, EDT-6 |
| The same empty-line case on `dd9d81a` | EDT-6 is new |
| Organize imports: ambiguous names, explicit imports of filtered types | EDT-3 fixed |
| 5 mutants: the one of v1, no check of changed text, no block case, `is_valid`, no `filteredTypes` | all 5 fail a test |

## Review Limitations

- As asked, only the findings in scope and the new formatting code were probed, and only the Java test files were run.
- The machine was heavily loaded (load 24 to 42 during parts of the run), so 11.7 s is not what a first format usually takes.
- JDT-7 was checked with a stand-in server only.
- The server's error answer to a format was produced with a stand-in only.
- No Maven, Gradle or Swing project was used. Completion with the new type filter was not tried.
- The plan was not changed, as asked. The line for Task 4: `**Review:** [Sprint 4 v2](../../../review-project/sprint4/v2/README.md) (0 High, 0 Medium open)`.
