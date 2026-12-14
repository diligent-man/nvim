require("utils.alias")


---@type table
local OPTS = DEFAULT_KEYMAP_OPTS


-- <leader>m is taken by Mason, so Markdown uses <leader>M
---@type table
local mappings = {
    { { "n" }, "<leader>Mt", ":Markview toggle<CR>", { desc = "Toggle preview (buffer)" } },
    { { "n" }, "<leader>MT", ":Markview Toggle<CR>", { desc = "Toggle preview (all)" } },
    { { "n" }, "<leader>Ms", ":Markview splitToggle<CR>", { desc = "Toggle split view" } },
    { { "n" }, "<leader>Mh", ":Markview HybridToggle<CR>", { desc = "Toggle hybrid mode" } },
    { { "n" }, "<leader>Ml", ":Markview linewiseToggle<CR>", { desc = "Toggle linewise hybrid" } },
}


for _, mapping in pairs(mappings) do
    local modes, lhs, rhs, other = unpack(mapping)
    keymap(modes, lhs, rhs, other, OPTS)
end
