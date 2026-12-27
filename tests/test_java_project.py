"""Java: the classes which know where a project is and what the server needs (lua/plugins/java).

No server is started here; each class is built in the editor with what the test gives it.
"""
import os
import re

from drive import REPO, Nvim, read, workdir, write

# What Container.lua gives ProjectRoot: the build files of the Maven and the Gradle BuildTool
BUILD_FILES = '{ "pom.xml", "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" }'


def tree(files: tuple, git: tuple = ()) -> str:
    """A folder with these (empty) files, and a repository in each folder of git."""
    folder = workdir("java-tree")
    for path in files:
        write(os.path.join(folder, path), "")
    for path in git:
        write(os.path.join(folder, path, ".git", "HEAD"), "ref: refs/heads/main\n")
    return folder


def run(code: str):
    """Run a Lua chunk in an editor with the config."""
    with Nvim(cwd=workdir("java-run"), settle=2) as nvim:
        return nvim.lua(code)


def root_of(folder: str, file: str) -> str:
    """The project root of a file of a tree, relative to the tree."""
    found = run(f"""
        local ProjectRoot = require("plugins.java.ProjectRoot").ProjectRoot
        return ProjectRoot.new({{ build_files = {BUILD_FILES} }}):find([==[{os.path.join(folder, file)}]==])
    """)
    return os.path.relpath(found, folder)


# Project root ---------------------------------------------------------------------------------------------------------
def test_shared_outer_git_is_not_the_root():
    folder = tree(("J/a/pom.xml", "J/a/src/A.java"), git=("J",))

    assert root_of(folder, "J/a/src/A.java") == "J/a"


def test_nested_modules_give_the_top():
    folder = tree(("p/pom.xml", "p/m/n/pom.xml", "p/m/n/src/A.java"), git=("p",))

    assert root_of(folder, "p/m/n/src/A.java") == "p"


def test_git_stops_the_search():
    folder = tree(("o/pom.xml", "o/in/pom.xml", "o/in/src/A.java"), git=("o/in",))

    assert root_of(folder, "o/in/src/A.java") == "o/in"


def test_gradle_settings_count():
    folder = tree(("g/settings.gradle.kts", "g/app/build.gradle.kts", "g/app/src/A.java"), git=("g",))

    assert root_of(folder, "g/app/src/A.java") == "g"


def test_no_build_file():
    folder = tree(("J/x/y/A.java",), git=("J",))

    assert root_of(folder, "J/x/y/A.java") == "J/x/y"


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


def test_classes_are_not_wired_to_each_other():
    folder = os.path.join(REPO, "lua", "plugins", "java")
    classes = sorted(name for name in os.listdir(folder) if name.endswith(".lua") and name not in WIRING)

    assert classes, "no class found"
    wired = [name for name in classes if "require(" in read(os.path.join(folder, name))]
    assert not wired, f"these require something themselves: {wired}"
