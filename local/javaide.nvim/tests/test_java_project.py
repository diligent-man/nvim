"""Java: the classes which know where a project is and what the server needs (local/javaide.nvim/lua/javaide).

No server is started here; each class is built in the editor with what the test gives it.
"""
import os
import time
import re

from java_helpers import java_project, starting_jdtls
from drive import REPO, Nvim, read, workdir, write

# What Container.lua gives ProjectRoot: the build files of the Maven and the Gradle BuildTool
BUILD_FILES = '{ "pom.xml", "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" }'


def tree(files: tuple, git: tuple = (), poms: dict = {}) -> str:
    """A folder with these (empty) files, a repository in each folder of git, and in each folder of poms a pom.xml
    which lists these modules."""
    folder = workdir("java-tree")
    for path in files:
        write(os.path.join(folder, path), "")
    for path in git:
        write(os.path.join(folder, path, ".git", "HEAD"), "ref: refs/heads/main\n")
    for path, modules in poms.items():
        listed = "".join(f"        <module>{module}</module>\n" for module in modules)
        write(os.path.join(folder, path, "pom.xml"), f"<project>\n    <modules>\n{listed}    </modules>\n</project>\n")
    return folder


def run(code: str):
    """Run a Lua chunk in an editor with the config."""
    with Nvim(cwd=workdir("java-run"), settle=2) as nvim:
        return nvim.lua(code)


def root_of(folder: str, file: str) -> str:
    """The project root of a file of a tree, relative to the tree."""
    found = run(f"""
        local ProjectRoot = require("javaide.project.ProjectRoot").ProjectRoot
        local MavenModules = require("javaide.project.MavenModules").MavenModules
        local project_root = ProjectRoot.new({{ build_files = {BUILD_FILES}, modules = MavenModules.new() }})
        return project_root:find([==[{os.path.join(folder, file)}]==])
    """)
    return os.path.relpath(found, folder)


# Project root ---------------------------------------------------------------------------------------------------------
def test_shared_outer_git_is_not_the_root():
    folder = tree(("J/a/src/A.java",), git=("J",), poms={"J/a": []})

    assert root_of(folder, "J/a/src/A.java") == "J/a"


def test_listed_modules_give_the_top():
    # a module can be named by its folder or by its pom file
    folder = tree(("p/m/n/src/A.java",), git=("p",), poms={"p": ["m/pom.xml"], "p/m": ["n"], "p/m/n": []})

    assert root_of(folder, "p/m/n/src/A.java") == "p"


def test_a_project_no_pom_lists_is_its_own_root():
    # an outer pom which is a program of its own: its module list is commented out
    folder = tree(("core/lib/src/A.java",), git=("core",), poms={"core/lib": []})
    write(os.path.join(folder, "core", "pom.xml"), "<project>\n<!--\n<modules><module>lib</module></modules>\n-->\n</project>\n")

    assert root_of(folder, "core/lib/src/A.java") == "core/lib"


def test_aggregator_in_a_subfolder():
    folder = tree(
        ("so/business/app/src/A.java",),
        git=("so",),
        poms={"so": [], "so/setup": ["..", "../business"], "so/business": ["app"], "so/business/app": []},
    )

    assert root_of(folder, "so/business/app/src/A.java") == "so/setup"


def test_the_outer_of_two_aggregators_wins():
    # a second list deeper down, which takes its own parent in, must not split the project in two
    folder = tree(
        ("so/common/api/src/A.java", "so/other/src/B.java"),
        git=("so",),
        poms={
            "so": [], "so/setup": ["..", "../common", "../other"], "so/common": ["api"], "so/common/api": [],
            "so/common/build": [".."], "so/other": [],
        },
    )

    assert root_of(folder, "so/common/api/src/A.java") == "so/setup"
    assert root_of(folder, "so/other/src/B.java") == "so/setup"


def test_a_list_next_to_the_module_in_a_folder_without_a_pom():
    folder = tree(
        ("so/sub/business/x/src/A.java",),
        git=("so",),
        poms={
            "so": [], "so/setup": ["..", "../sub/common"], "so/sub/common": ["../business"],
            "so/sub/business": ["x"], "so/sub/business/x": [],
        },
    )

    assert root_of(folder, "so/sub/business/x/src/A.java") == "so/setup"


