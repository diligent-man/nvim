"""Names of folders and files are data, never commands: the file browser and opening a folder (review: TEL-7).

The payloads and helpers are in hostile.py.
"""
import os

from drive import ESC, Nvim, read, workdir, write
from hostile import _markers, SHAPES, ENTRIES, Trap, assert_nothing_ran, select, cwd, repository, tree_root


# TEL-7: the file browser ----------------------------------------------------------------------------------------------
def browser_route(keys: str, moves: bool):
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")

    results = []
    for trap in traps:
        with Nvim(cwd=trap.root, settle=4) as nvim:
            nvim.send(":Telescope file_browser\r", 3)
            select(nvim, trap.path)
            nvim.send(keys, 3)
            values = nvim.lua(ENTRIES) or []
            results.append((trap, cwd(nvim), values, nvim.messages()))

    assert_nothing_ran(traps)
    for trap, folder, values, messages in results:
        # the picker lists what is in the folder, and only change_cwd moves the editor there
        assert os.path.join(trap.path, "inside.txt") in values, (trap.shape, values, messages)
        assert folder == (trap.path if moves else trap.root), (trap.shape, folder, messages)


def test_file_browser_change_cwd():
    browser_route("\x1b]", moves=True)  # <M-]>


def test_file_browser_enter_folder():
    browser_route("\r", moves=False)


def test_file_browser_open_folder_in_tab():
    browser_route("\x14", moves=False)  # <C-t>


# "nvim <folder>" and ":edit <folder>": the tree takes the place of netrw
def test_folder_given_to_nvim():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim(trap.name, cwd=trap.root, settle=5) as nvim:
            results.append((trap, tree_root(nvim)))

    assert_nothing_ran(traps)
    for trap, root in results:
        assert root == trap.path, (trap.shape, root)


def test_folder_edited():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim(cwd=trap.root, settle=4) as nvim:
            nvim.lua(f"vim.cmd.edit({{ [==[{trap.path}]==], magic = {{ file = false, bar = false }} }})")
            nvim.send("", 3)
            results.append((trap, tree_root(nvim)))

    assert_nothing_ran(traps)
    for trap, root in results:
        assert root == trap.path, (trap.shape, root)


def test_file_browser_other_keys():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        write(os.path.join(trap.root, trap.name + ".txt"), "text\n")
        opened = os.path.join(trap.root, "opened.log")
        shim = workdir("open")
        write(os.path.join(shim, "xdg-open"), f'#!/bin/sh\nprintf "%s\\n" "$1" >> {opened}\n')
        os.chmod(os.path.join(shim, "xdg-open"), 0o755)
        original = os.environ["PATH"]
        os.environ["PATH"] = f"{shim}:{original}"
        try:
            with Nvim(cwd=trap.path, settle=4) as nvim:
                nvim.send(":Telescope file_browser\r", 3)
                # <M-[> parent, <M-c> the current folder, <M-h> home, <C-h> hidden, <C-b> folders and back
                for keys in ("\x1b[", "\x1bc", "\x1bh", "\x1bc", "\x1b[", "\x08", "\x02", "\x02"):
                    nvim.send(keys, 1)
                entries = nvim.lua(ENTRIES) or []
                select(nvim, os.path.join(trap.root, trap.name + ".txt"))
                nvim.send(".", 3)  # open with the system's application
                results.append((trap, entries, read(opened) if os.path.exists(opened) else ""))
        finally:
            os.environ["PATH"] = original

    assert_nothing_ran(traps)
    for trap, entries, opened in results:
        assert any(str(value).rstrip("/") == trap.path for value in entries), (trap.shape, entries)
        assert opened.splitlines() == [os.path.join(trap.root, trap.name + ".txt")], (trap.shape, opened)


# telescope expands a name which starts like an expand() token, if it gets it as a relative one
def test_names_like_expand_tokens():
    traps = []
    results = []
    for token in ("%", "#", "<cword>"):
        root = workdir("tokens")
        marker = f"PWNED_{next(_markers)}"
        trap = Trap("backticks", root)
        trap.marker, trap.shape = marker, token
        trap.name = f"{token}`id>{marker}`"
        trap.path = os.path.join(root, trap.name)
        traps.append(trap)
        repository(root, files=(trap.name,))

        with Nvim(cwd=root, settle=4) as nvim:
            for keys in (" fff", " fgs", " fbl", " ffp"):
                nvim.lua("vim.cmd('enew')")  # the recent files picker leaves out the current buffer
                nvim.send(keys, 3)
                select(nvim, trap.name if keys == " fgs" else trap.path)
                nvim.send("\x10", 2)  # <C-p>: the preview
                nvim.send("\r", 2)
                results.append((trap, keys, nvim.lua("return vim.api.nvim_buf_get_name(0)")))
            nvim.send(" fgb", 3)
            nvim.send(ESC, 1)
            nvim.send(":Telescope file_browser\r", 3)
            select(nvim, trap.path)
            nvim.send("\r", 2)

    assert_nothing_ran(traps)
    for trap, keys, name in results:
        assert name == trap.path, (trap.shape, keys, name)
