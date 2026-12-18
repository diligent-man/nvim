"""A name completed into a command which the shell runs is escaped for the shell, as Neovim's own <Tab> does it
(review: completion.md, CMP-10).

Stock Neovim (--clean) is the reference: the same keys are typed into both.
"""
import os
import time

from drive import ESC, Nvim, workdir, write

CTRL_C = "\x03"

# Between them: every character which means something to a shell or to an Ex command
NAMES = [
    "zz;&|()<> '\"$`*?[x]{y}#%!a",
    "zz;b",
    "zz&c",
    "zz(d)",
    "zz<>e",
    "zz\\f",
    "zz=~^}]:,@+-g",
]
HOSTILE = "zz;a(b)>c&d e"

# Commands whose file arguments reach a shell, in their short, modified and ranged forms (not ":g" and ":s":
# blink.cmp completes nothing there)
SHELL_FORMS = [
    ":!cat ", ":! cat ", ":te cat ", ":ter cat ", ":terminal cat ", ":terminal! cat ", ":sil !cat ", ":sil! !cat ",
    ":silent !cat ", ":vert term cat ", ":tab ter cat ", ":botright vert term cat ", ":%!sort ", ":.!cat ",
    ":1,1!cat ", ":$!cat ", ":+1!cat ", ":/x/!cat ", ":'a,'b!cat ", ":'<,'>!cat ", ":r !cat ", ":r!cat ",
    ":r! cat ", ":read !cat ", ":$r !cat ", ":w !cat ", ":write !cat ", ":2,3w !cat ", ":!!cat ",
    ":keepj keepalt !cat ", ":  :  !cat ", ":noa sil keepm !cat ", ":confirm !cat ", ":unsilent !cat ",
    ":verbose 3 term cat ", ":filter /x/ !cat ", ":windo !cat ", ":argdo sil !cat ", ":bufdo !cat ",
    ":tabdo !cat ", ":cdo !cat ", ":com X !cat ", ":au User X !cat ",
    ":!cat a | cat ", ":!cat a;cat ", ":wq | !cat ", ":e x|!cat ", ":!grep -e 'a b' ",
]
# Commands where Neovim adds no shell escaping: they stay as they are
OTHER_FORMS = [":e ", ":sp ", ":w ", ":w! ", ":r ", ":make ", ":grep x ", ":lgrep x ", ":lmake ", ":hide edit "]

# What both editors need for the ranges
PREPARE = """
    vim.cmd("enew")
    vim.api.nvim_buf_set_lines(0, 0, -1, false, { "x", "x", "x" })
    vim.bo.modified = false
    vim.fn.setpos("'a", { 0, 1, 1, 0 })
    vim.fn.setpos("'b", { 0, 2, 1, 0 })
"""


def names_folder(names: list) -> str:
    """A folder with a sub folder "d<n>" for each name, which holds only that file."""
    folder = workdir("shell")
    for number, name in enumerate(names):
        write(os.path.join(folder, f"d{number}", name), "x\n")
    return folder


def command_line(nvim: Nvim) -> str:
    return nvim.expr("getcmdline()")


def complete(nvim: Nvim, typed: str, wait: float) -> str:
    """Type a command line, press <Tab>, and return what it holds then (without the ":")."""
    nvim.send(typed, 0.3)
    nvim.send("\t", 0.1)
    end = time.time() + wait
    line = command_line(nvim)
    while line == typed[1:] and time.time() < end:
        time.sleep(0.1)
        line = command_line(nvim)
    time.sleep(0.1)
    line = command_line(nvim)
    nvim.send(CTRL_C, 0.3)
    return line


def inserted(folder: str, lines: list, stock: bool) -> list:
    args = ["--clean"] if stock else []
    with Nvim(*args, cwd=folder, settle=1 if stock else 4) as nvim:
        nvim.lua(PREPARE)
        nvim.send("ggVj")  # sets '< and '>
        nvim.send(ESC)
        return [complete(nvim, line, 0.3 if stock else 1.5) for line in lines]