def test_a_changed_module_list_is_read_again():
    folder = tree(("p/m/src/A.java",), git=("p",), poms={"p": ["m"], "p/m": []})

    roots = run(f"""
        local ProjectRoot = require("javaide.project.ProjectRoot").ProjectRoot
        local MavenModules = require("javaide.project.MavenModules").MavenModules
        local project_root = ProjectRoot.new({{ build_files = {BUILD_FILES}, modules = MavenModules.new() }})
        local file = [==[{folder}/p/m/src/A.java]==]
        local before = project_root:find(file)
        vim.fn.writefile({{ "<project></project>" }}, [==[{folder}/p/pom.xml]==])
        return {{ before, project_root:find(file) }}
    """)

    assert roots == [os.path.join(folder, "p"), os.path.join(folder, "p", "m")], roots


def test_gradle_project_below_a_maven_one():
    folder = tree(("p/g/build.gradle", "p/g/src/A.java"), git=("p",), poms={"p": []})

    assert root_of(folder, "p/g/src/A.java") == "p/g"


# A pom.xml is a file of the project: whatever it is or holds, finding the root returns at once
def timed_root(folder: str, file: str) -> tuple:
    """The root of a file, relative to the tree, and the milliseconds it took."""
    root, ms = run(f"""
        local ProjectRoot = require("javaide.project.ProjectRoot").ProjectRoot
        local MavenModules = require("javaide.project.MavenModules").MavenModules
        local project_root = ProjectRoot.new({{ build_files = {BUILD_FILES}, modules = MavenModules.new() }})
        local started = vim.uv.hrtime()
        local root = project_root:find([==[{os.path.join(folder, file)}]==])
        return {{ root, (vim.uv.hrtime() - started) / 1e6 }}
    """)
    return os.path.relpath(root, folder), ms


def test_a_pom_which_is_not_a_plain_file_is_not_read():
    for target in ("fifo", "/dev/zero"):
        folder = tree(("p/m/src/A.java",), git=("p",), poms={"p/m": []})
        if target == "fifo":
            os.mkfifo(os.path.join(folder, "fifo"))
        os.symlink(os.path.join(folder, target), os.path.join(folder, "p", "pom.xml"))

        root, ms = timed_root(folder, "p/m/src/A.java")

        assert root == "p/m" and ms < 2000, (target, root, ms)


def test_a_huge_or_crafted_pom_is_quick():
    for name, text in (
        ("unclosed module", "<module>" + " " * 4000),
        ("unclosed comments", "<!--" * 100000),
        ("too large to be a pom", "<modules><module>m</module></modules>" + " " * (2 * 1024 * 1024)),
    ):
        folder = tree(("p/m/src/A.java",), git=("p",), poms={"p/m": []})
        write(os.path.join(folder, "p", "pom.xml"), text)

        root, ms = timed_root(folder, "p/m/src/A.java")

        assert root == "p/m" and ms < 2000, (name, root, ms)


def test_module_lists_which_name_each_other_end():
    folder = tree(("a/b/src/A.java",), git=("a",), poms={"a": ["b"], "a/b": [".."]})

    assert root_of(folder, "a/b/src/A.java") in ("a", "a/b")


def test_git_stops_the_search():
    folder = tree(("o/in/src/A.java",), git=("o/in",), poms={"o": ["in"], "o/in": []})

    assert root_of(folder, "o/in/src/A.java") == "o/in"


def test_gradle_settings_count():
    folder = tree(("g/settings.gradle.kts", "g/app/build.gradle.kts", "g/app/src/A.java"), git=("g",))

    assert root_of(folder, "g/app/src/A.java") == "g"


def test_no_build_file():
    folder = tree(("J/x/y/A.java",), git=("J",))

    assert root_of(folder, "J/x/y/A.java") == "J/x/y"


def test_no_build_file_takes_the_eclipse_folder():
    for marker in (".classpath", ".project"):
        folder = tree((f"J/core/{marker}", "J/core/src/x/A.java"), git=("J",))

        assert root_of(folder, "J/core/src/x/A.java") == "J/core", marker


# Workspace ------------------------------------------------------------------------------------------------------------
def test_workspace_names_differ_and_are_plain():
    dirs = run("""
        local Workspace = require("javaide.server.Workspace").Workspace
        local workspace = Workspace.new({ base = "/cache/jdtls", lock = { claim = function() return true end } })
        return {
            workspace:dir("/a/demo"),
            workspace:dir("/b/demo"),
            workspace:dir("/a/demo"),
            workspace:dir("/x/a b`c\\nd " .. string.rep("long", 20)),
        }
    """)

    first, second, again, hostile = dirs
    assert first != second and first == again, dirs
    assert all(os.path.dirname(path) == "/cache/jdtls" for path in dirs), dirs
    name, _, digest = os.path.basename(hostile).rpartition("-")
    assert re.fullmatch(r"[A-Za-z0-9_.-]+", name) and len(name) == 40, hostile
    assert re.fullmatch(r"[0-9a-f]{16}", digest), hostile


