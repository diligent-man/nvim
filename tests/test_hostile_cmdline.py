"""Names and words which the command line's shorthands stand for are data while they are typed (review: completion.md,
CMP-6): blink.cmp completes every key, and Neovim's file completion runs the backticks in what "%", "#" and "<...>"
expand to. Only typing: no <Tab>, no <CR> behind the text under test.

blink.cmp escapes "#" and "<" on a command line without a "%" in it, but not on one with a "%", nor in a prompt.
"""
import os

from drive import ESC, Nvim, workdir, write
from hostile import TYPED_SHAPES, Trap, assert_nothing_ran

CTRL_C = "\x03"


def hostile_folder() -> Trap:
    trap = Trap("backticks")
    write(os.path.join(trap.folder(), "a.txt"), "text\n")
    write(os.path.join(trap.folder(), "b.txt"), "text\n")
    return trap


# A prompt of input() which completes file names
def prompt(completion: str = "file") -> str:
    return f":lua vim.ui.input({{ prompt = '> ', completion = '{completion}' }}, function() end)\r"


def type_and_leave(nvim: Nvim, start: str, text: str, wait: float = 1.5):
    """Open a command line or prompt with the start keys, type the text, give the completion time, and abandon it."""
    nvim.send(start, 1)
    nvim.send(text, wait)
    nvim.send(CTRL_C, 0.5)


def test_typed_command_lines():
    trap = hostile_folder()
    with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
        for text in ("e %:p:h/", "w %:p:h/", "cd %:p:h/", "set path=%:p:h/", "!ls %:p:h/", "r !cat %:p:h/"):
            type_and_leave(nvim, ":", text)
        type_and_leave(nvim, " wvS", " %:p:h/")  # a mapping which leaves ":vsp" on the command line
        nvim.lua("vim.cmd.edit('b.txt')")  # "a.txt" becomes the alternate file
        for text in ("e #:p:h/", "!diff % #:p:h/", "!diff % #1:p:h/", "!ls % ##"):
            type_and_leave(nvim, ":", text)

    assert_nothing_ran([trap])


def test_relative_name_from_the_parent_folder():
    trap = hostile_folder()
    with Nvim(os.path.join(trap.name, "a.txt"), cwd=trap.root, settle=4) as nvim:
        type_and_leave(nvim, ":", "e %:h/")

    assert_nothing_ran([trap])


def test_old_files():
    trap = hostile_folder()
    with Nvim(cwd=workdir("cmdline"), settle=4) as nvim:
        nvim.lua(f"vim.v.oldfiles = {{ [==[{trap.path}/a.txt]==] }}")
        type_and_leave(nvim, ":", "!ls % #<1:p:h/")
        type_and_leave(nvim, prompt(), "#<1:p:h/")

    assert_nothing_ran([trap])


def test_unnamed_buffer():
    # "%" is empty there, and Neovim still makes the current folder of "%:p:h" (CMP-9)
    trap = hostile_folder()
    for start in (None, "n", ":enew\r"):  # the start screen, "New File" on it, a new buffer
        with Nvim(cwd=trap.path, settle=4) as nvim:
            if start:
                nvim.send(start, 1)
            for text in ("e %:p:h/", "w %:p/", "!ls %:p:h/", "e #:p:h/"):
                type_and_leave(nvim, ":", text)
            type_and_leave(nvim, prompt(), "%:p:h/")

    assert_nothing_ran([trap])


def test_old_files_counted_from_the_end():
    # "#<-1" counts the old files from the end (CMP-9)
    trap = hostile_folder()
    folder = workdir("cmdline")
    plain = write(os.path.join(folder, "plain.txt"), "text\n")
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.lua(f"vim.v.oldfiles = {{ [==[{trap.path}/a.txt]==], [==[{plain}]==] }}")
        for text in ("e #<-1/", "e #<-1:p:h/", "!ls % #<-1:h/"):
            nvim.lua(f"vim.fn.getcompletion([==[{text}]==], 'cmdline')")
        type_and_leave(nvim, prompt(), "#<-1/")

    assert_nothing_ran([trap])


def test_unnamed_buffer_still_completes_an_ordinary_folder():
    folder = workdir("cmdline")
    write(os.path.join(folder, "zulu.txt"), "text\n")
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.lua("vim.cmd('enew')")
        found = nvim.lua("return vim.fn.getcompletion('e %:p:h/zu', 'cmdline')")

    assert found == [f"{folder}/zulu.txt"], found


def test_word_under_the_cursor():
    # <cWORD> is text of the file which is open
    folder = workdir("cword")
    trap = Trap("backticks", folder)
    write(os.path.join(folder, "notes.txt"), f"`id>{trap.marker}`\n")
    with Nvim("notes.txt", cwd=folder, settle=4) as nvim:
        # "/" asks for completions again, ">" does not
        type_and_leave(nvim, ":", "e <cWORD>/")
        type_and_leave(nvim, ":", "!grep -r % <cWORD>/")
        type_and_leave(nvim, prompt(), "<cWORD>/")

    assert_nothing_ran([trap])


def test_command_line_window():
    trap = hostile_folder()
    with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
        # there "#" is the file the window was opened from
        for text in ("e #:p:h/", "!diff % #:p:h/"):
            nvim.send("q:", 1)
            nvim.send("i")
            nvim.send(text, 1.5)
            nvim.send(ESC)
            nvim.send(":quit\r", 0.5)

    assert_nothing_ran([trap])


