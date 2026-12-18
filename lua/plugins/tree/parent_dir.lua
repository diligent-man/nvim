--[[
Going to the parent folder (<CR> or "o" on the root line) passes its path through vim.fn.expand(), which runs the
backticks in a folder's name. Given as a path, nvim-tree escapes it first. Re-check when moving the pinned version.
]]
local change_dir = require("nvim-tree.actions.root.change-dir")
local core = require("nvim-tree.core")
local path_remove_trailing = require("nvim-tree.utils").path_remove_trailing

local change = change_dir.fn

change_dir.fn = function(input_cwd, with_open)
    local cwd = input_cwd == ".." and core.get_cwd()
    if cwd then
        input_cwd = vim.fn.fnamemodify(path_remove_trailing(cwd), ":h")
    end
    return change(input_cwd, with_open)
end