def test_workspace_of_a_taken_project_gets_a_number():
    asked = run("""
        local asked = {}
        local Workspace = require("javaide.server.Workspace").Workspace
        local workspace = Workspace.new({
            base = "/cache/jdtls",
            lock = { claim = function(_, dir) table.insert(asked, dir); return #asked == 3 end },
        })
        workspace:dir("/a/demo")
        return { workspace:dir("/a/demo"), asked } -- the folder stays: one editor must not take a second one
    """)

    chosen, tried = asked
    assert tried == [tried[0], tried[0] + "-2", tried[0] + "-3"] and chosen == tried[0] + "-3", asked


def test_workspace_lock():
    folder = workdir("lock")
    result = run(f"""
        local wired = require("javaide").get().config.workspace.lock
        local WorkspaceLock = require("javaide.server.WorkspaceLock").WorkspaceLock
        local other = WorkspaceLock.new({{ flock = wired.flock }}) -- as another editor: a lock belongs to who opened it
        local base = [==[{folder}]==] .. "/base"
        local dir = base .. "/demo"

        local first = wired:claim(dir) -- the folder above does not exist yet
        local again = wired:claim(dir)
        local while_held = other:claim(dir)

        -- the programs an editor starts, jdtls among them, must not keep the lock
        local child = vim.fn.jobstart({{ "sleep", "30" }})
        local inherited = vim.iter(vim.fn.glob("/proc/" .. vim.fn.jobpid(child) .. "/fd/*", false, true)):any(function(fd)
            return vim.uv.fs_readlink(fd) == dir .. ".lock"
        end)
        vim.fn.jobstop(child)

        -- another program holds it, then is gone and leaves the file
        local held = false
        local holder = vim.fn.jobstart({{ "flock", "-o", base .. "/taken.lock", "sh", "-c", "echo held; exec sleep 30" }}, {{
            on_stdout = function() held = true end,
        }})
        vim.wait(5000, function() return held end)
        local from_outside = other:claim(base .. "/taken")
        vim.fn.jobstop(holder)
        vim.fn.jobwait({{ holder }}, 5000)

        vim.fn.writefile({{ "x" }}, base .. "/file")

        return {{
            first = first, again = again, while_held = while_held, inherited = inherited, held = held,
            from_outside = from_outside, left_behind = other:claim(base .. "/taken"),
            unwritable = other:claim(base .. "/file/demo"), -- for jdtls to report
        }}
    """)

    assert result == {"first": True, "again": True, "while_held": False, "inherited": False, "held": True,
                      "from_outside": False, "left_behind": True, "unwritable": True}, result


def test_workspace_gives_up_counting():
    chosen = run("""
        local Workspace = require("javaide.server.Workspace").Workspace
        local workspace = Workspace.new({ base = "/cache/jdtls", lock = { claim = function() return false end } })
        return workspace:dir("/a/demo")
    """)

    assert chosen.endswith("-20"), chosen  # a lock which can't be had at all must not hang the editor


