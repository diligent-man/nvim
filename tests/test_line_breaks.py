"""A line break in a file or folder name ends an Ex command early: what follows it in the name is run (review: TEL-14,
TREE-6). Sessions, which keep such a command line in a file, are in test_line_breaks_sessions.py.

The name (hostile.BREAK) needs no backtick: only the line break is at work.
"""
import os

from drive import HOME, Nvim, git, workdir, write
from hostile import _markers, SCREEN, Trap, assert_nothing_ran, repository, select, tree_line
from test_line_breaks_sessions import edit, forget_sessions, lua_string, quit_editor, restore_every_way, trap

REFUSED = "a line break in a name"  # what fnameescape() says


# The functions which the plugins build commands with ------------------------------------------------------------------
def test_a_name_with_a_line_break_is_not_escaped():
    with Nvim(cwd=workdir("break"), settle=4) as nvim:
        for name in ("a\nb", "a\rb", "/w/a\n/b"):
            ok = nvim.lua(f"return pcall(vim.fn.fnameescape, {lua_string(name)})")
            assert ok is False, repr(name)
        assert nvim.lua("return vim.fn.fnameescape('a b|c')") == "a\\ b\\|c"


def test_completion_leaves_the_name_out():
    folder = workdir("break")
    bad = trap(folder)
    write(bad.path, "hostile\n")
    write(os.path.join(folder, "nice.txt"), "text\n")
    with Nvim(cwd=folder, settle=4) as nvim:
        assert nvim.lua("return vim.fn.getcompletion('e n', 'cmdline')") == ["nice.txt"]
        nvim.send(":e n", 1.5)
        nvim.send("\t", 1.5)
        line = nvim.lua("return vim.fn.getcmdline()")
        nvim.send("\x03")
        messages = nvim.messages()

    assert line == "e nice.txt", (line, messages)
    assert "Error" not in messages, messages
    assert_nothing_ran([bad])


# Pickers ---------------------------------------------------------------------------------------------------------------
# <CR>, a new tab, and the splits of this config
KEYS = {"enter": "\r", "tab": "\x14", "vsplit": "\x16s", "split": "\x13p"}


def reached(nvim: Nvim, bad: Trap) -> str:
    """The messages, which say that the name got as far as fnameescape()."""
    assert_nothing_ran([bad])
    nvim.send("\r", 1)  # a long error waits for <CR>
    return nvim.messages()


def picker_route(setup, start: str, value: str):
    """Open the picker with each key on the hostile entry. "setup" makes (cwd, trap, lua to run first)."""
    for name, keys in KEYS.items():
        folder, bad, code = setup()
        with Nvim(cwd=folder, settle=4) as nvim:
            if code:
                nvim.lua(code)
            nvim.send(start, 3)
            select(nvim, value(bad))
            nvim.send(keys, 3)
            messages = reached(nvim, bad)
        assert REFUSED in messages, (name, messages)


def test_recent_files():
    def setup():
        folder = workdir("recent")
        bad = trap(folder)
        write(bad.path, "hostile\n")
        return folder, bad, f"vim.v.oldfiles = {{ {lua_string(bad.path)} }}"

    picker_route(setup, " ffb", lambda bad: bad.path)


def test_git_status():
    def setup():
        folder = workdir("status")
        bad = trap(folder)
        repository(folder)
        write(bad.path, "hostile\n")
        return folder, bad, None

    picker_route(setup, " fgs", lambda bad: bad.path)


def test_file_browser():
    def setup():
        folder = workdir("browser")
        bad = trap(folder)
        write(bad.path, "hostile\n")
        return folder, bad, None

    picker_route(setup, ":Telescope file_browser\r", lambda bad: bad.path)


def test_project_picker_open_in_tab():
    parent = os.path.join(HOME, "src", f"breaks-{next(_markers)}")
    bad = trap(parent)
    git(bad.folder(), "init", "-q")
    with Nvim(cwd=workdir("picker"), settle=4) as nvim:
        nvim.send(" fp", 3)
        select(nvim, bad.path)
        nvim.send("\x14", 3)
        reached(nvim, bad)
        quit_editor(nvim)
    assert_nothing_ran([bad])


def test_project_picker_enter_then_quit():
    forget_sessions()
    parent = os.path.join(HOME, "src", f"breaks-{next(_markers)}")
    bad = trap(parent)
    git(bad.folder(), "init", "-q")
    for keys in ("\r", "\x02", "\x10", "\x13"):
        with Nvim(cwd=workdir("picker"), settle=4) as nvim:
            nvim.send(" fp", 3)
            select(nvim, bad.path)
            nvim.send(keys, 3)
            assert nvim.lua("return vim.uv.cwd()") == bad.path, nvim.messages()
            quit_editor(nvim)
        assert_nothing_ran([bad])
    restore_every_way(bad.path, (" ps", "s"))
    assert_nothing_ran([bad])


