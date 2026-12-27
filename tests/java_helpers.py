"""Shared by the test_java_*.py files: Java projects, a stand-in for jdtls and the wait for the real one.

A test with the real server uses an unmanaged folder (no build file, jars in lib/): jdtls handles it without Maven or
a network.
"""
import contextlib
import os
import shutil

from drive import HOME, Nvim, workdir, write

READY = "return require('plugins.java.Container').get().readiness:is_ready(0)"


def java_project(name: str, files: dict, jars: tuple = ()) -> str:
    """A folder which is its own repository, with these files and the jars in lib/."""
    folder = workdir(name)
    write(os.path.join(folder, ".git", "HEAD"), "ref: refs/heads/main\n")
    for path, text in files.items():
        write(os.path.join(folder, path), text)
    for jar in jars:
        os.makedirs(os.path.join(folder, "lib"), exist_ok=True)
        shutil.copy(jar, os.path.join(folder, "lib"))
    return folder


def lombok_jar() -> str:
    jar = os.path.join(HOME, ".m2", "repository", "org", "projectlombok", "lombok", "1.18.46", "lombok-1.18.46.jar")
    assert os.path.isfile(jar), f"this test needs {jar}"
    return jar


def wait_ready(nvim: Nvim, timeout: float = 180):
    """Until jdtls has imported the project of the current buffer."""
    nvim.wait_for(READY, timeout)


def jdtls_clients(nvim: Nvim) -> list:
    """The root folder of each jdtls client, also of one which has not answered yet."""
    return nvim.lua("""
        return vim.tbl_map(function(client)
            return client.root_dir
        end, vim.lsp.get_clients({ name = "jdtls", _uninitialized = true }))
    """) or []


@contextlib.contextmanager
def fake_jdtls(script: str):
    """A `jdtls` which is found before the real one and runs this shell script."""
    folder = workdir("fake-jdtls")
    command = write(os.path.join(folder, "jdtls"), f"#!/bin/sh\n{script}\n")
    os.chmod(command, 0o755)
    path = os.environ["PATH"]
    os.environ["PATH"] = f"{folder}:{path}"
    try:
        yield
    finally:
        os.environ["PATH"] = path
