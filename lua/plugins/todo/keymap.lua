local set_mappings = require("utils.keymap").set_mappings

---@type table
local todo = require("todo-comments")



-- The search runs "rg": say so when there is none, instead of failing inside Telescope
---@return void
local function todo_telescope()
    if vim.fn.executable("rg") == 0 then
        vim.notify('The TODO search needs ripgrep: no "rg" program on the PATH', vim.log.levels.WARN)
        return
    end
    vim.cmd("TodoTelescope")
end


---@type table
local mappings = {
    { { "n" }, "<leader>C]", todo.jump_next, { desc = "Next ToDo" } },
    { { "n" }, "<leader>C[", todo.jump_prev, { desc = "Prev ToDo" } },
    { { "n" }, "<leader>Ct", todo_telescope, { desc = "ToDo Telescope" } }
}


set_mappings(mappings)