def test_diagnostics_picker():
    for name, keys in KEYS.items():
        folder = workdir("diagnostics")
        bad = trap(folder)
        write(bad.path, "hostile\n")
        write(os.path.join(folder, "a.txt"), "text\n")
        with Nvim("a.txt", cwd=folder, settle=4) as nvim:
            # a diagnostic of a buffer which is not loaded: the picker edits it by name
            nvim.lua(f"""
                local buf = vim.fn.bufadd({lua_string(bad.path)})
                vim.diagnostic.set(vim.api.nvim_create_namespace("t"), buf, {{ {{ lnum = 0, col = 0, message = "m" }} }})
            """)
            nvim.send("\x1b1", 3)  # <M-1>
            nvim.send(keys, 3)
            reached(nvim, bad)
            quit_editor(nvim)
        assert_nothing_ran([bad])


# The tree --------------------------------------------------------------------------------------------------------------
def test_tree_keys_on_a_file():
    for keys in (" et", "\r", "\t", " evs", " esp", "\x1b\r"):
        folder = workdir("tree")
        bad = trap(folder)
        write(bad.path, "hostile\n")
        with Nvim(cwd=folder, settle=4) as nvim:
            nvim.send("\x02", 2)
            tree_line(nvim, bad.name)
            nvim.send(keys, 3)
            reached(nvim, bad)
            quit_editor(nvim)
        assert_nothing_ran([bad])
        if keys == "\r":  # restored after a quit with the file open
            restore_every_way(folder, (" ps", "s"))
            assert_nothing_ran([bad])


def test_tree_change_into_a_folder():
    folder = workdir("tree")
    bad = trap(folder)
    write(os.path.join(bad.folder(), "inside.txt"), "text\n")
    # "lcd <folder>/n\" is what the first line of the command asks for: with that folder there, the rest runs
    os.makedirs(os.path.join(folder, "n\\"))
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.send("\x02", 2)
        tree_line(nvim, bad.name)
        nvim.send("i", 3)
        messages = reached(nvim, bad)
        quit_editor(nvim)

    assert_nothing_ran([bad])
    assert REFUSED in messages, messages


# What happens by itself: the tree follows the file and the folder -------------------------------------------------------
def test_tree_open_beside_a_hostile_folder():
    folder = workdir("tree")
    bad = trap(folder)
    write(os.path.join(bad.folder(), "inside.txt"), "text\n")
    os.makedirs(os.path.join(folder, "n\\"))
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.send("\x02", 2)
        nvim.send("\x17l", 0.5)
        nvim.lua(edit(os.path.join(bad.path, "inside.txt")))
        nvim.send("\r", 2)
        nvim.send("\x1b\x02", 1)  # <C-M-b>: find the file in the tree
        nvim.send("\x1b\x02", 2)
        nvim.send("\r", 1)
        quit_editor(nvim)

    assert_nothing_ran([bad])


def test_started_inside_a_hostile_folder():
    folder = workdir("tree")
    bad = trap(folder)
    write(os.path.join(bad.folder(), "inside.txt"), "text\n")
    os.makedirs(os.path.join(folder, "n\\"))
    with Nvim("inside.txt", cwd=bad.path, settle=4) as nvim:
        nvim.send("\x02", 2)
        nvim.send("\r", 1)
        nvim.send("\x02", 1)
        screen = nvim.lua(SCREEN)
        quit_editor(nvim)

    assert_nothing_ran([bad])
    assert "inside.txt" in screen or "text" in screen, screen


# Routes which name the file without a command line of their own ----------------------------------------------------------
def test_quickfix_list():
    folder = workdir("quickfix")
    bad = trap(folder)
    write(bad.path, "hostile\n")
    write(os.path.join(folder, "a.txt"), "text\n")
    with Nvim("a.txt", cwd=folder, settle=4) as nvim:
        nvim.lua(f"vim.fn.setqflist({{ {{ filename = {lua_string(bad.path)}, lnum = 1 }} }}) vim.cmd.copen()")
        nvim.send("\r", 2)
        name = nvim.lua("return vim.api.nvim_buf_get_name(0)")
        quit_editor(nvim)

    assert_nothing_ran([bad])
    assert name == bad.path, name


def test_git_signs_and_dashboard_in_a_hostile_repository():
    bad = trap()
    repository(bad.folder())
    with Nvim(cwd=bad.path, settle=5) as nvim:  # the start screen, with the heatmap of the repository
        assert nvim.lua("return vim.bo.filetype") == "dashboard"
        quit_editor(nvim)
    assert_nothing_ran([bad])

    with Nvim("a.txt", cwd=bad.path, settle=5) as nvim:
        for command in ("diffthis", "show"):
            nvim.send(f":Gitsigns {command}\r", 3)
            nvim.send("\r", 1)
        quit_editor(nvim)
    assert_nothing_ran([bad])