def compare(folder: str, lines: list):
    expected = inserted(folder, lines, stock=True)
    got = inserted(folder, lines, stock=False)
    different = [f"{line!r}: stock {a!r}, here {b!r}" for line, a, b in zip(lines, expected, got) if a != b]
    assert not different, "\n".join(different)


def test_every_character():
    folder = names_folder(NAMES)
    forms = [":!cat ", ":te cat ", ":r !cat ", ":w !cat "]
    compare(folder, [f"{form}d{number}/zz" for form in forms for number in range(len(NAMES))])


def test_every_form():
    folder = names_folder([HOSTILE])
    lines = [form + "d0/zz" for form in SHELL_FORMS]
    compare(folder, lines)
    # the comparison means something: stock does escape, and it did complete
    stock = inserted(folder, [":!cat d0/zz"], stock=True)
    assert stock == ["!cat d0/zz\\;a\\(b\\)\\>c\\&d\\ e"], stock


def test_commands_without_shell_escaping_are_unchanged():
    folder = names_folder([HOSTILE, "zz;b"])
    compare(folder, [f"{form}d{number}/zz" for form in OTHER_FORMS for number in (0, 1)])


def test_the_command_itself():
    # the first word after ":!" is completed as a program: the same escaping, and "./" is not doubled
    folder = workdir("program")
    write(os.path.join(folder, HOSTILE), "#!/bin/sh\n")
    os.chmod(os.path.join(folder, HOSTILE), 0o755)
    compare(folder, [":!./zz", ":te ./zz", ":sil !./zz", ":r !./zz", ":!$PWD/zz", f":!{folder}/zz", ":!zzz"])


def test_nothing_runs():
    folder = workdir("run")
    markers, lines = [], []
    for number, form in enumerate([":!cat ", ":terminal cat ", ":sil !cat ", ":r !cat ", ":w !cat ", ":te ./"]):
        marker = f"PWNED_SHELL_{number}"
        markers.append(os.path.join(folder, marker))
        for index, text in enumerate((f"zz;id>{marker}", f"zz&id>{marker}", f"zz(id>{marker})")):
            sub = f"d{number}{index}"
            if form == ":te ./":
                path = write(os.path.join(folder, sub, text), "#!/bin/sh\n")
                os.chmod(path, 0o755)
                lines.append((f":te ./{sub}/zz", markers[-1]))
                lines.append((f":!./{sub}/zz", markers[-1]))
            else:
                write(os.path.join(folder, sub, text), "x\n")
                lines.append((f"{form}{sub}/zz", markers[-1]))

    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.lua("vim.o.more = false")
        for line, _ in lines:
            nvim.lua("vim.cmd('silent! only') vim.cmd('enew!')")
            nvim.send(line, 0.3)
            nvim.send("\t", 1)
            nvim.send("\r", 1)
            nvim.send("\x1c\x0e", 0.2)  # out of a terminal
            nvim.send(ESC, 0.2)

    ran = [os.path.join(root, name) for root, _, names in os.walk(folder)
           for name in names if name.startswith("PWNED_SHELL_") and "id>" not in name]
    assert not ran, ran


def test_command_line_window():
    folder = names_folder([HOSTILE])
    with Nvim(cwd=folder, settle=4) as nvim:
        nvim.lua("vim.cmd('enew')")
        nvim.send("q:", 1)
        nvim.send("i!cat d0/zz", 2)
        nvim.send("\t", 1)
        line = nvim.lua("return vim.api.nvim_get_current_line()")

    assert line == "!cat d0/zz\\;a\\(b\\)\\>c\\&d\\ e", line


def test_prompts_are_left_as_stock():
    # Neovim adds nothing for a shell in a prompt of input(), and a prompt for a file name gets no "\\"
    folder = names_folder(["zz;b&c"])
    for stock in (True, False):
        with Nvim(*(["--clean"] if stock else []), cwd=folder, settle=1 if stock else 4) as nvim:
            for completion in ("file", "shellcmdline"):
                nvim.send(f":call input('> ', '', '{completion}')\r", 0.5)
                nvim.send("d0/zz", 0.5)
                nvim.send("\t", 1.5)
                line = command_line(nvim)
                nvim.send(CTRL_C)
                if completion == "file":
                    assert line == "d0/zz;b&c", (stock, line)