def test_prompts_with_file_completion():
    trap = hostile_folder()
    with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
        for completion in ("file", "dir"):
            type_and_leave(nvim, prompt(completion), "%:p:h/")
        type_and_leave(nvim, ":call input('> ', '', 'file')\r", "%:p:h/")
        nvim.lua("vim.cmd.edit('b.txt')")
        type_and_leave(nvim, prompt(), "#:p:h/")

    assert_nothing_ran([trap])


def test_search_line():
    trap = hostile_folder()
    with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
        type_and_leave(nvim, "/", "%:p:h/")
        type_and_leave(nvim, "?", "%:p:h/")

    assert_nothing_ran([trap])


def test_shorthands_still_complete_ordinary_names():
    folder = workdir("cmdline")
    write(os.path.join(folder, "a.txt"), "text\n")
    write(os.path.join(folder, "zulu.txt"), "text\n")
    with Nvim("a.txt", cwd=folder, settle=4) as nvim:
        nvim.send(":", 0.5)
        nvim.send("e %:p:h/zu", 1.5)
        nvim.send("\t", 1.5)
        line = nvim.lua("return vim.fn.getcmdline()")
        nvim.send(CTRL_C, 0.5)

    assert line == f"e {folder}/zulu.txt", line


# The names of the files and of the text, typed or inserted by the user: "<C-r>%", "<C-r><C-a>", by hand, mid-line ------
LEFT = "\x1b[D"
RIGHT = "\x1b[C"
CTRL_B = "\x02"
CTRL_R = "\x12"
CTRL_A = "\x01"
CTRL_V = "\x16"


def literally(text: str) -> str:
    """What to type for a text: a line break is typed with <C-v>, else it would run the command line."""
    return text.replace("\n", CTRL_V + "\n")


def test_name_of_the_open_file_in_the_command_line():
    # ":grep " and "<C-r>%": the name of the file which is open lands in the text, and blink.cmp completes the next key
    traps = [Trap(shape) for shape in TYPED_SHAPES]
    for trap in traps:
        write(trap.path, "text\n")
        write(os.path.join(trap.root, "other.txt"), "text\n")
        with Nvim(trap.name, cwd=trap.root, settle=4) as nvim:
            for command in (":grep ", ":e "):
                type_and_leave(nvim, command, CTRL_R + "%x", 1)
                type_and_leave(nvim, command, CTRL_R + "%/", 1)
            nvim.lua("vim.cmd.edit('other.txt')")  # the name becomes the alternate file
            for command in (":grep ", ":e "):
                type_and_leave(nvim, command, CTRL_R + "#x", 1)
                type_and_leave(nvim, command, CTRL_R + "#/", 1)

    assert_nothing_ran(traps)


def test_name_in_the_text_in_the_command_line():
    # "<C-r><C-a>": the WORD under the cursor, which is the name in the text of the file
    traps = [Trap(shape) for shape in TYPED_SHAPES]
    for trap in traps:
        first = trap.name.split("\n")[0]
        write(os.path.join(trap.root, "notes.txt"), first + "\n")
        with Nvim("notes.txt", cwd=trap.root, settle=4) as nvim:
            for command in (":grep ", ":e "):
                type_and_leave(nvim, command, CTRL_R + CTRL_A + "x", 1)
                type_and_leave(nvim, command, CTRL_R + CTRL_A + "/", 1)

    assert_nothing_ran(traps)


def test_name_typed_by_hand():
    traps = [Trap(shape) for shape in TYPED_SHAPES]
    for trap in traps:
        with Nvim(cwd=trap.root, settle=4) as nvim:
            for command in (":grep ", ":e "):
                type_and_leave(nvim, command, literally(trap.name), 1)
                type_and_leave(nvim, command, literally(trap.name) + "/", 1)

    assert_nothing_ran(traps)


def test_name_typed_in_the_middle_of_the_line():
    traps = [Trap(shape) for shape in TYPED_SHAPES]
    for trap in traps:
        with Nvim(cwd=trap.root, settle=4) as nvim:
            for command in (":grep -n  tail", ":e a  b"):
                nvim.send(command, 1)
                nvim.send(CTRL_B + RIGHT * len(command.split("  ")[0]), 0.5)
                nvim.send(literally(trap.name), 1)
                nvim.send(CTRL_C, 0.5)

    assert_nothing_ran(traps)


def test_completion_asked_for_directly():
    # What blink.cmp does on every key, with the names as the text: anywhere in it, and at the start of an argument
    traps = [Trap(shape) for shape in TYPED_SHAPES]
    with Nvim(cwd=workdir("direct"), settle=4) as nvim:
        for trap in traps:
            write(trap.path, trap.name.split("\n")[0] + "\n")
            # the name is the current file, and what is under the cursor: "%", "<cfile>", "<cword>" stand for it
            nvim.lua(f"vim.cmd.edit({{ [==[{trap.path}]==], magic = {{ file = false, bar = false }} }}) return true")
            for text in (f"e {trap.path}", f"e {trap.path}/", f"e {trap.name}", f"e a{trap.name}/", trap.name):
                for kind in ("cmdline", "file", "dir"):
                    nvim.lua(f"pcall(vim.fn.getcompletion, [==[{text}]==], [==[{kind}]==]) return true")

    assert_nothing_ran(traps)
