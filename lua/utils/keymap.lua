---@type table
local constant = require("utils.constant")

---@alias Mapping { [1]: string|string[], [2]: string, [3]: string|function, [4]: table? } modes, lhs, rhs, options

---Set every mapping with DEFAULT_KEYMAP_OPTS (non-recursive, silent) under its own options.
---A mapping that has to show the command line (":vs" waiting for a file name) passes `silent = false`.
---@param mappings Mapping[]
---@return void
local function set_mappings(mappings)
    for _, mapping in ipairs(mappings) do
        local modes, lhs, rhs, other = table.unpack(mapping)
        vim.keymap.set(modes, lhs, rhs, vim.tbl_extend("force", constant.DEFAULT_KEYMAP_OPTS, other or {}))
    end
end

return {
    set_mappings = set_mappings,
}
