"""Names of folders, files and branches are data, never commands: sessions and the start screen.

The payloads and helpers are in hostile.py.
"""
import os
import shutil

from drive import STATE, Nvim, workdir, write
from hostile import Trap, assert_nothing_ran, noting, repository, without


# Sessions and the start screen -----------------------------------------------------------------------------------------
def forget_sessions():
    """Earlier tests saved sessions too: a long list to select from stops at a "-- More --" prompt."""
    shutil.rmtree(os.path.join(STATE, "sessions"), ignore_errors=True)  # persistence makes it again


# The sessions are named after the folder with ":", "\\" and "/" turned into "%", and read back with "%" as "/": a name
# with one of them is another folder when the session is restored, which is not a command run
NAMES = without(":\\%")


def test_sessions_in_folder():
    traps = [Trap(shape) for shape in NAMES]
    results, errors = [], []
    for trap in traps:
        forget_sessions()
        repository(trap.folder())
        with noting(errors, trap):
            with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
                nvim.send(":qa\r", 2)  # saves the session
                assert nvim.exited()

            for keys in (" ps", " pl", " pS"):
                with Nvim(cwd=workdir("sessions") if keys == " pS" else trap.path, settle=4) as nvim:
                    nvim.send(keys, 2)
                    if keys == " pS":
                        nvim.send("1\r", 3)  # the newest session is listed first
                    results.append((trap, keys, nvim.lua("return vim.api.nvim_buf_get_name(0)"), nvim.messages()))

    assert_nothing_ran(traps, errors)
    for trap, keys, name, messages in results:
        assert name == os.path.join(trap.path, "a.txt"), (trap.shape, keys, name, messages)


def test_sessions_of_hostile_files():
    traps, results = [], []
    for shape in NAMES:
        root = workdir("sessions")
        trap = Trap(shape, root)
        write(trap.path, "hostile file\n")
        traps.append(trap)

        with Nvim(trap.name, cwd=root, settle=4) as nvim:
            nvim.send(":qa\r", 2)
            assert nvim.exited()
        with Nvim(cwd=root, settle=4) as nvim:
            nvim.send(" ps", 3)
            results.append((trap, nvim.lua("return vim.api.nvim_buf_get_name(0)")))

    assert_nothing_ran(traps)
    for trap, name in results:
        assert name == trap.path, (trap.shape, name)


def test_start_screen_in_folder():
    # The folder's and the branch's name reach the heatmap; "s" and "S" load sessions of this folder
    traps = [Trap(shape) for shape in NAMES]
    results = []
    for trap in traps:
        forget_sessions()
        repository(trap.folder(), branch=f"b`id>{trap.marker}`$(id>{trap.marker})|x")
        with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
            nvim.send(":qa\r", 2)
            assert nvim.exited()
        for key in ("s", "S"):
            with Nvim(cwd=trap.path, settle=5) as nvim:
                assert nvim.lua("return vim.bo.filetype") == "dashboard"
                nvim.send(key, 3)
                if key == "S":
                    nvim.send("1\r", 3)
                results.append((trap, key, nvim.lua("return vim.api.nvim_buf_get_name(0)")))

    assert_nothing_ran(traps)
    for trap, key, name in results:
        assert name == os.path.join(trap.path, "a.txt"), (trap.shape, key, name)


def test_session_with_a_terminal():
    # A terminal of a folder with a pattern character in its name is not brought back (no command is run)
    traps = [Trap(shape) for shape in without("*?[{", NAMES)]
    results = []
    for trap in traps:
        with Nvim(cwd=trap.folder(), settle=4) as nvim:
            nvim.send(":terminal\r", 3)
            nvim.send("\x1c\x0e", 0.5)
            nvim.send(":qa!\r", 2)  # saves the session
            assert nvim.exited()
        with Nvim(cwd=trap.path, settle=4) as nvim:
            nvim.send(" ps", 3)
            name = nvim.lua("return vim.api.nvim_buf_get_name(0)")
            shell = nvim.lua("return vim.bo.channel > 0 and vim.fn.jobpid(vim.bo.channel)")
            results.append((trap, name, shell and os.readlink(f"/proc/{shell}/cwd")))

    assert_nothing_ran(traps)
    for trap, name, folder in results:
        # a new shell, started in the folder the old one was in
        assert name.startswith("term://") and folder == trap.path, (trap.shape, name, folder)