# Build goals ---------------------------------------------------------------------------------------------------------
def test_goal_runner():
    result = run("""
        local asked, started, said = 0, {}, {}
        local answer = ""
        local function tool(name, found)
            return { name = name, matches = function() return found end, command = function(_, root) return { name, root } end }
        end
        local function goals(tools, missing)
            return require("javaide.project.GoalRunner").GoalRunner.new({
                project_root = { find = function(_, name) return name:find("Mine") and "/p" or "/other" end },
                has_command = function() return not missing end,
                tools = tools,
                input = function(prompt) asked = asked + 1; _G.prompt = prompt; return answer end,
                terminal = function(argv, cwd) table.insert(started, { argv, cwd }) end,
                notify = function(message) table.insert(said, message) end,
            })
        end

        local both = goals({ tool("Maven", false), tool("Gradle", true), tool("Other", true) })
        local command = both:command("/p")
        both:run("/p") -- nothing typed
        answer = "   "
        both:run("/p")
        answer = "  clean   test "
        both:run("/p")
        require("javaide.project.GoalRunner").GoalRunner.new({
            tools = { tool("Maven", true) },
            project_root = { find = function() return "/p" end },
            has_command = function() return true end,
            input = function() error("Keyboard interrupt") end, -- <C-c> at the prompt
            terminal = function() table.insert(started, "interrupted") end,
            notify = function(message) table.insert(said, message) end,
        }):run("/p")

        local none = goals({ tool("Maven", false), tool("Gradle", false) })
        local nothing = none:command("/p") or "nil"
        none:run("/p")

        local prompts = asked
        goals({ tool("mvn", true) }, true):run("/p") -- neither a wrapper nor the tool
        local asked_without_tool = asked - prompts

        answer = [[ clean -Dexec.args="a b" -Dx='c "d"' e""f "" ]]
        local quoted = both:split(answer)
        answer = 'clean "test'
        both:run("/p") -- a quote which is not closed

        -- the build lists modules which lie beside its folder: theirs are its files too
        for _, name in ipairs({ "/beside/module/Mine.java", "/p/Theirs.java" }) do
            local buf = vim.fn.bufadd(name)
            vim.fn.bufload(buf)
            vim.bo[buf].buflisted = true
            vim.api.nvim_buf_set_lines(buf, 0, -1, false, { "changed" })
        end
        local first_said = said
        said = {}
        goals({ tool("Maven", true) }):report_unsaved("/p")
        local unsaved = said

        return { command = command, started = started, asked = prompts, first_said = first_said, nothing = nothing, prompt = _G.prompt,
                 split = both:split(" a\tb  "), quoted = quoted, asked_without_tool = asked_without_tool, unsaved = unsaved }
    """)

    assert result["command"] == ["Gradle", "/p"] and result["nothing"] == "nil", result
    assert result["started"] == [[["Gradle", "/p", "clean", "test"], "/p"]], result["started"]
    assert result["asked"] == 3 and result["prompt"] == "Goals: " and result["split"] == ["a", "b"], result
    assert result["quoted"] == ["clean", "-Dexec.args=a b", '-Dx=c "d"', "ef", ""], result["quoted"]
    assert result["asked_without_tool"] == 0, result
    assert result["unsaved"] == ["not saved: Mine.java"], result["unsaved"]
    expected = ("Maven or Gradle", "mvn is not on PATH", "quote")
    said = result["first_said"]
    assert len(said) == 3 and all(part in line for part, line in zip(expected, said)), said


def test_goals_run_the_wrapper():
    log = os.path.join(workdir("goals-log"), "log")
    project = java_project("java-goals", {
        "pom.xml": "<project/>\n",
        "build.gradle": "",  # both kinds: Maven runs
        "mvnw": f'#!/bin/sh\necho "$@|$JAVA_HOME|$PWD" > {log}\nseq 1 200\n',
        "gradlew": "#!/bin/sh\nexit 1\n",
        "src/A.java": "class A {}\n",
    })
    for wrapper in ("mvnw", "gradlew"):
        os.chmod(os.path.join(project, wrapper), 0o755)
    before = os.environ.get("JAVA_HOME")
    os.environ["JAVA_HOME"] = "/the/shell's/java"

    try:
        with starting_jdtls(), Nvim(os.path.join(project, "src/A.java"), cwd=os.path.dirname(project)) as nvim:
            nvim.wait_for("return vim.fn.maparg(vim.g.mapleader .. 'jg', 'n') ~= ''", 30)
            assert nvim.lua("return vim.fn.maparg(vim.g.mapleader .. 'jg', 'n', false, true).desc") == "Run goals"
            nvim.send(" jg")
            nvim.send("clean test\r", wait=3)
            nvim.wait_for(f"return vim.uv.fs_stat([==[{log}]==]) ~= nil", 20)
            # the user stays in the file, in normal mode, and the split follows the output
            assert nvim.lua("return { vim.bo.filetype, vim.api.nvim_get_mode().mode }") == ["java", "n"]
            nvim.wait_for("""
                for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
                    local buf = vim.api.nvim_win_get_buf(win)
                    if vim.bo[buf].buftype == "terminal" then
                        local lines = vim.api.nvim_buf_get_lines(buf, 0, -1, false)
                        return vim.tbl_contains(lines, "200")
                            and vim.api.nvim_win_get_cursor(win)[1] >= vim.api.nvim_buf_line_count(buf) - 1
                    end
                end
                return false
            """, 20)

            # from the build file too; an unsaved file of the project is named
            os.remove(log)
            nvim.lua("vim.api.nvim_buf_set_lines(0, 0, 0, false, { '// changed' })")
            nvim.send(f":split {project}/pom.xml\r", wait=2)
            nvim.lua("vim.cmd('messages clear')")
            nvim.send(" jg")
            nvim.send("verify\r", wait=3)
            nvim.wait_for(f"return vim.uv.fs_stat([==[{log}]==]) ~= nil", 20)
            assert "not saved: A.java" in nvim.messages(), nvim.messages()

            # typed ahead after the goals: commands for the editor, not text
            nvim.send(":only\r", wait=1)
            nvim.send(f":edit {project}/src/A.java\r", wait=1)
            nvim.send(":edit!\r", wait=1)  # without the line added above
            nvim.send(" jg")
            nvim.send("clean\roHELLO\x1b", wait=3)
            assert nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)") == ["class A {}", "HELLO"]
            os.remove(log)
            nvim.send(":edit!\r", wait=1)
            nvim.send(" jg")
            nvim.send("verify\r", wait=3)
    finally:
        os.environ.pop("JAVA_HOME") if before is None else os.environ.update(JAVA_HOME=before)

    with open(log, encoding="utf-8") as file:
        assert file.read() == f"verify|/the/shell's/java|{project}\n"


