"""A session file which holds a name with a line break runs the rest of it when it is restored (review: SES-8, SES-9).

The name (hostile.BREAK) needs no backtick: only the line break is at work. The other routes of such a name are in
test_line_breaks.py.
"""
import contextlib
import os
import shutil
import time

from drive import ESC, STATE, Nvim, read, workdir, write
from hostile import SCREEN, Trap, assert_nothing_ran
from test_hostile_agent import agent_edit

SESSIONS = os.path.join(STATE, "sessions")
REFUSED = "a line break in a name"  # what fnameescape() says
NOT_SAVED = b"Session not saved"


def trap(parent: str = None) -> Trap:
    return Trap("line_break", parent)


def forget_sessions():
    shutil.rmtree(SESSIONS, ignore_errors=True)


def session_of(folder: str) -> str:
    """The session file of a folder, as persistence names it."""
    return os.path.join(SESSIONS, folder.replace("/", "%") + ".vim")


def all_sessions() -> dict:
    if not os.path.isdir(SESSIONS):
        return {}
    return {name: read(os.path.join(SESSIONS, name)) for name in os.listdir(SESSIONS)}


def quit_editor(nvim: Nvim):
    nvim.send(ESC)
    nvim.send(":qa!\r", 2)
    assert nvim.exited(), nvim.output[-2000:]


def restore_every_way(folder: str, every: tuple = (" ps", " pl", " pS", "s")) -> list:
    """Restore with each key; returns (key, current buffer, messages).

    Each time with the sessions as they are now: an editor which is closed saves its own over them.
    """
    saved = all_sessions()
    results = []
    for keys in every:
        for name, text in saved.items():
            write(os.path.join(SESSIONS, name), text)
        with Nvim(cwd=folder, settle=4) as nvim:
            nvim.send(keys, 2)
            if keys == " pS":
                nvim.send("1\r", 3)
            results.append((keys, nvim.lua("return vim.api.nvim_buf_get_name(0)"), nvim.messages()))
    return results


@contextlib.contextmanager
def ordinary_session():
    """A folder with a saved ordinary session; yields (folder, its file)."""
    forget_sessions()
    folder = workdir("ordinary")
    write(os.path.join(folder, "a.txt"), "text\n")
    with Nvim("a.txt", cwd=folder, settle=4) as nvim:
        quit_editor(nvim)
    assert os.path.exists(session_of(folder))
    yield folder, os.path.join(folder, "a.txt")


def lua_string(text: str) -> str:
    return '"' + "".join(f"\\{byte:03d}" for byte in text.encode()) + '"'


# Sessions --------------------------------------------------------------------------------------------------------------
def test_quit_in_a_folder():
    forget_sessions()
    bad = trap()
    with Nvim(cwd=bad.folder(), settle=4) as nvim:
        quit_editor(nvim)
        output = bytes(nvim.output)

    assert_nothing_ran([bad])
    assert NOT_SAVED in output, output[-3000:]
    assert not all_sessions(), all_sessions()

    restore_every_way(bad.path, (" ps", "s"))
    assert_nothing_ran([bad])


def test_quit_with_the_name_open():
    # in each place which a session file holds: a buffer, the folder of a window, of a tab page and of the editor
    places = {
        "buffer": "vim.cmd.badd({{ {file}, magic = {{ file = false, bar = false }} }})",
        "window folder": "vim.fn.chdir({folder}, 'window')",
        "tab page folder": "vim.fn.chdir({folder}, 'tabpage')",
        "editor folder": "vim.fn.chdir({folder}, 'global')",
    }
    for place, code in places.items():
        with ordinary_session() as (folder, opened):
            before = all_sessions()
            bad_folder, bad_file = trap(folder), trap(folder)
            bad_folder.folder()
            write(bad_file.path, "hostile\n")
            with Nvim("a.txt", cwd=folder, settle=4) as nvim:
                nvim.lua(code.format(file=lua_string(bad_file.path), folder=lua_string(bad_folder.path)))
                quit_editor(nvim)
                output = bytes(nvim.output)

            assert_nothing_ran([bad_folder, bad_file])
            assert NOT_SAVED in output, (place, output[-3000:])
            # the session saved before is kept as it was, and it can be restored
            assert all_sessions() == before, (place, all_sessions())
            for keys, name, messages in restore_every_way(folder, (" ps", " pl")):
                assert name == opened, (place, keys, name, messages)
            assert_nothing_ran([bad_folder, bad_file])


