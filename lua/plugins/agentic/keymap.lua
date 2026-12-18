local set_mappings = require("utils.keymap").set_mappings

---@type table
local agentic = require("agentic")



---@type table
local mappings = {
    { { "n" }, "<leader>aa", agentic.toggle, { desc = "Toggle chat" } },
    { { "n", "v" }, "<leader>as", agentic.add_selection_or_file_to_context, { desc = "Add file/selection" } },
    { { "n" }, "<leader>an", agentic.new_session, { desc = "New session" } },
    { { "n" }, "<leader>ar", agentic.restore_session, { desc = "Resume session" } },
    { { "n" }, "<leader>ad", agentic.add_current_line_diagnostics, { desc = "Add line diagnostic" } }
}


set_mappings(mappings)