def test_a_restored_session_runs_nothing_of_the_goals():
    """The session holds the terminal of the goals: restoring it hands the terminal's name to a shell."""
    log = os.path.join(workdir("restored-log"), "log")
    project = java_project("a;touch PWNED;b", {
        "pom.xml": "<project/>\n",
        "mvnw": f'#!/bin/sh\necho "$@" >> {log}\n',
        "src/A.java": "class A {}\n",
    })
    os.chmod(os.path.join(project, "mvnw"), 0o755)

    with starting_jdtls(), Nvim("src/A.java", cwd=project, settle=3) as nvim:
        nvim.wait_for("return vim.fn.maparg(vim.g.mapleader .. 'jg', 'n') ~= ''", 30)
        nvim.send(" jg")
        nvim.send('clean -Dname="a b"\r', wait=3)
        nvim.wait_for(f"return vim.fn.getfsize([==[{log}]==]) > 0", 20)
        nvim.send(":qa!\r", 2)  # saves the session
        assert nvim.exited()

    with starting_jdtls(), Nvim(cwd=project, settle=3) as nvim:
        nvim.send(" ps", 4)
        assert nvim.lua("return vim.api.nvim_buf_get_name(0)").endswith("A.java")
        time.sleep(2)

    assert not os.path.exists(os.path.join(project, "PWNED")), "the folder's name was run"
    with open(log, encoding="utf-8") as file:
        assert file.read() == "clean -Dname=a b\n", "the build ran again"


# Build tools ----------------------------------------------------------------------------------------------------------
BUILD_TOOLS = """
    local BuildTool = require("javaide.project.BuildTool").BuildTool
    local tools = {
        maven = BuildTool.new({ name = "Maven", build_files = { "pom.xml" }, wrapper = "mvnw", executable = "mvn" }),
        gradle = BuildTool.new({
            name = "Gradle",
            build_files = { "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" },
            wrapper = "gradlew",
            executable = "gradle",
        }),
    }
"""


def test_build_tool_command():
    for tool, build_file, wrapper, executable in (
        ("maven", "pom.xml", "mvnw", "mvn"),
        ("gradle", "build.gradle.kts", "gradlew", "gradle"),
    ):
        ready = tree((build_file, wrapper))
        os.chmod(os.path.join(ready, wrapper), 0o755)
        plain = tree((build_file, wrapper))
        none = tree((build_file,))
        empty = tree(())

        result = run(BUILD_TOOLS + f"""
            local tool = tools.{tool}
            return {{
                ready = tool:command([==[{ready}]==]),
                plain = tool:command([==[{plain}]==]),
                none = tool:command([==[{none}]==]),
                matches = {{ tool:matches([==[{ready}]==]), tool:matches([==[{empty}]==]) }},
            }}
        """)

        # run from the project's folder: its name is in no argument, nor in the name of the terminal which runs them
        assert result == {
            "ready": ["sh", "-c", 'exec "$0" "$@"', "./" + wrapper],
            "plain": ["sh", "./" + wrapper],
            "none": [executable],
            "matches": [True, False],
        }, (tool, result)


