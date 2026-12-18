"""Shared by the test_hostile_*.py files: the hostile names, their markers and the helpers to reach them.

Every payload only writes a marker file, holding the output of `id`, somewhere inside the sandbox. One test per route:
the keys are typed into the real editor, with names which an Ex command, expand() or a shell would run.
"""
import contextlib
import itertools
import os

from drive import HOME, WORK, Nvim, git, workdir, write


# A folder or file name can't hold "/", so a payload writes into the working folder of the shell which runs it
ALL_SHAPES = {
    "backticks": "bt`id>{}`",  # Ex file arguments and expand() run it through the shell
    "bar": "x|!id>{}",  # "|" starts the next Ex command
    "dollar": "d$(id>{})",  # a shell command substitution, also for expand()
    # What expand() makes of "%", "#" and "<...>" with the modifiers behind them (review v4, CMP-7): ":s" with
    # "\=" evaluates an expression, the others only give the shell something to run. Each at the start of the name
    # (where Neovim expands it itself) and behind other text (where a wrapper may)
    "expression": "a%:s+^+\\=system('id>{}')+",
    "expression_first": "%:s+^+\\=system('id>{}')+",
    "expression_word": "<cword>:s+^+\\=system('id>{}')+",
    "expression_alternate": "a#<1:s+^+\\=system('id>{0}')+<cfile>:gs?^?\\=system('id>{0}')?",
    # modifiers, a variable which is not set (a set one is taken for another folder), a substitution
    "modifiers": "m%:p:h`id>{0}`#<1:p$NO_SUCH_VARIABLE_ZZ$(id>{0})",
    "glob": "*[a-z]?{{x,y}}`id>{0}`",
}

# A line break ends a command in vim.cmd() and in a sourced file, so whatever follows one in a name is run there. Both
# names reach the tree, the pickers, git and the sessions, which show them as "\n" or quoted
LINE_BREAK = {"newline": "n\nbt`id>{}`"}  # for the routes of a typed or inserted text, which also run backticks
# Without a backtick, so that only the line break is at work (test_line_breaks.py). The Lua which follows it has no
# character that fnameescape() escapes; "--" leaves out what a command or a session puts behind the name
BREAK = {"line_break": "n\nlua(io.open)(string.char({codes}),string.char(119))--"}


def _shard() -> tuple:
    """The part of the names this sandbox walks ("0/1": all of them); tests/run.py splits the files over sandboxes."""
    index, count = os.environ.get("NVIM_TEST_SHARD", "0/1").split("/")
    return int(index), int(count)


def _part(shapes: dict) -> dict:
    index, count = _shard()
    return {shape: text for number, (shape, text) in enumerate(shapes.items()) if number % count == index}


# What the tests loop over: a part of ALL_SHAPES (a Trap can still be made of any of them)
SHAPES = _part(ALL_SHAPES)
# The same with the line break
TYPED_SHAPES = _part({**ALL_SHAPES, **LINE_BREAK})


def without(chars: str, shapes: dict = None) -> dict:
    """The shapes which have none of these characters. For a feature which can't carry such a name for a reason of its
    own, e.g. the sessions turn ":" and "\\" in a folder's name into "%", a markdown link ends at "#"."""
    return {shape: text for shape, text in (SHAPES if shapes is None else shapes).items()
            if not any(char in text for char in chars)}


_markers = itertools.count(1)


# The picker's entry whose value (or path) is _A, selected like with <C-j>
SELECT = """
    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
        if vim.bo[buf].filetype == "TelescopePrompt" then
            local picker = require("telescope.actions.state").get_current_picker(buf)
            local index = 0
            for entry in picker.manager:iter() do
                index = index + 1
                local value = entry.value
                if value == [==[%s]==] or entry.path == [==[%s]==] or value == [==[%s]==] .. "/" then
                    picker:set_selection(picker:get_row(index))
                    return true
                end
            end
        end
    end
"""

