local set_mappings = require("utils.keymap").set_mappings



-- <leader>m is taken by Mason, so Markdown uses <leader>M
---@type table
local mappings = {
    { { "n" }, "<leader>Mt", ":Markview toggle<CR>", { desc = "Toggle preview (buffer)" } },
    { { "n" }, "<leader>MT", ":Markview Toggle<CR>", { desc = "Toggle preview (all)" } },
    { { "n" }, "<leader>Ms", ":Markview splitToggle<CR>", { desc = "Toggle split view" } },
    { { "n" }, "<leader>Mh", ":Markview HybridToggle<CR>", { desc = "Toggle hybrid mode" } },
    { { "n" }, "<leader>Ml", ":Markview linewiseToggle<CR>", { desc = "Toggle linewise hybrid" } },
}


set_mappings(mappings)
