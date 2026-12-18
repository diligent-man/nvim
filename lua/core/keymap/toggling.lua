local set_mappings = require("utils.keymap").set_mappings


---@type table
local mappings = {
    { { "n" }, "<leader>tL", ":set relativenumber!<CR>", { desc = "Relative number" } },
    { { "n" }, "<leader>tS", ":set spell!<CR>", { desc = "Spelling check" } },
}


set_mappings(mappings)
