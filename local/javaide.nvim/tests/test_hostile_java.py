"""Java: names of folders are data, never commands (local/javaide.nvim/lua/javaide). The payloads and helpers are in hostile.py."""
import os

from drive import Nvim, workdir, write
from hostile import SHAPES, Trap, assert_nothing_ran, noting
from java_helpers import fake_jdtls, jdtls_clients, starting_jdtls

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
                local ProjectRoot = require("javaide.project.ProjectRoot").ProjectRoot
                local MavenModules = require("javaide.project.MavenModules").MavenModules
                local project_root = ProjectRoot.new({{ build_files = {BUILD_FILES}, modules = MavenModules.new() }})
                return project_root:find([==[{source}]==])
            """)
            assert found == expected, (source, found)

    assert_nothing_ran(traps)


def test_open_java_file_in_hostile_folder():
    """Opening a file starts the server on the folder's name: command line, workspace, root."""
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "pom.xml"), "<project/>\n")
        write(os.path.join(trap.folder(), "A.java"), "class A {}\n")

    errors, started = [], []
    with fake_jdtls("exec sleep 30"):
        for trap in traps:
            with noting(errors, trap), Nvim("A.java", cwd=trap.path, settle=4) as nvim:
                started.append((trap, jdtls_clients(nvim), nvim.messages()))

    assert_nothing_ran(traps, errors)
    for trap, clients, messages in started:
        assert clients == [trap.path], (trap.shape, clients, messages)


def test_goals_in_hostile_folder():
    """The goals run in the project's folder, with its own wrapper."""
    logs = workdir("java-goals-logs")
    traps = [Trap(shape) for shape in SHAPES]
    for number, trap in enumerate(traps):
        write(os.path.join(trap.folder(), "pom.xml"), "<project/>\n")
        write(os.path.join(trap.folder(), "A.java"), "class A {}\n")
        wrapper = write(os.path.join(trap.folder(), "mvnw"), f'#!/bin/sh\necho "$@" > {logs}/{number}\n')
        os.chmod(wrapper, 0o755)

    errors = []
    with starting_jdtls():
        for number, trap in enumerate(traps):
            with noting(errors, trap), Nvim("A.java", cwd=trap.path, settle=4) as nvim:
                nvim.wait_for("return vim.fn.maparg(vim.g.mapleader .. 'jg', 'n') ~= ''", 30)
                nvim.send(" jg")
                nvim.send("validate\r", wait=2)
                nvim.wait_for(f"return vim.uv.fs_stat([==[{logs}/{number}]==]) ~= nil", 20)

    assert_nothing_ran(traps, errors)