# JDKs -----------------------------------------------------------------------------------------------------------------
def jdk(jvm: str, name: str, version: str = None, javac: bool = True):
    write(os.path.join(jvm, name, "bin", "java"), "")
    if javac:
        os.chmod(write(os.path.join(jvm, name, "bin", "javac"), ""), 0o755)
    if version:
        write(os.path.join(jvm, name, "release"), f'IMPLEMENTOR="x"\nJAVA_VERSION="{version}"\n')


def test_jdks_and_runtimes():
    jvm = workdir("jvm")
    jdk(jvm, "java-8-openjdk-amd64")  # no JAVA_VERSION: from the folder's name
    jdk(jvm, "java-17-openjdk-amd64", "17.0.21.1")
    jdk(jvm, "java-25-openjdk-amd64", "25.0.5")
    jdk(jvm, "jdk-25-oracle-x64", "25")
    jdk(jvm, "openjdk-21", "21", javac=False)
    os.symlink("java-17-openjdk-amd64", os.path.join(jvm, "default-java"))

    result = run(f"""
        local JdkCatalog = require("javaide.toolchain.JdkCatalog").JdkCatalog
        local catalog = JdkCatalog.new({{ jvm_dir = [==[{jvm}]==] }})
        return {{ list = catalog:list(), runtimes = catalog:runtimes(), latest = catalog:latest() }}
    """)

    home = lambda name: os.path.join(jvm, name)
    assert result["list"] == [
        {"major": 8, "home": home("java-8-openjdk-amd64")},
        {"major": 17, "home": home("java-17-openjdk-amd64")},
        {"major": 25, "home": home("java-25-openjdk-amd64")},
    ], result["list"]
    assert result["runtimes"] == [
        {"name": "JavaSE-1.8", "path": home("java-8-openjdk-amd64")},
        {"name": "JavaSE-17", "path": home("java-17-openjdk-amd64")},
        {"name": "JavaSE-25", "path": home("java-25-openjdk-amd64"), "default": True},
    ], result["runtimes"]
    assert result["latest"]["major"] == 25


def test_no_jdk():
    result = run("""
        local JdkCatalog = require("javaide.toolchain.JdkCatalog").JdkCatalog
        local catalog = JdkCatalog.new({ jvm_dir = "/nowhere" })
        return { #catalog:list(), #catalog:runtimes(), catalog:latest() == nil }
    """)

    assert result == [0, 0, True]


def test_java_8_as_its_release_file_says_it():
    jvm = workdir("jvm")
    jdk(jvm, "temurin", "1.8.0_392")

    result = run(f"""
        local JdkCatalog = require("javaide.toolchain.JdkCatalog").JdkCatalog
        return JdkCatalog.new({{ jvm_dir = [==[{jvm}]==] }}):runtimes()
    """)

    assert result == [{"name": "JavaSE-1.8", "path": os.path.join(jvm, "temurin"), "default": True}], result


# Lombok ---------------------------------------------------------------------------------------------------------------
def lombok(repo: str, fallback: str, body: str, headless: str = "false") -> str:
    return f"""
        local Lombok = require("javaide.toolchain.Lombok").Lombok
        local lombok = Lombok.new({{ repo = [==[{repo}]==], fallback_dir = [==[{fallback}]==], headless = {headless} }})
    """ + body


def jar_of(repo: str, version: str) -> str:
    return write(os.path.join(repo, "org", "projectlombok", "lombok", version, f"lombok-{version}.jar"), "jar")


def test_newest_lombok_wins():
    repo = workdir("m2")
    jar_of(repo, "1.18.9")
    newest = jar_of(repo, "1.18.46")
    os.makedirs(os.path.join(repo, "org", "projectlombok", "lombok", "1.99.0"))  # a version which has no jar

    assert run(lombok(repo, workdir("none"), "return lombok:jar()")) == newest


def test_no_lombok_anywhere():
    assert run(lombok(workdir("m2"), workdir("none"), "return lombok:jar() == nil")) is True


def fake_curl(script: str) -> str:
    """A folder with a curl which logs its arguments and runs the script, "$out" being the file of -o."""
    folder = workdir("curl")
    curl = write(os.path.join(folder, "curl"), f"""#!/bin/sh
echo "$*" >> {folder}/log
while [ $# -gt 0 ]; do
    [ "$1" = -o ] && out="$2"
    shift
done
{script}
""")
    os.chmod(curl, 0o755)
    return folder


