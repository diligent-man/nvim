"""Names of folders and files are data, never commands: the tree's prompts and its other keys.

The payloads and helpers are in hostile.py.
"""
import os

from drive import Nvim, workdir, write
from hostile import SHAPES, Trap, assert_nothing_ran, tree_line, cmdline, prompted


def type_in_prompt(nvim: Nvim):
    """A key (blink.cmp completes while typing) and <Tab> (Neovim's own completion)."""
    for key in ("a", "\x7f", "\t", "a"):
        nvim.send(key, 1)
    nvim.send("\x03", 1)  # <C-c>: leave the prompt without doing anything


def test_tree_prompts():
    traps = []
    for shape in SHAPES:
        for target in ("file", "folder"):
            trap = Trap(shape)
            traps.append(trap)
            if target == "file":
                write(trap.path, "text\n")
            else:
                write(os.path.join(trap.folder(), "inside.txt"), "text\n")

            with Nvim(cwd=trap.root, settle=4) as nvim:
                nvim.send("\x02", 2)
                for keys in ("\x1bOQ", "n"):  # <F2> rename, "n" create
                    tree_line(nvim, trap.name)
                    nvim.send(keys, 1.5)
                    assert prompted(trap.name) in cmdline(nvim) or keys == "n", cmdline(nvim)
                    type_in_prompt(nvim)

    assert_nothing_ran(traps)


def test_tree_move_and_paste_prompts():
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        with Nvim(cwd=trap.path, settle=4) as nvim:
            nvim.send("\x02", 2)
            tree_line(nvim, "inside.txt")
            nvim.send("s", 0.5)  # bookmark
            nvim.send(" efbm", 1.5)  # move the bookmarked files: the prompt holds the folder
            assert prompted(trap.name) in cmdline(nvim), cmdline(nvim)
            type_in_prompt(nvim)

            tree_line(nvim, "inside.txt")
            nvim.send("c", 0.5)
            nvim.send("p", 1.5)  # onto itself: rename, overwrite or not?
            nvim.send("\r", 1.5)  # rename: the prompt holds the whole path
            assert prompted(trap.name) in cmdline(nvim), cmdline(nvim)
            type_in_prompt(nvim)

    assert_nothing_ran(traps)


def test_tree_prompt_after_completion():
    # A completed name is put in the prompt escaped: completing further must not undo that
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), "inside.txt"), "text\n")
        write(os.path.join(trap.root, "zz.txt"), "text\n")
        with Nvim(cwd=trap.root, settle=4) as nvim:
            nvim.send("\x02", 2)
            tree_line(nvim, "zz.txt")
            nvim.send("n", 1.5)  # on a file in the root: the prompt holds the root
            assert cmdline(nvim) == trap.root + "/", cmdline(nvim)
            nvim.send(trap.name[0], 1)
            nvim.send("\t", 2)
            for key in ("a", "\x7f", " ", "\x7f", "\t", "i"):
                nvim.send(key, 1)
            nvim.send("\x03", 1)

    assert_nothing_ran(traps)


def test_tree_prompt_still_completes_other_names():
    folder = workdir("complete")
    write(os.path.join(folder, "alpha", "inside.txt"), "text\n")
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.send("\x02", 2)
        tree_line(nvim, "alpha")
        nvim.send("n", 1.5)  # on a folder: the prompt holds that folder
        nvim.send("ins", 1)
        nvim.send("\t", 2)
        completed = cmdline(nvim)
        nvim.send("\x03", 1)

    assert completed == os.path.join(folder, "alpha", "inside.txt"), completed


def test_tree_other_keys():
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(trap.path, "hostile file\n")
        write(os.path.join(trap.root, "zz", "inside.txt"), "text\n")
        write(os.path.join(trap.root, "moved", "other.txt"), "text\n")
        shim = workdir("open")
        write(os.path.join(shim, "xdg-open"), "#!/bin/sh\n")
        os.chmod(os.path.join(shim, "xdg-open"), 0o755)
        original = os.environ["PATH"]
        os.environ["PATH"] = f"{shim}:{original}"
        try:
            with Nvim(cwd=trap.root, settle=4) as nvim:
                nvim.send("\x02", 2)

                def on_name(keys: str, wait: float = 1.5):
                    nvim.lua("require('nvim-tree.api').tree.focus()")
                    tree_line(nvim, trap.name)
                    nvim.send(keys, wait)

                on_name(".")  # the system's application
                on_name(" efnc")  # copy the name
                on_name(" efn\x1b[99;2u")  # copy the path
                on_name("c")
                tree_line(nvim, "zz")
                nvim.send("p", 2)  # paste a copy into "zz"
                on_name("x")
                tree_line(nvim, "moved")
                nvim.send("p", 2)  # move it there
                trap.path = os.path.join(trap.root, "moved", trap.name)
                tree_line(nvim, "moved")
                if not nvim.lua("return require('nvim-tree.api').tree.get_node_under_cursor().open"):
                    nvim.send("\r", 1.5)
                on_name("s", 0.5)
                nvim.send(" efbD", 1.5)
                nvim.send("y\r", 2)
        finally:
            os.environ["PATH"] = original

    assert_nothing_ran(traps)
    for trap in traps:
        assert os.path.exists(os.path.join(trap.root, "zz", trap.name)), (trap.shape, "not pasted")
        assert not os.path.exists(trap.path), (trap.shape, "not deleted")
