--[[
TODO: Make completion select by Tab not arrow
TODO: Rename with current buffer instead of all files
TODO: How to exit lsp signature ?
]]
local set_mappings = require("utils.keymap").set_mappings


---@type table
local mappings = {
    --- Mason
    { { "n" }, "<leader>mam", ":Mason<CR>", { desc = "Menu" } },
}


set_mappings(mappings)
