"""Names of folders, files and branches are data, never commands: saving, code lists, chat, terminals, git signs.

The payloads and helpers are in hostile.py.
"""
import os
import shutil
import time

from drive import DATA, ESC, Nvim, workdir, write
from hostile import SHAPES, SCREEN, Trap, assert_nothing_ran, noting, repository, without


def test_file_saved_in_folder():
    # The backup written on save is named after the file and its folder
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), trap.name), "one\n")
        with Nvim(trap.name, cwd=trap.path, settle=4) as nvim:
            nvim.send("ggdd:w\r", 2)
            backups = nvim.lua("return vim.fn.readdir(vim.fn.stdpath('data') .. '/backup')")
            assert any(trap.marker in backup for backup in backups), backups

    assert_nothing_ran(traps)


# Lists of code locations: go to definition, references, diagnostics ----------------------------------------------------
def test_code_locations_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        folder = trap.folder()
        write(os.path.join(folder, ".git", "HEAD"), "ref: refs/heads/main\n")  # the server's root
        write(os.path.join(folder, "a.lua"), "local function twice(n) return n * 2 end\nreturn twice(1)\n")

        with Nvim("a.lua", cwd=folder, settle=4) as nvim:
            nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'lua_ls' }) > 0", timeout=60)
            nvim.wait_for("return vim.fn.maparg('gbr', 'n') ~= '' or vim.fn.maparg('gbr', 'n', false, true).callback ~= nil")
            time.sleep(3)
            where = []
            nvim.send("2G0fw", 0.5)  # on "twice"
            nvim.send("\x1bi", 3)  # <A-i>: the definition
            where.append(nvim.lua("return { vim.api.nvim_buf_get_name(0), vim.api.nvim_win_get_cursor(0)[1] }"))
            nvim.send("\x1bo", 2)  # <A-o>: back
            nvim.send("gbr", 3)
            nvim.send("\r", 2)
            where.append(nvim.lua("return { vim.api.nvim_buf_get_name(0) }"))
            nvim.lua("""
                vim.diagnostic.set(vim.api.nvim_create_namespace("trap"), 0, { { lnum = 1, col = 0, message = "m" } })
            """)
            nvim.send("gg", 0.5)
            nvim.send("\x1b1", 3)  # <M-1>
            nvim.send("\r", 2)
            where.append(nvim.lua("return { vim.api.nvim_buf_get_name(0) }"))
            results.append((trap, where, nvim.messages()))

    assert_nothing_ran(traps)
    for trap, where, messages in results:
        file = os.path.join(trap.path, "a.lua")
        assert where[0] == [file, 1] and where[1] == [file] and where[2] == [file], (trap.shape, where, messages)


def test_chat_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    for trap in traps:
        write(os.path.join(trap.folder(), trap.name), "hostile file\n")
        with Nvim(trap.name, cwd=trap.path, settle=4) as nvim:
            nvim.send(" aa", 3)
            nvim.send(ESC)
            nvim.send("\x17p", 0.5)
            nvim.send(" as", 2)

    assert_nothing_ran(traps)


# Plugin commands which open a file named by the project (both typed: no key of the config runs them) ------------------
# nvim-lspconfig's ":LspClangdSwitchSourceHeader" (review-v6, LSP-14)
def test_clangd_switches_to_header():
    if not shutil.which("clangd", path=os.path.join(DATA, "mason", "bin")):
        return  # clangd is not installed

    # (clangd finds no header for a name with a backslash, whoever opens the answer)
    traps = [Trap(shape) for shape in without("\\")]
    results, errors = [], []
    for trap in traps:
        os.makedirs(os.path.join(trap.root, ".git"), exist_ok=True)
        write(trap.path + ".c", "int main(void) { return 0; }\n")
        write(trap.path + ".h", "// header\n")
        with noting(errors, trap), Nvim(cwd=trap.root, settle=2) as nvim:
            nvim.lua(f"vim.cmd.edit({{ [==[{trap.name}.c]==], magic = {{ file = false, bar = false }} }})")
            nvim.wait_for("""
                return #vim.lsp.get_clients({ bufnr = 0, name = "clangd" }) > 0
                    and vim.api.nvim_buf_get_commands(0, {}).LspClangdSwitchSourceHeader ~= nil
            """)
            time.sleep(1)  # LspAttach and what it schedules
            nvim.send(":LspClangdSwitchSourceHeader\r", 3)
            results.append((trap, nvim.lua("return vim.api.nvim_buf_get_name(0)"), nvim.messages()))

    assert_nothing_ran(traps, errors)
    for trap, name, messages in results:
        assert name == trap.path + ".h", (trap.shape, name, messages)


# A language server which knows one definition: the file "target"
ONE_DEFINITION = """
    local target = [==[%s]==]
    local at = { line = 0, character = 0 }
    vim.lsp.start({
        name = "one_definition",
        root_dir = vim.fn.getcwd(),
        cmd = function()
            return {
                request = function(method, _, callback)
                    if method == "initialize" then
                        callback(nil, { capabilities = { definitionProvider = true } })
                    elseif method == "textDocument/definition" then
                        callback(nil, { uri = vim.uri_from_fname(target), range = { start = at, ["end"] = at } })
                    else
                        callback(nil, nil)
                    end
                    return true, 1
                end,
                notify = function() return true end,
                is_closing = function() return false end,
                terminate = function() end,
            }
        end,
    }, { bufnr = 0 })
"""