def download(curl: str, fallback: str, expected: str) -> dict:
    """Download with the fake curl; `expected` stands for the content whose checksum is the pinned one."""
    body = f"""
        vim.env.PATH = [==[{curl}]==] .. ":" .. vim.env.PATH
        lombok.SHA256 = vim.fn.sha256("{expected}")
        local result
        lombok:download(function(ok, message)
            result = {{ ok = ok, message = message }}
        end)
        vim.wait(10000, function()
            return result ~= nil
        end)
        return {{ result = result, jar = lombok:jar() }}
    """
    return run(lombok(workdir("empty"), fallback, body))


def test_good_download_is_kept():
    curl, fallback = fake_curl('printf jar > "$out"'), workdir("fallback")

    got = download(curl, fallback, "jar")

    jar = os.path.join(fallback, "lombok-1.18.46.jar")
    assert got["result"]["ok"] and got["jar"] == jar, got
    assert os.listdir(fallback) == ["lombok-1.18.46.jar"]
    call = read(os.path.join(curl, "log"))
    for limit in ("--connect-timeout 20", "--speed-limit 1000", "--speed-time 60"):
        assert limit in call, call
    assert "https://repo1.maven.org/maven2/org/projectlombok/lombok/1.18.46/lombok-1.18.46.jar" in call, call


def test_bad_download_is_thrown_away():
    for script, reason in (('printf junk > "$out"', "checksum"), ('printf half > "$out"; exit 56', "56")):
        curl, fallback = fake_curl(script), workdir("fallback")

        got = download(curl, fallback, "jar")

        assert got["result"]["ok"] is False and reason in got["result"]["message"], got
        assert "jar" not in got and os.listdir(fallback) == [], (got, os.listdir(fallback))


def test_download_into_a_folder_which_cannot_be_made():
    fallback = os.path.join(write(os.path.join(workdir("fallback"), "file"), ""), "below")
    curl = fake_curl('printf jar > "$out"')

    got = download(curl, fallback, "jar")

    assert got["result"]["ok"] is False and fallback in got["result"]["message"], got


def test_download_without_sha256sum_names_it():
    curl, fallback = fake_curl('printf jar > "$out"'), workdir("fallback")
    body = f"""
        vim.env.PATH = [==[{curl}]==]
        local result
        lombok:download(function(ok, message)
            result = {{ ok, message }}
        end)
        vim.wait(5000, function()
            return result ~= nil
        end)
        return result
    """

    ok, message = run(lombok(workdir("empty"), fallback, body))

    assert ok is False and "sha256sum" in message and "expected" not in message, message
    assert os.listdir(fallback) == []


def test_a_second_download_waits_for_the_first():
    curl, fallback = fake_curl('sleep 1; printf jar > "$out"'), workdir("fallback")
    body = f"""
        vim.env.PATH = [==[{curl}]==] .. ":" .. vim.env.PATH
        lombok.SHA256 = vim.fn.sha256("jar")
        local results = {{}}
        for _ = 1, 2 do
            lombok:download(function(ok)
                table.insert(results, ok)
            end)
        end
        vim.wait(10000, function()
            return #results > 0
        end)
        vim.wait(500)
        return results
    """

    assert run(lombok(workdir("empty"), fallback, body)) == [True]
    assert len(read(os.path.join(curl, "log")).splitlines()) == 1


def test_nothing_is_downloaded_headless():
    curl, fallback = fake_curl(""), workdir("fallback")
    body = f"""
        vim.env.PATH = [==[{curl}]==] .. ":" .. vim.env.PATH
        lombok:download(function() end)
        vim.wait(500)
        return true
    """

    run(lombok(workdir("empty"), fallback, body, headless="true"))

    assert not os.path.exists(os.path.join(curl, "log"))


def test_maven_jar_wins_over_the_downloaded_one():
    repo, fallback = workdir("m2"), workdir("fallback")
    newest = jar_of(repo, "1.18.30")
    write(os.path.join(fallback, "lombok-1.18.46.jar"), "jar")

    assert run(lombok(repo, fallback, "return lombok:jar()")) == newest


def test_download_without_curl_reports_it():
    fallback = workdir("fallback")
    body = """
        vim.env.PATH = "/nowhere"
        local result
        lombok:download(function(ok, message)
            result = { ok, message }
        end)
        vim.wait(5000, function()
            return result ~= nil
        end)
        return result
    """

    ok, message = run(lombok(workdir("empty"), fallback, body))

    assert ok is False and "curl" in message and os.listdir(fallback) == [], message


