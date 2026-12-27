"""Java: names of folders are data, never commands (lua/plugins/java). The payloads and helpers are in hostile.py."""
import os

from drive import Nvim, workdir, write
from hostile import SHAPES, Trap, assert_nothing_ran

BUILD_FILES = '{ "pom.xml", "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts" }'


def aggregated(name: str) -> tuple:
    """A build under this folder name whose aggregator is in a subfolder of the same name, and a file of a module."""
    top = os.path.join(workdir("java-hostile"), name)
    source = write(os.path.join(top, name, "src", "A.java"), "class A {}\n")
    write(os.path.join(top, name, "pom.xml"), "<project/>\n")
    write(os.path.join(top, "build " + name, "pom.xml"), f"<project><module>../{name}</module></project>\n")
    write(os.path.join(top, ".git", "HEAD"), "ref: refs/heads/main\n")
    return source, os.path.join(top, "build " + name)


def test_root_of_hostile_folders():
    traps = [Trap(shape) for shape in SHAPES]
    # "<" and "&" would be markup inside <module>; "$HOME" is a name which vim.fs would expand
    cases = [aggregated(trap.name) for trap in traps if "<" not in trap.name] + [aggregated("$HOME")]

    with Nvim(cwd=workdir("java-hostile-run"), settle=2) as nvim:
        for source, expected in cases:
            found = nvim.lua(f"""
                local ProjectRoot = require("plugins.java.ProjectRoot").ProjectRoot
                local MavenModules = require("plugins.java.MavenModules").MavenModules
                local project_root = ProjectRoot.new({{ build_files = {BUILD_FILES}, modules = MavenModules.new() }})
                return project_root:find([==[{source}]==])
            """)
            assert found == expected, (source, found)

    assert_nothing_ran(traps)