def jump_to_definition(trap: Trap, jump_type: str, errors: list) -> tuple:
    """Telescope's "jump_type": a single result is opened by the name in a new tab page or window."""
    write(trap.path, "target file\n")
    write(os.path.join(trap.root, "start.txt"), "start\n")
    with noting(errors, trap), Nvim("start.txt", cwd=trap.root, settle=4) as nvim:
        nvim.lua(ONE_DEFINITION % trap.path)
        nvim.wait_for("return #vim.lsp.get_clients({ bufnr = 0, name = 'one_definition' }) > 0")
        if " " in jump_type:  # can't be typed: ":Telescope" splits its arguments at spaces
            nvim.lua(f"require('telescope.builtin').lsp_definitions({{ jump_type = '{jump_type}' }})")
            time.sleep(3)
        else:
            nvim.send(f":Telescope lsp_definitions jump_type={jump_type}\r", 3)
        return trap, jump_type, nvim.lua("""
            return { vim.api.nvim_buf_get_name(0), #vim.api.nvim_list_tabpages(), #vim.api.nvim_tabpage_list_wins(0) }
        """), nvim.messages()


def test_single_lsp_result_in_new_tab_or_window():
    opened = {"tab": [2, 1], "tab drop": [2, 1], "split": [1, 2], "vsplit": [1, 2]}  # tab pages, windows
    errors = []
    traps = [Trap(shape) for shape in SHAPES]
    results = [jump_to_definition(trap, "tab", errors) for trap in traps]
    for jump_type in ("split", "vsplit", "tab drop"):
        traps.append(Trap("backticks"))
        results.append(jump_to_definition(traps[-1], jump_type, errors))

    assert_nothing_ran(traps, errors)
    for trap, jump_type, state, messages in results:
        assert state == [trap.path, *opened[jump_type]], (trap.shape, jump_type, state, messages)


# "gx" in a Markdown file (mapped by markview) opens the link's target -------------------------------------------------
def test_markdown_link():
    # The target is handed to the system's opener as it is. With markview's "prefer_nvim" it would be ":tabnew " .. it
    # (a link ends at a "#", and "<" starts an address in angle brackets: those names are no link to a file)
    traps = [Trap(shape) for shape in without("#<")]
    results = []
    for trap in traps:
        write(trap.path, "target file\n")
        write(os.path.join(trap.root, "notes.md"), f"# Notes\n\n[open]({trap.name})\n")
        with Nvim("notes.md", cwd=trap.root, settle=4) as nvim:
            nvim.lua("vim.ui.open = function(path) vim.g.opened = path end")
            nvim.send("3G0l", 0.5)
            nvim.send("gx", 3)
            results.append((trap, nvim.lua("return vim.g.opened"), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, opened, messages in results:
        assert opened == trap.name, (trap.shape, opened, messages)


# The status line looks for the repository of a terminal's folder (":terminal", typed) ---------------------------------
def test_terminal_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        repository(trap.folder(), branch="in-a-terminal")
        with Nvim(cwd=trap.path, settle=4) as nvim:
            nvim.send(":terminal\r", 3)
            nvim.send("\x1c\x0e", 0.5)  # <C-\><C-n>: leave terminal mode
            # away and back: by then the buffer has its "term://<folder>//..." name
            nvim.send(":enew\r", 1)
            nvim.send(":buffer term\r", 3)
            nvim.send("\x1c\x0e", 0.5)
            results.append((trap, nvim.lua(SCREEN), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, screen, messages in results:
        # the status line still finds the branch there
        assert "in-a" in screen, (trap.shape, screen, messages)


def test_terminal_name_in_the_branch_lookup():
    # The status line's lookup passes the folder of a terminal's name to expand(); the name of a buffer is data, also
    # one which starts with "%" or "<" (a restored session, a hand-made "term://..." name)
    traps = [Trap(shape) for shape in SHAPES]
    with Nvim(cwd=workdir("branch"), settle=4) as nvim:
        for trap in traps:
            nvim.lua(f"""
                local find = require("lualine.components.branch.git_branch").find_git_dir
                pcall(find, [==[term://{trap.name}//1:sh]==])
                return true
            """)

    assert_nothing_ran(traps)


# :Gitsigns diffthis and show (typed, no key) ---------------------------------------------------------------------------
def test_gitsigns_diff_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        repository(trap.folder())
        with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
            nvim.wait_for("return vim.b.gitsigns_status_dict ~= nil")
            nvim.send(":Gitsigns diffthis\r", 3)
            results.append((trap, nvim.lua("""
                local diffs = {}
                for _, win in ipairs(vim.api.nvim_tabpage_list_wins(0)) do
                    if vim.wo[win].diff then
                        local buf = vim.api.nvim_win_get_buf(win)
                        table.insert(diffs, table.concat(vim.api.nvim_buf_get_lines(buf, 0, -1, false), ","))
                    end
                end
                table.sort(diffs)
                return diffs
            """), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, diffs, messages in results:
        assert diffs == ["one", "one,two"], (trap.shape, diffs, messages)


def test_gitsigns_show_in_folder():
    traps = [Trap(shape) for shape in SHAPES]
    results = []
    for trap in traps:
        repository(trap.folder())
        with Nvim("a.txt", cwd=trap.path, settle=4) as nvim:
            nvim.wait_for("return vim.b.gitsigns_status_dict ~= nil")
            nvim.send(":Gitsigns show HEAD\r", 3)
            results.append((trap, nvim.lua(
                "return { vim.api.nvim_buf_get_name(0), table.concat(vim.api.nvim_buf_get_lines(0, 0, -1, false), ',') }"
            ), nvim.messages()))

    assert_nothing_ran(traps)
    for trap, (name, text), messages in results:
        assert name.startswith("gitsigns://") and text == "one", (trap.shape, name, text, messages)
