"""plugins/agentic/slash_menu.lua: the "/" command menu of the chat input."""
from drive import Nvim, workdir

SETUP = """
    vim.cmd("botright 5new") -- at the bottom, as the chat input is
    vim.bo.buftype = "nofile"
    vim.bo.filetype = "AgenticInput"
    local commands = {
        { word = "resume", menu = "open a past conversation" },
        { word = "plugin:commit", menu = "(plugin) Create a git commit, " .. string.rep("very long ", 20) },
    }
    for i = 1, 12 do
        table.insert(commands, { word = "other" .. i, menu = "text (user)" })
    end
    require("agentic.states").setSlashCommands(vim.api.nvim_get_current_buf(), commands)
"""

MENU = """
    local menu = require("blink.cmp.completion.windows.menu")
    if not menu.win:is_open() then return false end
    local win = menu.win:get_win()
    return {
        lines = vim.api.nvim_buf_get_lines(menu.win:get_buf(), 0, -1, false),
        height = vim.api.nvim_win_get_height(win),
        above = vim.fn.win_screenpos(win)[1] < vim.fn.screenrow(),
    }
"""


def test_menu_lists_commands_one_per_line():
    with Nvim(cwd=workdir("slash")) as nvim:
        nvim.lua(SETUP)
        nvim.send("G")
        nvim.send("i")
        nvim.send("/", wait=1)
        menu = nvim.wait_for(MENU)

        assert menu["height"] == 8
        assert menu["lines"][0].strip().startswith("/resume  open a past conversation")
        assert "…" in menu["lines"][1] and menu["lines"][1].rstrip().endswith("plugin")
        assert menu["lines"][2].rstrip().endswith("user")


def test_name_with_colon_is_replaced_whole():
    with Nvim(cwd=workdir("slash-colon")) as nvim:
        nvim.lua(SETUP)
        nvim.send("i")
        nvim.send("/plugin:com", wait=1)
        nvim.wait_for(MENU)
        nvim.send("\t", wait=1)

        assert nvim.lua("return vim.api.nvim_get_current_line()") == "/plugin:commit"