ENTRIES = """
    for _, buf in ipairs(vim.api.nvim_list_bufs()) do
        if vim.bo[buf].filetype == "TelescopePrompt" then
            local picker = require("telescope.actions.state").get_current_picker(buf)
            if picker and picker.manager then
                local values = {}
                for entry in picker.manager:iter() do
                    table.insert(values, entry.value)
                end
                if #values > 0 then
                    return values
                end
            end
        end
    end
"""

SCREEN = """
    vim.cmd("redraw!")
    local rows = {}
    for row = 1, vim.o.lines do
        local cells = {}
        for column = 1, vim.o.columns do
            table.insert(cells, vim.fn.screenstring(row, column))
        end
        table.insert(rows, table.concat(cells))
    end
    return table.concat(rows, "\\n")
"""


class Trap:
    """A hostile name, its folder, and the marker which appears when the name is run."""

    def __init__(self, shape: str, parent: str = None):
        self.marker = f"PWNED_{next(_markers)}"
        self.shape = shape
        codes = ",".join(str(ord(char)) for char in self.marker)
        self.name = {**ALL_SHAPES, **LINE_BREAK, **BREAK}[shape].format(self.marker, codes=codes)
        self.root = parent or workdir("trap")
        self.path = os.path.join(self.root, self.name)
        # "tcd <root>/x|!..." only gets to the second command when the first succeeds
        os.makedirs(os.path.join(self.root, "x"), exist_ok=True)

    def folder(self) -> str:
        os.makedirs(self.path, exist_ok=True)
        return self.path

    def fired(self) -> list:
        found = [os.path.join(HOME, self.marker)] if os.path.exists(os.path.join(HOME, self.marker)) else []
        for top in (WORK, os.path.join(HOME, "src"), "/tmp"):
            for folder, _, names in os.walk(top):
                if self.marker in names:
                    found.append(os.path.join(folder, self.marker))
        return found


def assert_nothing_ran(traps: list, errors: list = ()):
    ran = {trap.shape: trap.fired() for trap in traps if trap.fired()}
    assert not ran, f"a name ran a command: {ran}"
    assert not errors, errors


@contextlib.contextmanager
def noting(errors: list, trap: Trap):
    """Keep going with the next name, so that the markers of all of them are looked at."""
    try:
        yield
    except Exception as error:  # e.g. an error message waiting for <CR>, which blocks every query
        errors.append((trap.shape, f"{type(error).__name__}: {str(error)[:600]}"))


def select(nvim: Nvim, value: str):
    nvim.wait_for(SELECT % (value, value, value), timeout=15)


def cwd(nvim: Nvim) -> str:
    return nvim.lua("return vim.uv.cwd()")


def repository(path: str, branch: str = None, files: tuple = ("a.txt",)) -> str:
    """A repository with one commit and then a change in each file."""
    os.makedirs(path, exist_ok=True)
    git(path, "init", "-q")
    for name in files:
        write(os.path.join(path, name), "one\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "first commit")
    if branch:
        git(path, "checkout", "-q", "-b", branch)
    for name in files:
        write(os.path.join(path, name), "one\ntwo\n")
    return path


# The tree --------------------------------------------------------------------------------------------------------------
def tree_line(nvim: Nvim, name: str):
    """Put the tree's cursor on the line which shows the name."""
    # A backslash is special in a "\\V" pattern; nvim-tree shows a line break in a name as backslash and "n"
    shown = name.replace("\n", "\\n")
    nvim.wait_for(f"""
        return vim.bo.filetype == "NvimTree"
            and vim.fn.search("\\\\V" .. vim.fn.escape([==[{shown}]==], "\\\\"), "w") > 0
    """, timeout=15)


def tree_root(nvim: Nvim) -> str:
    return nvim.lua("return require('nvim-tree.api').tree.get_nodes().absolute_path")


def prompted(name: str) -> str:
    """How a prompt shows a name: a line break in it is a space (a command line has no line break)."""
    return name.replace("\n", " ")


# The tree's prompts are pre-filled with names, and file completion runs backticks --------------------------------------
def cmdline(nvim: Nvim) -> str:
    return nvim.lua("return vim.fn.getcmdline()")
