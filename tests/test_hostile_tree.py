"""Names of folders and files are data, never commands: moving around in the tree and its actions.

The payloads and helpers are in hostile.py.
"""
import os

from drive import Nvim, write
from hostile import SHAPES, Trap, assert_nothing_ran, cwd, tree_line, tree_root


def test_tree_change_into_folder():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim(cwd=trap.root, settle=4) as nvim:
            nvim.send("\x02", 2)  # <C-b>: the tree
            tree_line(nvim, trap.name)
            nvim.send("i", 3)
            results.append((trap, tree_root(nvim), cwd(nvim), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, root, folder, messages in results:
        assert (root, folder) == (trap.path, trap.path), (trap.shape, root, folder, messages)


def parent_route(keys: str):
    """Start below each hostile folder and go up into it with the keys, on the ".." line or on a file."""
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        child = os.path.join(trap.folder(), "child")
        write(os.path.join(child, "inside.txt"), "text\n")
        with Nvim(cwd=child, settle=4) as nvim:
            nvim.send("\x02", 2)
            nvim.wait_for("return vim.bo.filetype == 'NvimTree'")
            nvim.send(keys, 3)
            results.append((trap, tree_root(nvim), cwd(nvim), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, root, folder, messages in results:
        assert (root, folder) == (trap.path, trap.path), (trap.shape, root, folder, messages)


def test_tree_parent_from_root_line():
    parent_route("ggo")


def test_tree_parent_from_a_file():
    parent_route("Go")


def test_tree_open_root_line():
    parent_route("gg\r")


def test_tree_follows_opened_file():
    # The tree's root follows the file being edited, also when that is outside the current folder
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim(cwd=os.path.join(trap.root, "x"), settle=4) as nvim:
            nvim.send("\x02", 2)
            nvim.send("\x17l", 0.5)
            nvim.send(" wl", 0.5)
            nvim.lua(f"vim.cmd.edit({{ [==[{trap.path}/inside.txt]==], magic = {{ file = false, bar = false }} }})")
            nvim.send("", 2)
            nvim.send("\x1b\x02", 1)  # <C-M-b>: find the file in the tree, opening or closing it
            nvim.send("\x1b\x02", 2)

    assert_nothing_ran(traps)


def test_tree_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim("inside.txt", cwd=trap.path, settle=4) as nvim:
            nvim.send("\x02", 2)
            nvim.send("\x02", 1)
            nvim.send("\x1b\x02", 2)

    assert_nothing_ran(traps)


def test_tree_file_actions():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        write(trap.path, "hostile file\n")
        with Nvim(cwd=trap.root, settle=4) as nvim:
            nvim.send("\x02", 2)
            for keys in ("\t", "\t", "\r", " et", " esp", " evs", "\x1b\r", "d"):  # ... <M-Enter>, trash
                nvim.lua("require('nvim-tree.api').tree.focus()")
                tree_line(nvim, trap.name)
                nvim.send(keys, 1.5)
                if keys == "d":
                    nvim.send("y\r", 2)
            results.append((trap, nvim.messages()))

    assert_nothing_ran(traps)
