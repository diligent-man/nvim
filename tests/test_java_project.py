"""Java: the classes which know where a project is and what the server needs (lua/plugins/java).

No server is started here; each class is built in the editor with what the test gives it.
"""
import os
import re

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
        local ProjectRoot = require("plugins.java.ProjectRoot").ProjectRoot
        local MavenModules = require("plugins.java.MavenModules").MavenModules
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
        local ProjectRoot = require("plugins.java.ProjectRoot").ProjectRoot
        local MavenModules = require("plugins.java.MavenModules").MavenModules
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
        local ProjectRoot = require("plugins.java.ProjectRoot").ProjectRoot
        local MavenModules = require("plugins.java.MavenModules").MavenModules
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
        local Workspace = require("plugins.java.Workspace").Workspace
        local workspace = Workspace.new({ base = "/cache/jdtls" })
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


# Build tools ----------------------------------------------------------------------------------------------------------
BUILD_TOOLS = """
    local BuildTool = require("plugins.java.BuildTool").BuildTool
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

        assert result == {
            "ready": [os.path.join(ready, wrapper)],
            "plain": ["sh", os.path.join(plain, wrapper)],
            "none": [executable],
            "matches": [True, False],
        }, (tool, result)


# Design rules ---------------------------------------------------------------------------------------------------------
# Only these may name concrete classes and plugins
WIRING = {"Container.lua", "init.lua"}


def requires(code: str) -> bool:
    """Whether Lua code (not its comments) uses require, in any form."""
    code = re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", code, flags=re.S)
    return re.search(r"\brequire\b", code) is not None


def test_classes_are_not_wired_to_each_other():
    folder = os.path.join(REPO, "lua", "plugins", "java")
    classes = sorted(
        os.path.relpath(os.path.join(parent, name), folder)
        for parent, _, names in os.walk(folder)
        for name in names
        if name.endswith(".lua") and name not in WIRING
    )

    assert classes, "no class found"
    wired = [name for name in classes if requires(read(os.path.join(folder, name)))]
    assert not wired, f"these require something themselves: {wired}"


def test_every_way_to_require_is_found():
    for code in ('require("a")', "require 'a'", "require[[a]]", "pcall(require, 'a')", "local load = require"):
        assert requires(code), code
    for code in ("-- require('a')", "--[[\nrequire('a')\n]]", "local required = 1", "f() -- we require this"):
        assert not requires(code), code
