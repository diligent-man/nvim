"""File tree: closing windows (review: file-tree.md)."""
import os

from drive import ESC, Nvim, workdir, write

LAYOUT = """
    local tabs = {}
    for _, tab in ipairs(vim.api.nvim_list_tabpages()) do
        local filetypes = {}
        for _, win in ipairs(vim.api.nvim_tabpage_list_wins(tab)) do
            if vim.api.nvim_win_get_config(win).relative == "" then
                table.insert(filetypes, vim.bo[vim.api.nvim_win_get_buf(win)].filetype)
            end
        end
        table.sort(filetypes)
        table.insert(tabs, filetypes)
    end
    return tabs
"""

FLOAT = """
    return vim.api.nvim_open_win(vim.api.nvim_create_buf(false, true), false,
        { relative = "editor", row = 1, col = 1, width = 10, height = 2 })
"""


def project() -> str:
    folder = workdir("tree")
    write(os.path.join(folder, "f.txt"), "x\n")
    return folder


def assert_running(nvim: Nvim, after: str):
    assert not nvim.exited(2), f"Neovim quit after {after}"


# TREE-1 ---------------------------------------------------------------------------------------------------------------
def test_closing_a_float_over_the_tree_keeps_neovim():
    with Nvim(".", cwd=project(), settle=4) as nvim:
        assert nvim.lua(LAYOUT) == [["NvimTree"]], nvim.lua(LAYOUT)

        win = nvim.lua(FLOAT)
        nvim.lua(f"vim.schedule(function() vim.api.nvim_win_close({win}, true) end)")
        assert_running(nvim, "closing a float")

        nvim.send(" ", 1.5)  # which-key popup
        nvim.send(ESC)
        assert_running(nvim, "<Space><Esc>")

        nvim.send(" fff", 1.5)  # Telescope
        nvim.send("\x03", 1)  # <C-c>
        assert_running(nvim, "closing a picker")
        assert nvim.lua(LAYOUT) == [["NvimTree"]], nvim.lua(LAYOUT)


def test_closing_the_last_file_window_quits():
    with Nvim("f.txt", cwd=project(), settle=4) as nvim:
        nvim.send("\x02", 1.5)  # <C-b>: the tree, focused
        nvim.send(":wincmd p\r", 1)
        assert nvim.lua(LAYOUT) == [["NvimTree", "text"]], nvim.lua(LAYOUT)

        nvim.send(":q\r")
        assert nvim.exited(5), nvim.lua(LAYOUT)


def test_closing_the_last_file_window_quits_with_a_float_open():
    with Nvim("f.txt", cwd=project(), settle=4) as nvim:
        nvim.send("\x02", 1.5)
        nvim.send(":wincmd p\r", 1)
        nvim.lua(FLOAT)

        nvim.send(":q\r")
        assert nvim.exited(5), nvim.lua(LAYOUT)


def test_closing_the_last_file_window_of_a_tab_closes_the_tab():
    for with_float in (False, True):
        with Nvim("f.txt", cwd=project(), settle=4) as nvim:
            nvim.send(":tabnew f.txt\r", 1)
            nvim.send("\x02", 1.5)
            nvim.send(":wincmd p\r", 1)
            assert len(nvim.lua(LAYOUT)) == 2, nvim.lua(LAYOUT)
            if with_float:
                nvim.lua(FLOAT)

            nvim.send(":q\r", 2)
            assert_running(nvim, "closing a file window")
            assert len(nvim.lua(LAYOUT)) == 1, (with_float, nvim.lua(LAYOUT), nvim.messages())