def test_file_given_to_the_editor():
    forget_sessions()
    folder = workdir("break")
    bad = trap(folder)
    write(bad.path, "hostile\n")
    with Nvim(bad.name, cwd=folder, settle=4) as nvim:
        quit_editor(nvim)
        output = bytes(nvim.output)

    assert_nothing_ran([bad])
    assert NOT_SAVED in output and not all_sessions(), all_sessions()
    restore_every_way(folder, (" ps", "s"))
    assert_nothing_ran([bad])


# Sessions which were written before this was fixed (or by ":mksession") ------------------------------------------------
def stock_session(folder: str, commands: str, into: str):
    """Write a session with stock Neovim, which puts a line break of a name into it."""
    with Nvim("--clean", cwd=folder, settle=1) as nvim:
        nvim.lua(f"""
            {commands}
            vim.o.sessionoptions = "blank,buffers,curdir,folds,help,tabpages,winsize,terminal"
            vim.fn.mkdir(vim.fs.dirname({lua_string(into)}), "p")
            vim.api.nvim_cmd({{ cmd = "mksession", bang = true, args = {{ {lua_string(into)} }},
                magic = {{ file = false, bar = false }} }}, {{}})
        """)


def edit(path: str) -> str:
    return f"vim.cmd.edit({{ {lua_string(path)}, magic = {{ file = false, bar = false }} }})"


def test_old_session_is_refused():
    # the control: stock Neovim runs the name when it sources such a file
    folder = workdir("old")
    control = trap(folder)
    write(control.path, "hostile\n")
    stock_session(folder, edit(control.path), os.path.join(folder, "control.vim"))
    with Nvim("--clean", cwd=folder, settle=1) as nvim:
        nvim.send(":silent! source control.vim\r", 2)
    assert control.fired()

    for place in ("file", "folder"):
        forget_sessions()
        folder = workdir("old")
        bad = trap(folder)
        if place == "file":
            write(bad.path, "hostile\n")
            stock_session(folder, edit(bad.path), session_of(folder))
        else:
            stock_session(folder, f"vim.fn.chdir({lua_string(bad.folder())}, 'window')", session_of(folder))
        results = restore_every_way(folder)

        assert_nothing_ran([bad])
        for keys, name, messages in results:
            assert "Session not restored" in messages, (place, keys, name, messages)


def test_old_session_of_a_sibling_folder_is_refused():
    # A session sources "<its name>x.vim" at the end: the session of the folder "p" reads the one of "px"
    forget_sessions()
    root = workdir("sibling")
    folder = os.path.join(root, "p")
    write(os.path.join(folder, "a.txt"), "text\n")
    write(os.path.join(root, "px", "b.txt"), "text\n")
    bad = trap(os.path.join(root, "px"))
    write(bad.path, "hostile\n")
    stock_session(folder, edit(os.path.join(folder, "a.txt")), session_of(folder))
    stock_session(os.path.join(root, "px"), edit(bad.path), session_of(os.path.join(root, "px")))

    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.send(" ps", 3)
        messages = nvim.messages()

    assert_nothing_ran([bad])
    assert "Session not restored" in messages, messages


def test_a_session_with_lines_ending_in_pairs_of_backslashes_is_restored():
    # a backslash of a name is doubled in a session file: only an odd one out tells of a line break
    forget_sessions()
    folder = workdir("slashes")
    path = write(os.path.join(folder, "a.txt"), "text\n")
    stock_session(folder, edit(path), session_of(folder))
    with open(session_of(folder), "a") as session:
        session.write('" a comment which ends in two backslashes \\\\\n')
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.send(" ps", 3)
        name, messages = nvim.lua("return vim.api.nvim_buf_get_name(0)"), nvim.messages()

    assert name == path and "Session not restored" not in messages, (name, messages)