# Mason packages -------------------------------------------------------------------------------------------------------
def test_mason_bundle():
    share = workdir("share")
    for name in (
        "com.microsoft.java.test.plugin-0.43.1.jar",
        "other.jar",
        "com.microsoft.java.test.runner-jar-with-dependencies.jar",
        "jacocoagent.jar",
        "notes.txt",
    ):
        write(os.path.join(share, "java-test", name), "")
    # Mason adds the plugin a second time under a name without its version
    os.symlink("com.microsoft.java.test.plugin-0.43.1.jar",
               os.path.join(share, "java-test", "com.microsoft.java.test.plugin.jar"))

    result = run(f"""
        local MasonBundle = require("javaide.toolchain.MasonBundle").MasonBundle
        local function bundle(package, version)
            return MasonBundle.new({{
                share = [==[{share}]==],
                package = package,
                version = version,
                pattern = "%.jar$",
                exclude = {{ "com.microsoft.java.test.runner-jar-with-dependencies.jar", "jacocoagent.jar" }},
            }})
        end
        local there, absent = bundle("java-test", "0.47.0"), bundle("java-debug-adapter", "0.59.0")
        return {{
            jars = there:jars(),
            missing = there:missing(),
            absent_jars = #absent:jars(),
            absent_missing = absent:missing(),
        }}
    """)

    folder = os.path.join(share, "java-test")
    assert result["jars"] == [os.path.join(folder, "com.microsoft.java.test.plugin-0.43.1.jar"),
                              os.path.join(folder, "other.jar")], result["jars"]
    assert result["missing"] in ([], {}), result
    assert result["absent_jars"] == 0 and result["absent_missing"] == ["java-debug-adapter@0.59.0"], result


def test_a_mason_package_without_its_jar_is_missing():
    share = workdir("share")
    os.makedirs(os.path.join(share, "java-test"))  # what an uninstall or a broken install leaves
    write(os.path.join(share, "java-test", "readme.txt"), "")

    missing = run(f"""
        local MasonBundle = require("javaide.toolchain.MasonBundle").MasonBundle
        local bundle = MasonBundle.new({{ share = [==[{share}]==], package = "java-test", version = "0.47.0", pattern = "%.jar$" }})
        return bundle:missing()
    """)

    assert missing == ["java-test@0.47.0"], missing


# Design rules ---------------------------------------------------------------------------------------------------------
# Only these may name concrete classes and plugins
WIRING = {"Container.lua", "init.lua"}


def requires(code: str) -> bool:
    """Whether Lua code (not its comments) uses require, in any form."""
    code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", code, flags=re.S)
    return re.search(r"\brequire\b", code) is not None


def test_classes_are_not_wired_to_each_other():
    folder = os.path.join(REPO, "local", "javaide.nvim", "lua", "javaide")
    classes = sorted(
        os.path.relpath(os.path.join(parent, name), folder)
        for parent, _, names in os.walk(folder)
        for name in names
        if name.endswith(".lua") and name not in WIRING
    )

    assert classes, "no class found"
    wired = [name for name in classes if requires(read(os.path.join(folder, name)))]
    assert not wired, f"these require something themselves: {wired}"


def test_each_sub_module_wires_its_own_classes_only():
    lua = os.path.join(REPO, "local", "javaide.nvim", "lua", "javaide")
    folders = sorted(name for name in os.listdir(lua) if os.path.isdir(os.path.join(lua, name)))
    assert folders == ["project", "run", "server", "spring", "toolchain"], folders

    def named(*path) -> list:
        return re.findall(r"""require\(?\s*["'](javaide\.[\w.]+)""", read(os.path.join(lua, *path)))

    wrong = [f"{name} names {module}" for name in folders for module in named(name, "init.lua")
             if not module.startswith(f"javaide.{name}.")]
    # "javaide.run" is a sub-module, "javaide.run.X" is inside one
    wrong += [f"Container names {module}" for module in named("Container.lua") if module.count(".") > 1]
    assert named("Container.lua") and not wrong, wrong


def test_every_way_to_require_is_found():
    for code in ('require("a")', "require 'a'", "require[[a]]", "pcall(require, 'a')", "local load = require"):
        assert requires(code), code
    for code in ("-- require('a')", "--[[\nrequire('a')\n]]", "local required = 1", "f() -- we require this"):
        assert not requires(code), code
