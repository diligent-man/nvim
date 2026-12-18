"""Names of folders and files are data, never commands: pickers which start a job or open a file (TEL-8, TEL-10).

The payloads and helpers are in hostile.py.
"""
import os

from drive import ESC, HOME, Nvim, git, workdir, write
from hostile import SHAPES, ENTRIES, Trap, assert_nothing_ran, noting, select, repository


# TEL-8: pickers which start a job in the current folder ---------------------------------------------------------------
def cwd_route(keys: str, expected: str):
    """Start in each hostile repository and check that the picker still lists what it should."""
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        repository(trap.folder())

    results, errors = [], []
    for trap in traps:
        with noting(errors, trap), Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
            nvim.send(keys, 3)
            results.append((trap, nvim.lua(ENTRIES) or [], nvim.messages()))

    assert_nothing_ran(traps, errors)
    for trap, values, messages in results:
        assert any(expected in str(value) for value in values), (trap.shape, values, messages)


def test_git_status_in_folder():
    cwd_route(" fgs", "a.txt")


def test_git_commits_in_folder():
    cwd_route(" fgc", "")


def test_git_buffer_commits_in_folder():
    cwd_route(" fgb", "")


def test_file_browser_in_folder():
    cwd_route(":Telescope file_browser\r", "a.txt")


def test_git_status_outside_a_repository():
    traps = [Trap(shape) for shape in SHAPES]
    errors = []
    for trap in traps:
        with noting(errors, trap), Nvim(cwd=trap.folder(), settle=4) as nvim:
            nvim.send(" fgs", 3)

    assert_nothing_ran(traps, errors)


def test_job_folder_below_home():
    """A "~" at the start of a job's folder still means the home folder."""
    folder = workdir("tilde")
    with Nvim(cwd=workdir("elsewhere"), settle=4) as nvim:
        result = nvim.lua(f"""
            require("telescope")
            local job = require("plenary.job"):new({{ command = "pwd", cwd = "~/{os.path.relpath(folder, HOME)}" }})
            return job:sync()
        """)

    assert result == [folder], result


def test_search_in_folder():
    # rg may not be installed: a stand-in which lists one match in the folder it runs in
    shim = workdir("shim")
    write(os.path.join(shim, "rg"), '#!/bin/sh\necho "a.txt:1:1:TODO: needle"\n')
    os.chmod(os.path.join(shim, "rg"), 0o755)
    original = os.environ["PATH"]
    os.environ["PATH"] = f"{shim}:{original}"

    traps = [Trap(shape) for shape in SHAPES]
    results = []
    try:
        for trap in traps:
            write(os.path.join(trap.folder(), "a.txt"), "TODO: needle\n")
            with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
                nvim.send(" flg", 1.5)
                nvim.send("i")
                nvim.send("needle", 2)
                multigrep = nvim.lua(ENTRIES) or []
                nvim.send(ESC)
                nvim.send(ESC)
                nvim.send(" Ct", 3)
                todo = nvim.lua(ENTRIES) or []
                results.append((trap, multigrep, todo, nvim.messages()))
    finally:
        os.environ["PATH"] = original

    assert_nothing_ran(traps)
    for trap, multigrep, todo, messages in results:
        assert multigrep and todo, (trap.shape, multigrep, todo, messages)


# The git status picker opens, previews and stages the file by its name
def test_git_status_of_hostile_files():
    traps, results = [], []
    for shape in SHAPES:
        root = workdir("status")
        trap = Trap(shape, root)
        repository(root, files=(trap.name,))
        traps.append(trap)

        with Nvim(cwd=root, settle=4) as nvim:
            nvim.send(" fgs", 3)
            select(nvim, trap.name)
            nvim.send("\x10", 2)  # <C-p>: the diff preview
            nvim.send("\t", 2)  # stage
            staged = git(root, "diff", "--cached", "--name-only", "-z").split("\0")
            select(nvim, trap.name)
            nvim.send("\r", 2)
            results.append((trap, staged, nvim.lua("return vim.api.nvim_buf_get_name(0)"), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, staged, name, messages in results:
        assert trap.name in staged and name == trap.path, (trap.shape, staged, name, messages)


# A file name in the buffer commits pickers: "open the diff in a new tab" ----------------------------------------------
# <leader>fgb, and the picker of a line range (typed; no key of the config opens it)
def test_git_buffer_commit_in_new_tab():
    traps = []
    results = []
    for shape in SHAPES:
        for picker, keys in (("bcommits", " fgb"), ("range", ":Telescope git_bcommits_range\r")):
            root = workdir("bcommits")
            trap = Trap(shape, root)
            repository(root, files=(trap.name,))
            traps.append(trap)

            with Nvim(cwd=root, settle=4) as nvim:
                nvim.lua(f"vim.cmd.edit({{ [==[{trap.name}]==], magic = {{ file = false, bar = false }} }})")
                nvim.send(keys, 3)
                nvim.send("\x14", 3)  # <C-t>
                results.append((trap, picker, nvim.lua("""
                    local shown = { tabs = #vim.api.nvim_list_tabpages(), diffs = {} }
                    for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
                        if vim.wo[win].diff then
                            local buf = vim.api.nvim_win_get_buf(win)
                            table.insert(shown.diffs, table.concat(vim.api.nvim_buf_get_lines(buf, 0, -1, false), ","))
                        end
                    end
                    table.sort(shown.diffs)
                    return shown
                """), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, picker, shown, messages in results:
        assert shown == {"tabs": 2, "diffs": ["one", "one,two"]}, (trap.shape, picker, shown, messages)


# Opening a file by its name from a picker ------------------------------------------------------------------------------
def test_file_opened_from_pickers():
    traps = [Trap(shape) for shape in SHAPES]
    results, errors = [], []
    for trap in traps:
        write(trap.path, "hostile file\n")
        with noting(errors, trap), Nvim(cwd=trap.root, settle=4) as nvim:
            for keys in ("\r", "\x14", "\x16s", "\x13p"):  # <CR>, <C-t>, <C-v>s, <C-s>p
                nvim.send(" fff", 2)
                select(nvim, trap.path)
                nvim.send(keys, 2)
                results.append((trap, keys, nvim.lua("return vim.api.nvim_buf_get_name(0)")))
                nvim.lua("vim.cmd('silent! tabonly') vim.cmd('silent! only') vim.cmd('enew')")
            for keys in (" fbl", " ffp", " ffb"):  # the buffers and recent files pickers
                nvim.send(keys, 2)
                select(nvim, trap.path)
                nvim.send("\r", 2)
                results.append((trap, keys, nvim.lua("return vim.api.nvim_buf_get_name(0)")))
                nvim.lua("vim.cmd('enew')")

    assert_nothing_ran(traps, errors)
    for trap, keys, name in results:
        assert name == trap.path, (trap.shape, keys, name)