# A session is named after the whole path of its folder -----------------------------------------------------------------
def deep(total: int, part: str) -> str:
    """A folder whose session file name takes "total" bytes."""
    folder = workdir("deep")
    while True:
        left = total - len(".vim") - len(folder.encode())  # for "/" and a name, again and again
        if left == 0:
            break
        size = min(left - 1, 100)
        if left - 1 - size == 1:  # no room for another "/" and name behind this one
            size -= 1
        unit = len(part.encode())
        folder = os.path.join(folder, part * (size // unit) + "x" * (size % unit))
    os.makedirs(folder, exist_ok=True)
    assert len((folder.replace("/", "%") + ".vim").encode()) == total, (total, folder)
    return folder


def test_session_name_too_long_for_a_file():
    for total, part, saved in ((255, "d", True), (256, "d", False), (300, "é", False)):
        forget_sessions()
        folder = deep(total, part)
        with Nvim(cwd=folder, settle=4) as nvim:
            quit_editor(nvim)
            output = bytes(nvim.output)

        assert os.path.exists(session_of(folder)) if saved else not all_sessions(), (total, all_sessions())
        assert (NOT_SAVED in output) is not saved, (total, output[-3000:])
        assert b"E190" not in output and b"E95" not in output, output[-3000:]
        if not saved:
            with Nvim(cwd=folder, settle=4) as nvim:
                nvim.send(" ps", 2)
                assert "Error" not in nvim.messages(), nvim.messages()


# The warning at quit is printed on a screen which is left at once: it is also given while Neovim runs (SES-10) --------
EARLY = "This session will not be saved"


def warnings(nvim: Nvim) -> int:
    return nvim.messages().count(EARLY)


def test_warned_as_soon_as_a_name_makes_the_session_unsavable():
    # found at startup: the folder, or a file given to the editor
    for place in ("folder", "file", "long folder"):
        forget_sessions()
        folder = workdir("early")
        if place == "folder":
            args, cwd = (), trap(folder).folder()
        elif place == "file":
            bad = trap(folder)
            write(bad.path, "hostile\n")
            args, cwd = (bad.name,), folder
        else:
            args, cwd = (), deep(300, "d")
        with Nvim(*args, cwd=cwd, settle=4) as nvim:
            assert warnings(nvim) == 1, (place, nvim.messages())


def test_warned_once_when_such_a_name_appears():
    places = {
        "buffer": "vim.cmd.badd({{ {file}, magic = {{ file = false, bar = false }} }})",
        "window folder": "vim.fn.chdir({folder}, 'window')",
        "tab page folder": "vim.fn.chdir({folder}, 'tabpage')",
        "editor folder": "vim.fn.chdir({folder}, 'global')",
        "long folder": "vim.fn.chdir({long}, 'global')",
    }
    for place, code in places.items():
        forget_sessions()
        folder = workdir("appears")
        write(os.path.join(folder, "a.txt"), "text\n")
        bad_folder, bad_file = trap(folder), trap(folder)
        bad_folder.folder()
        write(bad_file.path, "hostile\n")
        code = code.format(file=lua_string(bad_file.path), folder=lua_string(bad_folder.path),
                           long=lua_string(deep(300, "d")))
        with Nvim("a.txt", cwd=folder, settle=4) as nvim:
            assert warnings(nvim) == 0, nvim.messages()
            nvim.lua(code)
            time.sleep(1)
            screen = nvim.lua(SCREEN)
            assert EARLY in screen, (place, screen)
            nvim.lua(code.replace("badd", "edit"))
            time.sleep(1)
            assert warnings(nvim) == 1, (place, nvim.messages())
        assert_nothing_ran([bad_folder, bad_file])


def test_no_early_warning_for_ordinary_names_or_a_stopped_session():
    forget_sessions()
    folder = workdir("quiet")
    for name in ("a.txt", "b b%.txt", "c.txt"):
        write(os.path.join(folder, name), "text\n")
    os.makedirs(os.path.join(folder, "sub"))
    bad = trap(folder)
    write(bad.path, "hostile\n")
    with Nvim("a.txt", cwd=folder, settle=4) as nvim:
        nvim.send(":badd b\\ b\\%.txt\r:e c.txt\r:cd sub\r", 1)
        assert warnings(nvim) == 0, nvim.messages()
        nvim.send(" pd", 1)  # this session is not to be saved anyway
        nvim.lua(f"vim.cmd.badd({{ {lua_string(bad.path)}, magic = {{ file = false, bar = false }} }})")
        time.sleep(1)
        assert warnings(nvim) == 0, nvim.messages()


# The chat --------------------------------------------------------------------------------------------------------------
def test_chat_edit_of_such_a_file():
    for answer in ("1", "2"):
        forget_sessions()
        folder = workdir("agent-break")
        write(os.path.join(folder, "open.txt"), "text\n")
        bad = trap(folder)
        write(bad.path, "old line\n")

        agent_edit(folder, bad.name, answer=answer, then=quit_editor)
        assert_nothing_ran([bad])
        restore_every_way(folder, (" ps", "s"))
        assert_nothing_ran([bad])
